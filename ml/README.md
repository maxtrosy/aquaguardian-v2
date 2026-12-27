# AquaGuardian ML

Trains the model that tells when a reading is strange for a pond, even inside its limits.
How it works and what it achieves is in [docs/MODEL.md](../docs/MODEL.md).

```bash
pip install -r ml/requirements.txt
python ml/train.py               # under a minute; writes apps/api/app/ml/forecaster.json
python ml/evaluate.py            # a minute and a half
python ml/evaluate.py --unseen   # on ponds that work differently from the training ones
```

The results in the docs come from `train.py` without options. Another version of PyTorch may give slightly
different weights, so run `evaluate.py` again after training and update the numbers.

| File | What it does |
|---|---|
| `simulate.py` | Simulated ponds: normal ones, nine kinds of fault, and ponds unlike the training ones |
| `train.py` | Trains the network with PyTorch and sets the limits for about one false alarm a month |
| `evaluate.py` | Compares it with the pond limits, reading by reading, with the code the API runs |
| `autoencoder/` | The first model, kept for reference. The API no longer uses it |

What the API runs is in `apps/api/app/ml/`: `features.py` builds the inputs, for training too, and
`forecaster.py` makes the prediction in plain Python. Train again after changing `features.py`; a test fails if the
weights no longer match it.

All the data is simulated. To use real readings, `train.py` only needs a list of `Pond` with the hours and
values of each one.
