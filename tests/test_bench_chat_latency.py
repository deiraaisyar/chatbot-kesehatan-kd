from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import bench_chat_latency as bench


class BenchChatLatencyTest(unittest.TestCase):
    def test_validate_base_url(self) -> None:
        self.assertEqual(
            bench.validate_base_url("http://127.0.0.1:8000/"),
            "http://127.0.0.1:8000",
        )
        for bad in (
            "ftp://127.0.0.1:8000",
            "http://user:pass@127.0.0.1:8000",
            "http://127.0.0.1:8000?token=abc",
            "http://127.0.0.1:8000#frag",
        ):
            with self.subTest(url=bad):
                with self.assertRaises(ValueError):
                    bench.validate_base_url(bad)

    def test_parse_args_validates_bounds(self) -> None:
        args = bench.parse_args(["--turns", "5", "--runs", "2", "--timeout", "120"])
        self.assertEqual(args.turns, 5)
        self.assertEqual(args.runs, 2)
        self.assertEqual(args.timeout, 120.0)

        with self.assertRaises(SystemExit):
            bench.parse_args(["--turns", "6"])
        with self.assertRaises(SystemExit):
            bench.parse_args(["--turns", "0"])
        with self.assertRaises(SystemExit):
            bench.parse_args(["--runs", "0"])

    def test_load_token_from_env_file_without_hardcoding(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            env_path = Path(tmpdir) / "api.env"
            env_path.write_text(
                "# comment\nHEALTH_API_TOKEN=sample-value-123\nCHAT_MULTI_TURN=1\n",
                encoding="utf-8",
            )
            with patch.dict(os.environ, {}, clear=True):
                self.assertEqual(bench.load_token(env_path), "sample-value-123")

    def test_run_stress_test_1_to_5_chats_chains_session_id(self) -> None:
        calls: list[tuple[str, dict | None]] = []

        def fake_http_json(url: str, *, method: str = "GET", token: str = "", payload=None, timeout: float = 180.0):
            calls.append((url, payload))
            if url.endswith("/v1/health"):
                return (
                    200,
                    {
                        "status": "ok",
                        "chat": {"available": True, "backend": "llama.cpp"},
                        "versions": {"risk": "catboost-test", "chat": "qwen-test"},
                    },
                    0.01,
                )
            if url.endswith("/v1/assessments"):
                return 201, {"assessment_id": "asm_test"}, 0.05
            if url.endswith("/v1/assessments/asm_test/chat"):
                turn_num = len([c for c in calls if c[0].endswith("/chat")])
                return (
                    200,
                    {
                        "session_id": "cht_session_1",
                        "answer": "Ini perkiraan statistik, bukan diagnosis; konsultasikan dengan dokter.",
                        "turn": turn_num,
                        "guard": {"ok": True, "flags": []},
                        "fallback": False,
                    },
                    1.0 * turn_num,
                )
            raise AssertionError(f"Unexpected URL: {url}")

        with (
            patch.object(bench, "http_json", side_effect=fake_http_json),
            patch.object(bench, "read_pi_thermal", return_value=("46.0'C", "0x0")),
        ):
            health, assess_lat, results = bench.run_stress_test(
                base_url="http://127.0.0.1:8000",
                token="tok",
                turns=5,
                runs=1,
                single_turn=False,
                timeout=180.0,
            )

        self.assertEqual(health["status"], "ok")
        self.assertEqual(len(assess_lat), 1)
        self.assertEqual(len(results), 5)

        chat_payloads = [payload for url, payload in calls if url.endswith("/chat")]
        self.assertIsNone(chat_payloads[0]["session_id"])
        for idx in range(1, 5):
            self.assertEqual(chat_payloads[idx]["session_id"], "cht_session_1")

        summary = bench.summarize_results(results)
        self.assertEqual(summary["succeeded"], 5)
        self.assertEqual(summary["failed"], 0)
        self.assertEqual(summary["guard_passed"], 5)
        self.assertEqual(summary["fallbacks"], 0)
        self.assertAlmostEqual(summary["min_s"], 1.0)
        self.assertAlmostEqual(summary["avg_s"], 3.0)
        self.assertAlmostEqual(summary["max_s"], 5.0)
        self.assertEqual(list(summary["per_turn_avg_s"].keys()), [1, 2, 3, 4, 5])


if __name__ == "__main__":
    unittest.main()
