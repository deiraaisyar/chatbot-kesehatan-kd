# Risk models

The files the API loads at start-up.

| File | Contents |
|---|---|
| `hipertensi.onnx` | CatBoost classifier for hypertension |
| `diabetes.onnx` | CatBoost classifier for diabetes |
| `kolesterol_tinggi.onnx` | CatBoost classifier for high cholesterol |
| `meta.json` | Feature order (`age`, `male`, `bmi`, `sbp`, `dbp`, `smoker`, `waist`, `hdl`, `fam_dm`, `fam_mi`, `vig_rec`, `mod_rec`) and the three targets |
| `risk_levels.json` | Per disease: prevalence in train and the cut-offs for the levels low, medium and high |

Each model takes the 12 features in the order of `meta.json` (empty values as missing) and returns P(positive). Each file is about 0.7 MB. They are produced by the notebook; do not edit them by hand. The loader is [`../../app/risk.py`](../../app/risk.py).
