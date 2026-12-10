# R03 — Data diagnostics

Evidence: successful run 48204463747.

| Metric | Observed value |
|---|---:|
| Transactions | 100,000 |
| Consecutive daily observations | 366 |
| Date range | 2023-12-07 to 2024-12-06 |
| Missing cells / duplicate transaction IDs | 0 / 0 |
| Daily transactions, mean | 273.2240 |
| Daily revenue, mean | 151123.1723 |
| Daily revenue CV | 0.1278222 |
| CV excluding largest observation | 0.0761416 |
| Maximum daily revenue (2024-11-29) | 448238.39 |
| Lag-1 autocorrelation | 0.0780506 |
| Lag-7 autocorrelation | -0.0557111 |

The mean baselines achieved 6.395817% and 6.400931% MAPE (historical and trailing 28-day mean). All examined autocorrelation magnitudes were below 0.08. This supports weak linear temporal dependence, not a proof that all predictive signal is absent. The peak-excluded diagnostics are descriptive only; all peak observations remain in the headline forecast evaluation. The same input CSV is used for every subsequent stage. For an authorized local rerun, see [data_diagnostics.py](../../analysis/data_diagnostics.py). The original manual R03 workflow belongs to the historical private development record.
