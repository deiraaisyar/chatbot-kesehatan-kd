# Paper figures

| File | Contents |
|---|---|
| `flow_overview.pdf` | Fig. 1: from the form to the checked answer. The conversation in it is illustrative |
| `kd_dataset.pdf` | Fig. 2: how the distillation dataset is built, with a real example from the Qwen3-14B run |
| `kd_training.pdf` | Fig. 3: LoRA fine-tuning of the five students, test and export |
| `palette.py` | The colour palette for matplotlib: disease colours, model colours, status colours, risk-level markers and line styles. Call `apply_style()` once, then take colours from the dictionaries (for example `DISEASE["hypertension"]`) so that one colour keeps one meaning in every chart |
| `palette_preview.png` | A swatch sheet and a sample chart drawn with example data, not results |

The same palette for LaTeX is in [`../colors.tex`](../colors.tex).
