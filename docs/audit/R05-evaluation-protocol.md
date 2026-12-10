# R05 — Aligned evaluation protocol

This retrospective evaluation uses the original unmodified synthetic CSV and the R04 corrected XGBoost pipeline, with original hyperparameters. No model selection or tuning on evaluation folds.

- Four expanding origins, each predicting the subsequent 30 consecutive calendar days; all last 120 observations are scored, including the peak.
- Every model receives the same raw historical window. XGBoost supervised rows begin one day later for lag construction; no holdout data enters its training or observed regressors.
- Historical mean, fixed last-28-day mean, fixed four-week same-weekday mean, last-value naive and recursive weekly seasonal naive serve as transparent baselines. No actual holdout observations are used during any rollout.
- Evaluate cumulative prefixes of 1, 7, 14 and 30 days. Each prefix is from the same fixed-origin 30-day forecast, not a new daily rolling forecast.
- MAPE, MAE, RMSE, WAPE and within-10% use original revenue units; bias is mean forecast minus actual. WAPE is sum absolute errors divided by sum actual revenue. Summary metrics are arithmetic means of fold-level metrics (macro averaging), not pooled WAPE/RMSE.
- Reject missing days, nonpositive revenue and invalid fold geometry. The current synthetic dataset meets these requirements.
- Persist individual predictions, fold metrics, aggregated metrics and a fold manifest. CI validates metric formulas, fold geometry and fixed-origin baseline behavior in addition to R04 regression tests.

Run with a separately authorized local input: `python evaluation/benchmark.py`. The current public CI tests evaluation mechanics without the historical dataset.

R05 adds the evaluation machinery; R06 interprets the observed results. The folds are reused from the original project and therefore do not constitute a pristine independent external test. No causal or production-performance claim is warranted.
