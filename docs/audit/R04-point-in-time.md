# R04 — Point-in-time correctness

Post-project correction of F01–F04 and the historical-spend mutation in F06. The original report, dataset, XGBoost hyperparameters, and scenario scoring objectives remain unchanged.

- Training features may use only target and observed ad values strictly before their feature date.
- Recursive forecasting freezes observed ad metrics at the last observed target date. Missing future observed values use the most recent eligible value. Future advertising spend is available only through an explicitly supplied scenario plan, with dates strictly inside the forecast horizon.
- Future target lags use recursive predictions; the entire available raw target history is retained, including the initial observation.
- Forecast, backtest and both recommendation CLIs regenerate supervised features from raw data to avoid stale pre-fix Parquet features.
- Both recommendation implementations preserve observed historical spend. Spend retains its original lag semantics: a plan beginning on forecast day one cannot affect that day's prediction through lagged spend.
- The forecast-origin holdout perturbation tests cover both recorded feature rows and recursive predictions; tests also cover training-prefix invariance and rejection of historical plan dates.

The existing interval calibration and scoring formulas are not corrected here; regenerate backtest metrics before running forecasting or recommendations. Their interpretation, candidate eligibility, and sensitivity will be reviewed in R07–R08. R05–R06 will establish the final aligned baseline comparison and corrected evaluation. No causal claim is supported by scenario simulations.

CI executes the regression tests and all original pipeline entry points. Status is determined by the linked PR checks, not by this document.
