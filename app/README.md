# Backend API

FastAPI service that joins both parts of the project. It loads the three CatBoost ONNX models from [`../risk_model/models/`](../risk_model/models/), turns the probabilities into the result card, asks the local `llama.cpp` chat model to explain the card, checks the answer, and serves the dashboard from [`../dashboard/dist/`](../dashboard/dist/). It runs on the Raspberry Pi 4 with a single worker.

## Modules

| File | Part | Role |
|---|---|---|
| `main.py` | shared | FastAPI application, routes, static dashboard |
| `config.py` | shared | Settings read from environment variables |
| `schemas.py` | shared | Request models for the v1 API |
| `contract.py` | shared | API and card contract shared with the dashboard |
| `store.py` | shared | In-memory assessment and chat-session stores (nothing is written to disk) |
| `risk.py` | Part 1 | Runs the three ONNX sessions in the trained feature order |
| `card.py` | Part 1 | Deterministic result-card builder, a port of the notebook rule engine |
| `chat.py` | Part 2 | Client for the local `llama.cpp` OpenAI-compatible chat server |
| `prompt.py` | Part 2 | System prompt and card text; must match the training data exactly |
| `guard.py` | Part 2 | Rejects invented numbers, wrong levels, drug names, missing disclaimers and unsafe red-flag handling |

`card.py` and `prompt.py` are tied to the notebooks that produced the data. Changing a threshold, label or punctuation here silently changes what the model was trained on, so change the notebook first.

## Endpoints

| Endpoint | Auth | Purpose |
|---|---|---|
| `GET /v1/health` | no | Risk-model status, chat availability, versions |
| `GET /v1/meta` | bearer | Form schema, labels, chat capabilities, disclaimer |
| `POST /v1/assessments` | bearer | 12 values to probabilities and result card |
| `GET /v1/assessments/{id}` | bearer | Retrieve a stored assessment |
| `POST /v1/assessments/{id}/chat` | bearer | Ask about that assessment |

Interactive documentation is served at `/docs`.

## Run locally

```bash
HEALTH_API_TOKEN=dev-token python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/`. Without a chat server the API still answers assessments and reports chat as unavailable. On Windows use [`../scripts/dev.ps1`](../scripts/dev.ps1). On the Pi the service is `deploy/health-api.service` (see [`../deploy/README.md`](../deploy/README.md)).

## Configuration

All settings are environment variables; empty values fall back to the default. The Pi file is [`../deploy/api.env.example`](../deploy/api.env.example).

| Variable | Default | Meaning |
|---|---|---|
| `HEALTH_API_TOKEN` | empty | Bearer token required by the protected endpoints |
| `RISK_MODEL_DIR`, `META_PATH`, `RISK_LEVELS_PATH` | `risk_model/models/...` | Locations of the ONNX models and their metadata |
| `DASHBOARD_DIR` | `dashboard/dist` | Static dashboard served at `/` |
| `CHAT_BASE_URL` | `http://127.0.0.1:8080` | Address of `llama-server` |
| `CHAT_MULTI_TURN` | `1` | Allow follow-up questions in one session |
| `CHAT_MAX_TURNS` | `5` | Replies per session |
| `CHAT_MAX_TOKENS` | `320` | Longest answer |
| `CHAT_TEMPERATURE`, `CHAT_TOP_P` | `0`, `1` | Greedy decoding, as in the evaluation |
| `CHAT_TIMEOUT_SECONDS` | `170` | Wait for one answer |
| `ASSESSMENT_TTL_SECONDS`, `SESSION_TTL_SECONDS` | `7200`, `1800` | How long data stays in memory |
| `CORS_ORIGINS` | `http://127.0.0.1:4173`, `http://localhost:4173` | Allowed origins for the dev server |
| `RISK_MODEL_VERSION`, `CHAT_MODEL_VERSION` | see `config.py` | Labels shown by `/v1/health` |

## Tests

[`../tests/`](../tests/) covers this package.
