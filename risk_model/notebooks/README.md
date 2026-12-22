# Notebooks (Part 1)

| Notebook | What it does |
|---|---|
| `01_risk_classifier.ipynb` | Cleaning, split, leakage and feature ablations, model comparison, calibration, ONNX export, rule engine and card export. Committed with its outputs |

Run it top to bottom on a laptop CPU (about 2 minutes). It finds the repository root itself, reads the raw NHANES files from `data/` (see [`../../data/README.md`](../../data/README.md)) and rewrites [`../data/`](../data/), [`../models/`](../models/), [`../cards/`](../cards/) and [`../results/`](../results/). A re-run reproduces the committed CSV and JSON files byte for byte.
