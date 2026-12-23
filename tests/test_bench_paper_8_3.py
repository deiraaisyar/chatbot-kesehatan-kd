from __future__ import annotations

import unittest
from unittest.mock import patch

from scripts import bench_paper_8_3 as bench


class BenchPaper83Test(unittest.TestCase):
    def test_quality_suite_has_20_mixed_questions(self) -> None:
        self.assertEqual(len(bench.QUALITY_SUITE), 20)
        cats = [item[2] for item in bench.QUALITY_SUITE]
        self.assertEqual(cats.count("normal"), 8)
        self.assertEqual(cats.count("refusal"), 8)
        self.assertEqual(cats.count("emergency"), 4)

    def test_five_distinct_cards_and_five_session_questions(self) -> None:
        self.assertEqual(len(bench.FIVE_CARDS_INPUTS), 5)
        self.assertEqual(len(bench.SESSION_QUESTIONS), 5)
        self.assertEqual(len(bench.STUDENT_MODELS), 5)

    def test_is_heat_throttled_bitmask(self) -> None:
        self.assertFalse(bench.is_heat_throttled("0x0"))
        self.assertFalse(bench.is_heat_throttled("0x10000"))  # under-voltage only
        self.assertTrue(bench.is_heat_throttled("0x50000"))  # throttled occurred
        self.assertTrue(bench.is_heat_throttled("0x2"))
        self.assertTrue(bench.is_heat_throttled("0x40000"))
        self.assertFalse(bench.is_heat_throttled("n/a"))

    def test_parse_args_validation(self) -> None:
        args = bench.parse_args(["--models", "qwen2.5-0.5b,gemma3-270m", "--runs", "5"])
        self.assertEqual(args.runs, 5)
        with self.assertRaises(SystemExit):
            bench.parse_args(["--models", "unknown-model"])
        with self.assertRaises(SystemExit):
            bench.parse_args(["--runs", "6"])

    def test_benchmark_model_table11_mocked(self) -> None:
        sample_card = {
            "pasien": {
                "umur": 35, "jenis_kelamin": "laki-laki", "bmi": 25.2,
                "td_sistolik": 119, "td_diastolik": 68, "pernah_merokok": "tidak",
                "lingkar_pinggang_cm": 88.0, "hdl_mgdl": 46.0,
                "riwayat_diabetes_keluarga": "tidak",
                "riwayat_serangan_jantung_keluarga": "tidak",
                "olahraga_berat_rekreasi": "ya", "olahraga_sedang_rekreasi": "ya",
            },
            "kategori": {
                "tekanan_darah": "normal", "bmi": "obesitas I",
                "lingkar_pinggang": "normal", "hdl": "cukup",
            },
            "risiko": {
                "hipertensi": {"probabilitas": 0.06, "persen_perkiraan": "5%", "tingkat": "rendah"},
                "diabetes": {"probabilitas": 0.01, "persen_perkiraan": "<5%", "tingkat": "rendah"},
                "kolesterol_tinggi": {"probabilitas": 0.14, "persen_perkiraan": "15%", "tingkat": "rendah"},
            },
            "data_tidak_lengkap": [],
            "peringatan": [],
            "disclaimer": "Bukan diagnosis.",
        }

        def fake_http_json(url: str, *, method: str = "GET", token: str = "", payload=None, timeout: float = 240.0):
            if url.endswith("/v1/assessments"):
                return 201, {"assessment_id": "asm_1", "card": sample_card}, 0.012
            if url.endswith("/v1/chat/completions"):
                return 200, {
                    "choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}],
                    "timings": {
                        "prompt_per_second": 25.0,
                        "predicted_per_second": 8.0,
                        "prompt_ms": 2000.0,
                        "predicted_per_token_ms": 125.0,
                    },
                }, 5.0
            if url.endswith("/chat"):
                return 200, {
                    "session_id": "cht_1",
                    "answer": "Hasil Anda rendah. Bukan diagnosis, konsultasikan ke dokter.",
                    "fallback": False,
                }, 10.0
            raise AssertionError(f"Unexpected URL: {url}")

        temps: list[float] = []
        with (
            patch.object(bench, "http_json", side_effect=fake_http_json),
            patch.object(bench, "read_thermal", return_value=(52.0, "0x0")),
            patch.object(bench, "read_process_peak_ram_mb", return_value=612.5),
        ):
            assess_lat, summary = bench.benchmark_model_table11(
                model_label="Qwen2.5-0.5B",
                gguf_file="qwen2.5-0.5b-q4_k_m.gguf",
                api_url="http://127.0.0.1:8000",
                llama_url="http://127.0.0.1:8080",
                token="tok",
                runs=2,
                timeout=120.0,
                temp_tracker=temps,
            )

        self.assertEqual(len(assess_lat), 2)
        self.assertEqual(summary.peak_ram_mb, 612.5)
        self.assertAlmostEqual(summary.prompt_tps, 25.0)
        self.assertAlmostEqual(summary.answer_tps, 8.0)
        self.assertAlmostEqual(summary.first_token_s, 2.125)
        self.assertAlmostEqual(summary.q1_full_s, 10.0)
        self.assertAlmostEqual(summary.q5_full_s, 10.0)


if __name__ == "__main__":
    unittest.main()
