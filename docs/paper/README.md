# Paper

LaTeX source of the conference paper (Springer LNCS format, `llncs` class): "An Offline Health-Risk Chatbot on Raspberry Pi 4 Using CatBoost and Distilled Small Language Models".

## Status

The structure is complete: ten sections and their subsections. Each part carries a `\guide{...}` note (grey italics in the PDF) that says what it must contain. Delete the note once the part is written. The results section ([`sections/07-evaluation.tex`](sections/07-evaluation.tex)) is on hold until the language-model experiments are re-run.

## Files

| Path | Contents |
|---|---|
| `main.tex` | Title, authors, and the list of sections |
| `sections/` | One file per section: abstract, introduction, related work, system overview, risk models, result card, distillation, evaluation, deployment, discussion, conclusion |
| `colors.tex` | The colour palette for LaTeX |
| `figures/*.pdf` | The three diagrams: system overview (Fig. 1), distillation dataset (Fig. 2) and student training (Fig. 3) |
| `figures/palette.py` | The same palette for matplotlib, with marker and line styles; `palette_preview.png` shows it |
| `references.bib` | Bibliography (not yet cited in the text) |
| `paper.pdf` | A compiled copy of the current draft |

## Build

```bash
cd docs/paper
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex
```

Enable the two bibliography lines at the end of `main.tex` and run `bibtex main` once citations exist. Build output is git-ignored; copy `main.pdf` to `paper.pdf` to update the committed copy.
