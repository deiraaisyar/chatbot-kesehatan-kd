# Paper

LaTeX source of the conference paper (Springer LNCS format, `llncs` class): "An Offline Health-Risk Chatbot on Raspberry Pi 4 Using CatBoost and Distilled Small Language Models".

## Status

| Part | State |
|---|---|
| 3.3, 4, 5, 6, 7.1, 7.5 | Written |
| 7.2 to 7.4 | Figures are in place, the text is still to be written |
| 8.3 | Empty tables, to be filled with measurements on the Raspberry Pi |
| Abstract, 1, 2, 3.1, 3.2, 8.1, 8.2, 9, 10 | To be written |

An unwritten part carries a `\guide{...}` note (grey italics in the PDF) that says what it must contain. Delete the note once the part is written.

## Files

| Path | Contents |
|---|---|
| `main.tex` | Title, authors, and the list of sections |
| `sections/` | One file per section: abstract, introduction, related work, system overview, risk models, result card, distillation, evaluation, deployment, discussion, conclusion |
| `colors.tex` | The colour palette for LaTeX |
| `figures/*.pdf` | Three diagrams (Fig. 1 to 3) and three result charts (Fig. 4 to 6), described in [`figures/`](figures/) |
| `figures/palette.py` | The same palette for matplotlib, with marker and line styles; `palette_preview.png` shows it |
| `references.bib` | Bibliography (only cited entries) |
| `paper.pdf` | A compiled copy of the current draft |

## Build

```bash
cd docs/paper
latexmk -pdf main.tex
```

`latexmk` also runs BibTeX. Build output is git-ignored; copy `main.pdf` to `paper.pdf` to update the committed copy.

## Conventions

- Put a figure or table right after the paragraph that mentions it, and fix it with `[H]`. Use `[!ht]` for a large one that would leave a big gap on the page.
- In the example table of Section 7.5, `\good{...}` gives a yellow highlight and `\bad{...}` a red one.
