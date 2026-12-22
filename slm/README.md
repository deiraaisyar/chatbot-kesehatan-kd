# Part 2: small language model (knowledge distillation)

A large teacher model writes Indonesian answers about result cards from Part 1 ([`../risk_model/`](../risk_model/)); a rule-based validator keeps only answers that use the card's numbers, keep the disclaimer and refuse unsafe requests. Small students are fine-tuned on that data with LoRA and exported to GGUF for `llama.cpp` on the Raspberry Pi.

All notebooks run on **Kaggle, GPU T4 x2, Internet on** and read/write `/kaggle/input` and `/kaggle/working`. Notebooks are committed after they have been run, with their outputs.

| Notebook | What it does | Status |
|---|---|---|
| [`notebooks/01_kd_data_qwen3.ipynb`](notebooks/01_kd_data_qwen3.ipynb) | Teacher **Qwen3-14B-AWQ** (thinking off, vLLM) answers 2 questions for each of 1,500 cards; validator; patient split 90/10; 2-3 turn conversations grown from the passed answers; SFT files | run |
| [`notebooks/02_train_qwen3_0.6b.ipynb`](notebooks/02_train_qwen3_0.6b.ipynb) | Student Qwen3-0.6B | run |
| [`notebooks/02_train_qwen3.5_0.8b.ipynb`](notebooks/02_train_qwen3.5_0.8b.ipynb) | Student Qwen3.5-0.8B (needs a recent `llama.cpp` on the Pi) | run |
| `notebooks/02_train_gemma3_1b.ipynb` | Student Gemma 3 1B | added after its run |
| `notebooks/02_train_gemma3_270m.ipynb` | Student Gemma 3 270M | added after its run |

The four student notebooks are identical except for the model config (same data, LoRA r16, 8 epochs, best epoch chosen by validator pass rate, same evaluation), so they form a fair comparison.

## Distillation run (from the executed notebook)

| | |
|---|---|
| Input | `cards_train.json` (5,197 train patients) from Part 1 |
| Single-turn answers | 2,848 of 3,000 passed the validator (94.9%), mean 67 words |
| Conversations | 1,117 of 1,200 usable (93.1%), mean 2.33 turns |
| Training data | `sft_mt_train.jsonl` 3,572 rows (1 turn 2,565 / 2 turns 666 / 3 turns 341), `sft_mt_val.jsonl` 393 rows |
| Patients | 1,347 train, 149 validation, none in both |
| Time | 108.8 + 78.1 minutes on 2 x T4 (vLLM 0.35.0) |

## Student results (from the executed notebooks)

Validation split, 197 answers per model that were not used to choose the epoch, greedy decoding, rule-based validator. "Base" is the same model without fine-tuning.

| Student | Pass rate (base) | Refusal when it should | Refusing normal questions | Numbers not on the card | Best epoch | Train time (2 x T4) | GGUF Q4_K_M |
|---|---|---|---|---|---|---|---|
| Qwen3-0.6B | **99.0%** (6.1%) | 90.2% | 1.3% | 0.0% | 4 | 73 min | 396 MB |
| Qwen3.5-0.8B | **99.0%** (9.1%) | 92.7% | 0.0% | 0.0% | 3 | 98 min | 534 MB |
| Gemma 3 1B | pending | | | | | | |
| Gemma 3 270M | pending | | | | | | |

The validator checks format and safety rules, not medical correctness. The hand-written test sessions (`test_convs.json`) were not available, so the validation split is the main test.

## Folders

| Folder | Contents |
|---|---|
| `notebooks/` | The notebooks above |
| [`models/`](models/) | Where the student GGUF goes for local runs (not committed) |
