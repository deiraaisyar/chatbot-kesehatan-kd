# Notebooks (Part 2)

All notebooks run on Kaggle (GPU T4 x2, Internet on) and are committed after a run, with their outputs.

| Notebook | Input | Output |
|---|---|---|
| `01_kd_data_qwen3.ipynb` | `risk_model/cards/cards_train.json` | `sft_mt_train.jsonl`, `sft_mt_val.jsonl`, `kd_summary_qwen3.json`, raw teacher answers, `cards_train.json` copy, a template for hand-written test sessions |
| `02_train_qwen2.5_0.5b.ipynb` | Output of notebook 01 | Fine-tuned Qwen2.5-0.5B: `results/` and a GGUF Q4_K_M |
| `02_train_qwen3_0.6b.ipynb` | Output of notebook 01 | Fine-tuned Qwen3-0.6B: `results/` and a GGUF Q4_K_M |
| `02_train_qwen3.5_0.8b.ipynb` | Output of notebook 01 | Fine-tuned Qwen3.5-0.8B: `results/` and a GGUF Q4_K_M |
| `02_train_gemma3_1b.ipynb` | Output of notebook 01 | Fine-tuned Gemma 3 1B: `results/` and a GGUF Q4_K_M |
| `02_train_gemma3_270m.ipynb` | Output of notebook 01 | Fine-tuned Gemma 3 270M: `results/` and a GGUF Q4_K_M |

The student notebooks share the same data, training settings and evaluation; the differences are listed in [`../README.md`](../README.md). Gemma models are gated: accept the license on Hugging Face and add a Kaggle secret named `HF_TOKEN`.

Each student writes `headline.json`, `config.json`, `epochs.csv`, `loss_per_epoch.csv`, `training_log.json`, `epoch_answers.jsonl`, `val_answers.jsonl` and, when hand-written sessions exist, `session_answers.jsonl` to `results/`. These files are what the comparison charts are drawn from. Overview and results: [`../README.md`](../README.md).
