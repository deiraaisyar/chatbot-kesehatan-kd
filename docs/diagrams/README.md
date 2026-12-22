# Diagrams

`capstone_things.drawio` is one draw.io file with five pages. Open it with draw.io (desktop or diagrams.net).

| Page | Shows |
|---|---|
| Flow Overview | The whole pipeline from the 12 input values to the guarded answer. The percentages are what the deployed models return for this example |
| KD Dataset Flow | How the training data is built: card selection, teacher answers, validator, multi-turn conversations, split |
| KD Dataset Example (Slide) | A real conversation from the Qwen3-14B run (validation patient 113760) and a real rejected answer from another patient, coloured for slides |
| KD Dataset Example | The same example in black and white for print |
| Student Training | How the five students are fine-tuned, how the best epoch is chosen, the test results and the GGUF export |

Colours follow the paper palette in [`../paper/colors.tex`](../paper/colors.tex) and [`../paper/figures/palette.py`](../paper/figures/palette.py): one colour means one thing across diagrams and charts.

All numbers come from the executed notebooks in [`../../slm/notebooks/`](../../slm/notebooks/).
