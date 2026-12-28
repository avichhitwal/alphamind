# Offline walk-forward pipeline report

## Verification

The feature branch was clean and synchronized at
`f923022e60d3f3e9ea722955c62747165594b58d` before changes.

## Fold design

The pilot has 120 synthetic daily observations per instrument. The latest 20% of dates is reserved
as untouched test data. The remaining 80% is divided into an initial 60%-of-total-dates training
block and 3 evaluation blocks. With 120 dates:

| Fold | Training start | Training end | Evaluation start | Evaluation end |
|---|---|---|---|---|
| 1 | 2025-01-01 | 2025-03-09 | 2025-03-10 | 2025-03-17 |
| 2 | 2025-01-01 | 2025-03-17 | 2025-03-18 | 2025-03-25 |
| 3 | 2025-01-01 | 2025-03-25 | 2025-03-26 | 2025-04-02 |

Test: 2025-04-03 onward (target-complete rows).

Training expands; each fold evaluation is strictly later than its training boundary. Labels whose
entry or exit overlaps the subsequent partition are removed. The target convention is:

- feature/forecast origin: close t
- signal/forecast: after close t
- execution: close t+1
- exit: close t+6
- target: close[t+6] / close[t+1] - 1

## Directional convention

Zero-return predictions are assigned no sign. Directional accuracy is the fraction of observations
for which `sign(actual) == sign(prediction)`. For the zero-return naive model, predictions have
sign zero and the implementation returns 0 when the prediction vector contains no nonzero values.
This is explicitly not interpreted as all-zero predictions being correct.

Constant/nonconstant correlation is `null` when actual or prediction variance is zero.

## Synthetic results

Including folds and final test, mean MAE/RMSE:

| Model | Mean MAE | Mean RMSE | Naive-relative MAE |
|---|---:|---:|---:|
| naive | 0.02278177844060246 | 0.02780712602061797 | baseline |
| ridge | 0.023164736172658462 | 0.02801175480334712 | +1.6809826021900065% |
| momentum | 0.030356269018162067 | 0.036085960321274535 | +33.248021427774455% |

These are artificial-fixture results, not market performance.
