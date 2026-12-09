# R02 — Historical reproduction protocol

Status: historical reproduction executed successfully (run 48204124007).

The workflow checks out original commit `c5da468209f864d758877cee9e116f93fb1033d0` and runs the unchanged README pipeline. This deliberately retains the legacy temporal leakage and scenario assumptions, solely to establish historical comparability. It does not represent valid prospective forecasting performance.

## Comparison targets

| Metric | Original report |
|---|---:|
| Mean fold MAPE | 6.50% |
| Within 10% | 83.33% |
| Scenario rows considered | 120 |
| Rows passing initial filter | 60 |
| Positive profit and ROI candidates | 14 |

The workflow records the positive candidate row count and distinct dates separately because the original wording is ambiguous. It records the exact source commit, CSV SHA-256, resolved dependency versions, per-fold metrics, scenario parameters and generated outputs. The comparison is descriptive; discrepancies do not fail the run, whereas execution errors do.

Python 3.11 is a reproduction-environment choice, not a verified original version. Original package versions and anomaly-filtering configuration are unknown; current requirements are used as written. No data, model parameters, team attribution, original report or objectives are changed.

## Evidence

See the R02 original reproduction workflow run summary and its `r02-original-reproduction` artifact. The run was inspected successfully. Reported metrics remain historical; reproduced metrics are separate.

Local clone was blocked by network/DNS restrictions in the audit environment, so execution is delegated to repository CI.

## Verified reproduction results

[Run 48204124007](https://github.com/goneyak/revenue-forecast-deal-optimizer/actions/runs/48204124007) completed successfully on the unmodified original source. MAPE 6.453076833437806%; within 10% 80.83333333333333%; 120 scenario rows considered, 64 passing the initial model filter, 18 positive profit/ROI proxy rows across 14 unique dates. These are legacy results with known leakage, not prospective model validation.
