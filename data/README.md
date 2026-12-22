# Raw data (not committed)

Part 1 is trained on NHANES (CDC), cycle 2017 to March 2020, public-domain US government data. Download the `.xpt` files listed at the top of [`../risk_model/notebooks/01_risk_classifier.ipynb`](../risk_model/notebooks/01_risk_classifier.ipynb) from the CDC NHANES website into:

```
data/nhanes_raw_2017_2020/   (P_*.xpt files of the 2017-March 2020 cycle)
data/nhanes_extra/           (extra questionnaire files used by the notebook)
```

Everything the notebook produces from them is committed under [`../risk_model/`](../risk_model/).
