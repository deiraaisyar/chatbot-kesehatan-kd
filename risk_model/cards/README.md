# Result cards

JSON cards built by the rule engine from the model probabilities.

| File | Contents |
|---|---|
| `cards_train.json` | 5,197 cards, one per training patient. Input of the knowledge-distillation notebook in [`../../slm/`](../../slm/) |
| `cards_sample.json` | 10 example cards, used by the tests to check that `app/card.py` reproduces the notebook |

Each card has the fields `versi`, `pasien`, `kategori`, `risiko` (probability, rounded percentage and level for each disease), `data_tidak_lengkap`, `peringatan` and `disclaimer`, plus `id_pasien` (and `jenis_contoh` in the sample file). The format is described in [`../README.md`](../README.md).
