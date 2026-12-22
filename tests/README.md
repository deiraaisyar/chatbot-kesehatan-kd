# Backend tests

Python `unittest` tests for [`../app/`](../app/). They use mocked ONNX and chat backends, so no model files or `llama-server` are needed, except where noted.

| File | What it checks |
|---|---|
| `test_api.py` | Health, auth, assessment, validation errors, chat sessions, guard fallback, multi-turn windows |
| `test_card.py` | The card builder reproduces all 10 cards in `risk_model/cards/cards_sample.json`, and the red-flag warning |
| `test_prompt_guard.py` | The system prompt equals the training prompt; guard accepts a good answer and rejects drugs, wrong levels, truncation, missing disclaimer, unsafe red flags |
| `test_onnx_parity.py` | The ONNX models reproduce the held-out predictions in `risk_model/data/teacher_test.csv` (runs when `onnxruntime` is installed) |

## Run

```bash
python -m unittest discover -s tests -v
```

On Windows, [`../scripts/test.ps1`](../scripts/test.ps1) also runs the dashboard tests in [`../dashboard/test/`](../dashboard/test/).
