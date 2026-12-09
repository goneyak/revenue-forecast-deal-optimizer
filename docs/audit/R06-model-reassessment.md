# R06 — XGBoost reassessment

Evidence: [successful common-origin benchmark run 48205677281](https://github.com/goneyak/revenue-forecast-deal-optimizer/actions/runs/48205677281), head e697300b20a080797c2a33be4a0bfa0b32984819. Original dataset, hyperparameters and four fixed origins retained. These are post-project results, not the original team submission.

## MAPE (%) by cumulative forecast prefix

| Model | 1 day | 7 days | 14 days | 30 days |
|---|---:|---:|---:|---:|
| Historical mean | 8.748562 | 6.833319 | 7.041707 | 6.395817 |
| Last-28-day mean | 8.574685 | 6.940084 | 7.221103 | 6.400931 |
| Same-weekday four-week mean | 9.057243 | 7.948130 | 7.564111 | 6.680940 |
| Naive | 8.863652 | 9.634658 | 8.985562 | 8.420504 |
| Seasonal naive (7) | 12.739886 | 10.735721 | 9.519434 | 8.470788 |
| XGBoost (origin-safe) | 7.690658 | 7.165212 | 7.465180 | 6.600752 |

## 30-day metrics (fold macro means)

| Model | MAPE % | MAE | RMSE | WAPE % | Bias | Within 10% |
|---|---:|---:|---:|---:|---:|---:|
| Historical mean | 6.395817 | 11338.605591 | 22483.482274 | 7.282863 | -4311.189026 | 80.00% |
| Last-28-day mean | 6.400931 | 11260.640911 | 22220.838110 | 7.235174 | -3327.677798 | 85.00% |
| XGBoost | 6.600752 | 11607.927983 | 22655.645817 | 7.461634 | -3797.450001 | 80.00% |

XGBoost 30-day MAPE exceeds the historical mean by 0.204935 percentage points (approximately 3.20% relative). It meets the original within-10% threshold but does not beat the historical mean on MAPE; the recent mean also improves MAE, RMSE, WAPE, absolute bias and within-10% relative to XGBoost. One-day MAPE is lowest for XGBoost, but the one-day estimate is based on only four observations.

## Decision and limits

Retain XGBoost as the original integrated scenario-model family, not as a proven superior forecasting method. For a standalone revenue forecast on this synthetic dataset, simple averages are the stronger descriptive benchmark. No automatic model replacement, tuning or post-hoc threshold adjustment is made. Any production selection needs representative data and a fresh evaluation. The four origins are reused from the original project and do not justify a statistical superiority claim. Scenario response is not causal uplift.

The companion paired analysis reports fold-level dispersion, win counts and peak-day error contribution without treating four folds as sufficient for formal inference. Its execution must be verified separately. The original report and historical 6.50% MAPE remain unchanged; later documentation must distinguish reported, reproduced (6.453077%) and corrected (6.600752%) metrics.
