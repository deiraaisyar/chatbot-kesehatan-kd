# Paper figures

| File | Contents |
|---|---|
| `flow_overview.pdf` | Fig. 1: from the form to the checked answer. The conversation in it is illustrative |
| `kd_dataset.pdf` | Fig. 2: how the distillation dataset is built, with a real example from the Qwen3-14B run |
| `kd_training.pdf` | Fig. 3: LoRA fine-tuning of the five students, test and export |
| `fig_results.pdf` | Fig. 4: pass rate of the five students before and after fine-tuning, and file size against pass rate |
| `fig_loss.pdf` | Fig. 5: training and validation loss per epoch, with the chosen epoch |
| `fig_rules.pdf` | Fig. 6: share of answers that break each validator rule, before and after fine-tuning |
| `palette.py` | The colour palette for matplotlib: disease colours, model colours, status colours, risk-level markers and line styles. Call `apply_style()` once, then take colours from the dictionaries (for example `DISEASE["hypertension"]`) so that one colour keeps one meaning in every chart |
| `palette_preview.png` | A swatch sheet and a sample chart drawn with example data, not results |

The editable source of the three diagrams is [`../../diagrams/paper_diagrams.drawio`](../../diagrams/paper_diagrams.drawio).

The three charts are drawn from the saved `results/` files of the five training notebooks.

The same palette for LaTeX is in [`../colors.tex`](../colors.tex).
