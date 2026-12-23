# Diagrams

`paper_diagrams.drawio` is the editable source of the three diagrams in the paper. Open it with draw.io (desktop or diagrams.net). The text uses the Inter font; install it so that the layout stays the same.

| Page | Shows | Used in the paper as |
|---|---|---|
| 1 Flow Overview | From the form to the checked answer: CatBoost risk percentages, result card, student model, guard. The conversation is illustrative | Fig. 1, `flow_overview.pdf` |
| 2 KD Dataset | How the distillation dataset is built: teacher answers, rule filter, multi-turn conversations, split by patient. The example is real data from the Qwen3-14B run | Fig. 2, `kd_dataset.pdf` |
| 3 KD Training | LoRA fine-tuning of the five students, test and GGUF export | Fig. 3, `kd_training.pdf` |

After editing a page, export it as PDF (cropped to the diagram) over the matching file in [`../paper/figures/`](../paper/figures/) and rebuild the paper.
