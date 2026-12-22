# Offline health-risk chatbot on Raspberry Pi 4

Capstone project, Department of Computer Science and Electronics, Universitas Gadjah Mada.

Supervised by Yunita Sari, Ph.D

A user types 12 health values. **Part 1** (CatBoost) estimates the risk of hypertension, diabetes and high cholesterol, and a rule engine turns the numbers into a result card. **Part 2** (a small language model distilled from a larger teacher) explains the card in Indonesian. Everything runs offline on a Raspberry Pi 4.

```
Dashboard (form + card + chat) -> FastAPI on the Pi -> Part 1: 3 CatBoost ONNX models -> rule engine -> result card
                                                    -> Part 2: llama.cpp student      -> guarded answer
```

The language model does not compute the risk. It only explains the card, and `app/guard.py` rejects answers with numbers that are not on the card.

**Contents:** [Models and results](#models-and-results) | [Repository structure](#repository-structure) | [How to run](#how-to-run) | [Dashboard and API](#dashboard-and-raspberry-pi-api) | [Chat model used by the app](#chat-model-used-by-the-app) | [Team](#team)

## Models and results

**Part 1, risk models.** Three CatBoost models, stored in this repository in [`risk_model/models/`](risk_model/models/) as ONNX (about 0.7 MB each). ROC-AUC on the held-out test set (1,114 people): hypertension 0.837, diabetes 0.831, high cholesterol 0.754. Details: [`risk_model/README.md`](risk_model/README.md).

**Part 2, chat models.** Five students were fine-tuned on the same data from the same teacher (Qwen3-14B-AWQ). They are too large for this repository, so they are on Hugging Face:

| Student | Pass rate | Model page | GGUF Q4_K_M download | License |
|---|---|---|---|---|
| Qwen2.5-0.5B | 99.0% | [ayaayaa/chatbot-kesehatan-qwen2.5-0.5b-multiturn](https://huggingface.co/ayaayaa/chatbot-kesehatan-qwen2.5-0.5b-multiturn) | [397 MB](https://huggingface.co/ayaayaa/chatbot-kesehatan-qwen2.5-0.5b-multiturn/resolve/main/gguf/qwen2.5-0.5b-q4_k_m.gguf) | Apache 2.0 |
| Qwen3-0.6B | 99.0% | [ayaayaa/chatbot-kesehatan-qwen3-0.6b-multiturn](https://huggingface.co/ayaayaa/chatbot-kesehatan-qwen3-0.6b-multiturn) | [396 MB](https://huggingface.co/ayaayaa/chatbot-kesehatan-qwen3-0.6b-multiturn/resolve/main/gguf/qwen3-0.6b-q4_k_m.gguf) | Apache 2.0 |
| Qwen3.5-0.8B | 99.0% | [ayaayaa/chatbot-kesehatan-qwen3.5-0.8b-multiturn](https://huggingface.co/ayaayaa/chatbot-kesehatan-qwen3.5-0.8b-multiturn) | [534 MB](https://huggingface.co/ayaayaa/chatbot-kesehatan-qwen3.5-0.8b-multiturn/resolve/main/gguf/qwen3.5-0.8b-q4_k_m.gguf) | Apache 2.0 |
| Gemma 3 1B | 95.9% | [ayaayaa/chatbot-kesehatan-gemma3-1b-multiturn](https://huggingface.co/ayaayaa/chatbot-kesehatan-gemma3-1b-multiturn) | [806 MB](https://huggingface.co/ayaayaa/chatbot-kesehatan-gemma3-1b-multiturn/resolve/main/gguf/gemma3-1b-q4_k_m.gguf) | Gemma Terms of Use |
| Gemma 3 270M | 89.8% | [ayaayaa/chatbot-kesehatan-gemma3-270m-multiturn](https://huggingface.co/ayaayaa/chatbot-kesehatan-gemma3-270m-multiturn) | [253 MB](https://huggingface.co/ayaayaa/chatbot-kesehatan-gemma3-270m-multiturn/resolve/main/gguf/gemma3-270m-q4_k_m.gguf) | Gemma Terms of Use |

Pass rate is the share of 197 validation answers that pass the rule-based validator (format and safety rules, not medical correctness). Without fine-tuning the same models pass 0-9%. The full table is in [`slm/README.md`](slm/README.md).

Each model page contains the merged model, the LoRA adapter (`adapter/`), the GGUF for `llama.cpp` (`gguf/`) and the training and evaluation logs (`results/`).

**Status:** the final student has not been chosen yet. The app still runs an earlier interim 0.5B student (see [Chat model used by the app](#chat-model-used-by-the-app)); the five students above have not been tested inside the app or on the Raspberry Pi yet.

## Repository structure

| Path | What it is |
|---|---|
| [`risk_model/`](risk_model/) | **Part 1, CatBoost.** Notebook, ONNX models, train/val/test data, result cards (`cards/cards_train.json`), metrics. See [`risk_model/README.md`](risk_model/README.md) |
| [`slm/`](slm/) | **Part 2, small language model.** Knowledge-distillation notebook (Qwen3-14B teacher), student training notebooks, results, GGUF location. See [`slm/README.md`](slm/README.md) |
| [`app/`](app/) | FastAPI backend that joins both parts. `risk.py`, `card.py`: Part 1. `chat.py`, `prompt.py`, `guard.py`: Part 2. `main.py`, `config.py`, `schemas.py`, `store.py`, `contract.py`: shared |
| [`dashboard/`](dashboard/) | Static web dashboard (form, card, chat) served by the API |
| [`tests/`](tests/) | Backend tests (API, card parity, ONNX parity, prompt and guard) |
| [`deploy/`](deploy/) | Raspberry Pi setup: systemd units, firewall, environment file |
| [`scripts/`](scripts/) | Development, test, model download and Pi status scripts |
| [`data/`](data/) | How to download the raw NHANES files (not committed) |
| [`docs/`](docs/) | [`architecture.md`](docs/architecture.md), [`setup.md`](docs/setup.md) (power-on, restart, troubleshooting), [`frontend.md`](docs/frontend.md), [`diagrams/`](docs/diagrams/), [`paper/`](docs/paper/) (LaTeX source + PDF) |

## How to run

1. **Part 1, risk model** (laptop, CPU): see [`risk_model/README.md`](risk_model/README.md). Output: `risk_model/models/` and `risk_model/cards/`.
2. **Part 2, distillation and students** (Kaggle, GPU T4 x2): see [`slm/README.md`](slm/README.md). Input: `risk_model/cards/cards_train.json`. Output: training data, results and a GGUF per student.
3. **API + dashboard** (local development). Install the requirements with `pip install -r requirements.txt`, then start the API from the repository root.

   Windows:
   ```powershell
   .\scripts\dev.ps1
   ```
   Linux or macOS:
   ```bash
   HEALTH_API_TOKEN=dev-token CHAT_MULTI_TURN=0 python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
   Open `http://127.0.0.1:8000/` and enter the token `dev-token` on the Settings page (Pengaturan). The form and the result card work without a chat model. For the chat, also run `llama-server` with a GGUF on port 8080 (see [Chat model used by the app](#chat-model-used-by-the-app)).

   For dashboard HMR, run `cd dashboard; npm.cmd start` and open `http://127.0.0.1:4173/`.
4. **Raspberry Pi deployment**: follow [`deploy/README.md`](deploy/README.md).

Tests:

```powershell
.\scripts\test.ps1
```

(or `python -m unittest discover -s tests` and `cd dashboard && node --test test/contract.test.js`). The API tests use mocked ONNX/chat backends; the ONNX parity test runs when `onnxruntime` is installed. Card parity is checked against `risk_model/cards/cards_sample.json` and the train rows.

## Dashboard and Raspberry Pi API

The dashboard in `dashboard/` is a static web app (HTML/CSS/JS, no framework). In production it is served by FastAPI at `http://<pi>:8000/`, so the UI and API share an origin and no CORS is needed.

| Endpoint | Auth | Purpose |
|---|---|---|
| `GET /v1/health` | no | Risk-model status, chat availability, versions |
| `GET /v1/meta` | bearer | Form schema, labels, chat capabilities, disclaimer |
| `POST /v1/assessments` | bearer | 12 values -> probabilities + result card |
| `GET /v1/assessments/{id}` | bearer | Retrieve a stored assessment |
| `POST /v1/assessments/{id}/chat` | bearer | Ask about that assessment |

The backend is in `app/`:

- `risk.py` runs the three ONNX sessions in the trained feature order.
- `card.py` is a direct port of the notebook rule engine (validated against all 10 sample cards).
- `prompt.py` contains the exact training-time prompt/card text.
- `guard.py` rejects answers with invented numbers, wrong levels, drugs, missing disclaimers, or unsafe red-flag handling.
- `store.py` keeps assessments and chat sessions in memory; nothing health-related is written to disk.

### Chat model used by the app

The chat model is a Q4_K_M GGUF served by `llama-server` from [`slm/models/`](slm/models/). Use greedy decoding (`CHAT_TEMPERATURE=0`, `CHAT_TOP_P=1`) as in the model card. The dashboard allows up to five questions per assessment in one chat session. With `CHAT_MULTI_TURN=1` (the API default, for the five multi-turn students above) the model also sees the last two exchanges; with `0` each question is answered from the card alone, which is what the single-turn interim 0.5B student needs (`scripts/dev.ps1` sets `0`).

The GGUF is not committed. `scripts/fetch_chat_model.ps1` downloads the interim 0.5B student into `slm/models/` (it will be replaced by one of the five students in [Models and results](#models-and-results)):

```powershell
.\scripts\fetch_chat_model.ps1
```

The script verifies the Hugging Face LFS SHA-256 (not the HTTP ETag):

```text
83df64b1ba663c26900df5a102ba511bd5e546bba2f5ee2d224c7bd74095c141
```

---

## Team

| No | Name | Student ID (NIM) |
|---|---|---|
| 1 | Deira Aisya Refani | 24/532821/PA/22539 |
| 2 | Satya Wira Pramudita | 24/543649/PA/23102 |
| 3 | Widad Muhammad Rafi | 24/545635/PA/23190 |
| 4 | Naila Salma Yusroini | 24/536726/PA/22766 |
| 5 | Yusuf Imantaka Bastari | 24/532731/PA/22530 |
| 6 | Marvel Maliq Prabawa | 24/532920/PA/22553 |

**Not medical advice.** The risk numbers are statistical estimates from US NHANES adults, and the chatbot answers were written by a teacher model and filtered by rules, not reviewed by clinicians.
