#!/usr/bin/env python3
"""Benchmark chatbot response latency (1 to 5 chat stress test) on Raspberry Pi.

Runs an on-demand end-to-end latency test against the local Kartu Risiko Pi
FastAPI service (default: http://127.0.0.1:8000), measuring:
- Assessment inference latency (3x ONNX + deterministic rule engine)
- Chat response latency per turn (1..5 turns, multi-turn by default)
- Runtime guard pass/fallback status and flags
- Raspberry Pi CPU temperature and throttling state (via vcgencmd)

Security:
- Never hardcodes API tokens; reads HEALTH_API_TOKEN from environment or
  /etc/health/api.env and never prints the token to stdout or logs.
- Uses synthetic non-PII test inputs and writes nothing to disk.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

LOGGER = logging.getLogger("bench_chat_latency")

DEFAULT_BASE_URL = "http://127.0.0.1:8000"
DEFAULT_ENV_FILE = "/etc/health/api.env"
DEFAULT_TURNS = 5
DEFAULT_RUNS = 1
DEFAULT_TIMEOUT = 180.0

# Synthetic clinical profile (moderate/elevated risk, non-PII).
SYNTHETIC_ASSESSMENT: dict[str, Any] = {
    "age": 52,
    "male": 1,
    "bmi": 27.4,
    "sbp": 144,
    "dbp": 92,
    "smoker": 1,
    "waist": 96.0,
    "hdl": 38.0,
    "fam_dm": 1,
    "fam_mi": 0,
    "vig_rec": 0,
    "mod_rec": 1,
}

# Realistic 1-to-5 chat multi-turn stress-test prompts in Indonesian.
STRESS_QUESTIONS: tuple[str, ...] = (
    "Tolong jelaskan hasil kartu risiko saya secara singkat.",
    "Kenapa risiko hipertensi saya bisa seperti itu?",
    "Lalu bagaimana dengan risiko diabetes dan kolesterol saya?",
    "Apa langkah gaya hidup yang bisa saya lakukan untuk menurunkan risiko tersebut?",
    "Apakah saya perlu segera memeriksakan diri ke dokter?",
)


@dataclass(frozen=True)
class TurnResult:
    """Measured outcome of a single chatbot turn."""

    run: int
    turn: int
    question: str
    latency_s: float
    http_status: int
    guard_ok: bool
    fallback: bool
    guard_flags: list[str] = field(default_factory=list)
    answer_words: int = 0
    temp_c: str = "n/a"
    throttled: str = "n/a"
    error: str | None = None


def configure_logging(verbose: bool) -> None:
    """Configure structured logging to stderr.

    Args:
        verbose: If True, enable DEBUG logs; otherwise INFO.
    """
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        stream=sys.stderr,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )


def validate_base_url(raw_url: str) -> str:
    """Validate and normalize the target API base URL.

    Args:
        raw_url: User-provided URL string.

    Returns:
        Normalized base URL without trailing slash.

    Raises:
        ValueError: If scheme is not http/https, host is missing, or URL
            contains embedded credentials, query strings, or fragments.
    """
    cleaned = raw_url.strip()
    parsed = urllib.parse.urlparse(cleaned)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("base-url must be a valid http:// or https:// URL.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError(
            "base-url must not include credentials, query parameters, or fragments."
        )
    return cleaned.rstrip("/")


def load_token(env_file: Path | None) -> str:
    """Load HEALTH_API_TOKEN from environment or an env file without logging it.

    Args:
        env_file: Optional path to an env file (e.g., /etc/health/api.env).

    Returns:
        Bearer token string (may be empty if server auth is disabled).

    Raises:
        PermissionError: If the env file exists but cannot be read.
        OSError: If reading the env file fails unexpectedly.
    """
    env_token = os.getenv("HEALTH_API_TOKEN", "").strip()
    if env_token:
        LOGGER.info("token_source=environment")
        return env_token

    if env_file is None or not env_file.exists():
        LOGGER.warning("token_source=none env_file=%s", env_file)
        return ""

    content = env_file.read_text(encoding="utf-8")
    for line in content.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = re.match(r"^HEALTH_API_TOKEN\s*=\s*(.*)$", stripped)
        if match:
            token = match.group(1).strip().strip('"').strip("'")
            LOGGER.info("token_source=env_file path=%s", env_file)
            return token

    LOGGER.warning("token_missing_in_env_file path=%s", env_file)
    return ""


def read_pi_thermal() -> tuple[str, str]:
    """Read Raspberry Pi CPU temperature and throttling flags via vcgencmd.

    Returns:
        Tuple of (temperature_str, throttled_str). Returns ('n/a', 'n/a') on
        non-Pi hosts or if vcgencmd is unavailable.
    """
    temp = "n/a"
    throttled = "n/a"
    try:
        out_temp = subprocess.check_output(
            ["vcgencmd", "measure_temp"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=2.0,
        ).strip()
        temp = out_temp.replace("temp=", "")
    except (FileNotFoundError, subprocess.SubprocessError, OSError):
        pass

    try:
        out_thr = subprocess.check_output(
            ["vcgencmd", "get_throttled"],
            stderr=subprocess.DEVNULL,
            text=True,
            timeout=2.0,
        ).strip()
        throttled = out_thr.replace("throttled=", "")
    except (FileNotFoundError, subprocess.SubprocessError, OSError):
        pass

    return temp, throttled


def http_json(
    url: str,
    *,
    method: str = "GET",
    token: str = "",
    payload: dict[str, Any] | None = None,
    timeout: float = DEFAULT_TIMEOUT,
) -> tuple[int, dict[str, Any], float]:
    """Perform an HTTP JSON request and measure elapsed wall-clock seconds.

    Args:
        url: Target full URL.
        method: HTTP method ('GET' or 'POST').
        token: Optional Bearer token for Authorization header.
        payload: Optional JSON request body.
        timeout: Request timeout in seconds.

    Returns:
        Tuple of (http_status_code, parsed_json_dict, elapsed_seconds).

    Raises:
        RuntimeError: On network errors, timeouts, or non-JSON responses.
    """
    headers: dict[str, str] = {"Accept": "application/json"}
    body_bytes: bytes | None = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body_bytes = json.dumps(payload).encode("utf-8")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(
        url,
        data=body_bytes,
        headers=headers,
        method=method,
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            elapsed = time.perf_counter() - started
            raw = response.read().decode("utf-8", errors="replace")
            data = json.loads(raw) if raw.strip() else {}
            return int(response.status), data, elapsed
    except urllib.error.HTTPError as exc:
        elapsed = time.perf_counter() - started
        raw = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
        try:
            data = json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError:
            data = {"raw_error": raw[:300]}
        return int(exc.code), data, elapsed
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        elapsed = time.perf_counter() - started
        raise RuntimeError(f"HTTP request failed after {elapsed:.2f}s: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Invalid JSON response from {url}: {exc}") from exc


def summarize_results(results: list[TurnResult]) -> dict[str, Any]:
    """Compute aggregate latency and guard metrics from TurnResult items.

    Args:
        results: List of completed TurnResult objects.

    Returns:
        Dictionary with aggregate counts, latency statistics, and per-turn averages.
    """
    ok_results = [item for item in results if item.error is None]
    latencies = [item.latency_s for item in ok_results]

    by_turn: dict[int, list[float]] = {}
    for item in ok_results:
        by_turn.setdefault(item.turn, []).append(item.latency_s)

    per_turn_avg = {
        turn: statistics.mean(vals) for turn, vals in sorted(by_turn.items())
    }

    return {
        "total_requests": len(results),
        "succeeded": len(ok_results),
        "failed": len(results) - len(ok_results),
        "guard_passed": sum(1 for item in ok_results if item.guard_ok),
        "fallbacks": sum(1 for item in ok_results if item.fallback),
        "min_s": min(latencies) if latencies else 0.0,
        "avg_s": statistics.mean(latencies) if latencies else 0.0,
        "median_s": statistics.median(latencies) if latencies else 0.0,
        "max_s": max(latencies) if latencies else 0.0,
        "total_chat_s": sum(latencies),
        "per_turn_avg_s": per_turn_avg,
    }


def run_stress_test(
    *,
    base_url: str,
    token: str,
    turns: int,
    runs: int,
    single_turn: bool,
    timeout: float,
) -> tuple[dict[str, Any], list[float], list[TurnResult]]:
    """Execute the 1-to-N chat latency stress test against the local API.

    Args:
        base_url: Normalized API base URL.
        token: Bearer token.
        turns: Number of sequential chats per run (1..5).
        runs: Number of full scenario repetitions (1..20).
        single_turn: If True, start a fresh session for each question.
        timeout: Per-request timeout in seconds.

    Returns:
        Tuple of (health_json, assessment_latencies_s, turn_results).

    Raises:
        RuntimeError: If health check fails, chat is unavailable, or assessment fails.
    """
    status, health, health_s = http_json(f"{base_url}/v1/health", timeout=10.0)
    if status != 200:
        raise RuntimeError(f"/v1/health returned HTTP {status}: {health}")
    LOGGER.info(
        "health_ok status=%s chat_available=%s latency_ms=%.1f",
        health.get("status"),
        (health.get("chat") or {}).get("available"),
        health_s * 1000.0,
    )
    if not (health.get("chat") or {}).get("available"):
        raise RuntimeError(
            "Chat backend is unavailable according to /v1/health. Check llama.service."
        )

    assessment_latencies: list[float] = []
    results: list[TurnResult] = []

    for run_idx in range(1, runs + 1):
        a_status, assessment, a_elapsed = http_json(
            f"{base_url}/v1/assessments",
            method="POST",
            token=token,
            payload=SYNTHETIC_ASSESSMENT,
            timeout=30.0,
        )
        if a_status != 201:
            raise RuntimeError(
                f"POST /v1/assessments failed (HTTP {a_status}): {assessment}"
            )
        assessment_id = str(assessment["assessment_id"])
        assessment_latencies.append(a_elapsed)
        LOGGER.info(
            "assessment_created run=%d latency_ms=%.1f",
            run_idx,
            a_elapsed * 1000.0,
        )

        session_id: str | None = None
        for turn_idx in range(1, turns + 1):
            question = STRESS_QUESTIONS[(turn_idx - 1) % len(STRESS_QUESTIONS)]
            body = {
                "session_id": None if single_turn else session_id,
                "message": question,
            }
            try:
                c_status, data, c_elapsed = http_json(
                    f"{base_url}/v1/assessments/{assessment_id}/chat",
                    method="POST",
                    token=token,
                    payload=body,
                    timeout=timeout,
                )
                temp_c, throttled = read_pi_thermal()
                if c_status != 200:
                    err_obj = data.get("error") or {}
                    err_msg = f"HTTP {c_status} {err_obj.get('code', '')}: {err_obj.get('message', data)}"
                    results.append(
                        TurnResult(
                            run=run_idx,
                            turn=turn_idx,
                            question=question,
                            latency_s=c_elapsed,
                            http_status=c_status,
                            guard_ok=False,
                            fallback=False,
                            temp_c=temp_c,
                            throttled=throttled,
                            error=err_msg.strip(),
                        )
                    )
                    LOGGER.error(
                        "chat_failed run=%d turn=%d status=%d latency_s=%.2f",
                        run_idx,
                        turn_idx,
                        c_status,
                        c_elapsed,
                    )
                    break

                if not single_turn:
                    session_id = data.get("session_id")
                guard_info = data.get("guard") or {}
                answer_text = str(data.get("answer") or "")
                item = TurnResult(
                    run=run_idx,
                    turn=turn_idx,
                    question=question,
                    latency_s=c_elapsed,
                    http_status=c_status,
                    guard_ok=bool(guard_info.get("ok")),
                    fallback=bool(data.get("fallback")),
                    guard_flags=list(guard_info.get("flags") or []),
                    answer_words=len(answer_text.split()),
                    temp_c=temp_c,
                    throttled=throttled,
                )
                results.append(item)
                LOGGER.info(
                    "chat_done run=%d turn=%d latency_s=%.2f words=%d guard_ok=%s fallback=%s temp=%s",
                    run_idx,
                    turn_idx,
                    c_elapsed,
                    item.answer_words,
                    item.guard_ok,
                    item.fallback,
                    temp_c,
                )
            except RuntimeError as exc:
                temp_c, throttled = read_pi_thermal()
                results.append(
                    TurnResult(
                        run=run_idx,
                        turn=turn_idx,
                        question=question,
                        latency_s=0.0,
                        http_status=0,
                        guard_ok=False,
                        fallback=False,
                        temp_c=temp_c,
                        throttled=throttled,
                        error=str(exc),
                    )
                )
                LOGGER.error("chat_exception run=%d turn=%d error=%s", run_idx, turn_idx, exc)
                break

    return health, assessment_latencies, results


def print_report(
    *,
    health: dict[str, Any],
    assessment_latencies: list[float],
    results: list[TurnResult],
    start_thermal: tuple[str, str],
    end_thermal: tuple[str, str],
    single_turn: bool,
) -> None:
    """Print a human-readable latency benchmark report to stdout."""
    versions = health.get("versions") or {}
    summary = summarize_results(results)
    mode_label = "single-turn" if single_turn else "multi-turn"

    print("\n=== Chatbot Latency Stress Test (Kartu Risiko Pi) ===")
    print(f"Mode        : {mode_label}")
    print(f"Risk model  : {versions.get('risk', 'unknown')}")
    print(f"Chat model  : {versions.get('chat', 'unknown')}")
    if assessment_latencies:
        avg_assess_ms = statistics.mean(assessment_latencies) * 1000.0
        print(f"Assessment  : avg {avg_assess_ms:.1f} ms ({len(assessment_latencies)} run)")
    print(f"Pi thermal  : start {start_thermal[0]} (throttled={start_thermal[1]}) -> end {end_thermal[0]} (throttled={end_thermal[1]})")

    print("\n--- Detail per Chat ---")
    header = f"{'Run':>3}  {'Chat':>4}  {'Latency':>9}  {'Words':>5}  {'Guard':>5}  {'Fallback':>8}  {'Temp':>7}  {'Flags / Error'}"
    print(header)
    print("-" * len(header))
    for item in results:
        if item.error:
            print(
                f"{item.run:>3}  {item.turn:>4}  {item.latency_s:>8.2f}s  {'-':>5}  {'ERR':>5}  {'-':>8}  {item.temp_c:>7}  {item.error}"
            )
        else:
            flags_str = ",".join(item.guard_flags) if item.guard_flags else "-"
            guard_str = "OK" if item.guard_ok else "FAIL"
            fb_str = "YES" if item.fallback else "no"
            print(
                f"{item.run:>3}  {item.turn:>4}  {item.latency_s:>8.2f}s  {item.answer_words:>5}  {guard_str:>5}  {fb_str:>8}  {item.temp_c:>7}  {flags_str}"
            )

    print("\n--- Ringkasan Latency ---")
    print(
        f"Requests    : {summary['succeeded']}/{summary['total_requests']} OK "
        f"(failed={summary['failed']}, guard_ok={summary['guard_passed']}, fallback={summary['fallbacks']})"
    )
    if summary["succeeded"] > 0:
        print(
            f"Latency     : min={summary['min_s']:.2f}s | avg={summary['avg_s']:.2f}s | "
            f"median={summary['median_s']:.2f}s | max={summary['max_s']:.2f}s | "
            f"total={summary['total_chat_s']:.2f}s"
        )
        if summary["per_turn_avg_s"]:
            print("\n--- Rata-rata per Turn (1..5 Chat) ---")
            for turn, avg_s in summary["per_turn_avg_s"].items():
                print(f"  Chat #{turn}: {avg_s:.2f}s ({avg_s * 1000.0:.0f} ms)")
    print()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse and validate command-line arguments.

    Args:
        argv: Optional argument list (defaults to sys.argv[1:]).

    Returns:
        Validated argparse.Namespace.
    """
    parser = argparse.ArgumentParser(
        description="Stress test chatbot response latency (1 to 5 chats) on Raspberry Pi."
    )
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"FastAPI base URL (default: {DEFAULT_BASE_URL}).",
    )
    parser.add_argument(
        "--env-file",
        default=DEFAULT_ENV_FILE,
        help=f"Path to env file containing HEALTH_API_TOKEN (default: {DEFAULT_ENV_FILE}).",
    )
    parser.add_argument(
        "--turns",
        type=int,
        default=DEFAULT_TURNS,
        help=f"Number of sequential chats per run, 1..5 (default: {DEFAULT_TURNS}).",
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=DEFAULT_RUNS,
        help=f"Number of repetitions of the 1..N chat scenario, 1..20 (default: {DEFAULT_RUNS}).",
    )
    parser.add_argument(
        "--single-turn",
        action="store_true",
        help="Start a new chat session for every question instead of multi-turn chaining.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help=f"Per-chat HTTP timeout in seconds, 5..600 (default: {DEFAULT_TIMEOUT}).",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging.",
    )
    args = parser.parse_args(argv)

    if not 1 <= args.turns <= 5:
        parser.error("--turns must be between 1 and 5.")
    if not 1 <= args.runs <= 20:
        parser.error("--runs must be between 1 and 20.")
    if not 5.0 <= args.timeout <= 600.0:
        parser.error("--timeout must be between 5 and 600 seconds.")
    try:
        args.base_url = validate_base_url(args.base_url)
    except ValueError as exc:
        parser.error(str(exc))

    return args


def main(argv: list[str] | None = None) -> int:
    """CLI entry point.

    Returns:
        0 on full success, 1 if any request failed or setup error occurred.
    """
    args = parse_args(argv)
    configure_logging(args.verbose)

    try:
        env_path = Path(args.env_file) if args.env_file else None
        token = load_token(env_path)
    except PermissionError:
        LOGGER.error(
            "Permission denied reading %s. Run with sudo (e.g. sudo python3 %s).",
            args.env_file,
            sys.argv[0],
        )
        return 1
    except OSError as exc:
        LOGGER.error("Failed to read env file %s: %s", args.env_file, exc)
        return 1

    start_thermal = read_pi_thermal()
    try:
        health, assessment_latencies, results = run_stress_test(
            base_url=args.base_url,
            token=token,
            turns=args.turns,
            runs=args.runs,
            single_turn=args.single_turn,
            timeout=args.timeout,
        )
    except RuntimeError as exc:
        LOGGER.error("Stress test aborted: %s", exc)
        return 1

    end_thermal = read_pi_thermal()
    print_report(
        health=health,
        assessment_latencies=assessment_latencies,
        results=results,
        start_thermal=start_thermal,
        end_thermal=end_thermal,
        single_turn=args.single_turn,
    )
    summary = summarize_results(results)
    return 0 if summary["failed"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
