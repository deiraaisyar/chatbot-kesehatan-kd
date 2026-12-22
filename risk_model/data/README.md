# Processed data

Output of the notebook. The raw NHANES files are not committed (see [`../../data/README.md`](../../data/README.md)).

| File | Rows | Contents |
|---|---|---|
| `train.csv` | 5,197 | `SEQN`, the 12 features, and labels `htn`, `dm_comp`, `hichol` |
| `val.csv` | 1,114 | Same columns, used to choose thresholds |
| `test.csv` | 1,114 | Same columns, touched only for the final metrics |
| `teacher_train.csv`, `teacher_val.csv`, `teacher_test.csv` | 5,197 / 1,114 / 1,114 | `SEQN` and the model probabilities for each disease (soft labels). The train file holds out-of-fold probabilities; `teacher_test.csv` is also used by the ONNX parity test |

The split is 70/15/15, stratified on the label combination, from 7,425 adults of NHANES 2017 to March 2020. `SEQN` is the public NHANES participant number.
