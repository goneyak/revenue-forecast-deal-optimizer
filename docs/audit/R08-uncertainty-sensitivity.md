# R08 — Uncertainty and sensitivity

Retrospective correction. Original team report, model family, dataset, scenario multipliers, scoring weights and historical financial objective remain unchanged.

## Empirical error bands

The legacy code used the 92.5th percentile of **absolute** errors for a band labeled 85%. Absolute errors already include both tails; use the empirical 85th-percentile order statistic instead. For 120 rolling-origin errors the half-width is the 102nd sorted absolute error. The pooled retrospective coverage is descriptive, not independent validation. Additionally, estimate forward coverage by calibrating on earlier folds only and measuring the next fold (folds 2–4).

Forecast and both recommendation CLIs now require matching out-of-fold calibration rather than using optimistic training residuals or zero uncertainty. Data SHA-256, target, recency parameter, calibration method version and supported horizon (1–30 days) are checked. Regenerate metrics after changing model code; the method version is not a full model fingerprint. The interval is marginal and pooled across horizons, not simultaneous 30-day coverage, causal uplift uncertainty, or a calibrated probability of campaign success. Future coverage is not guaranteed.

## Conditional sensitivity

The audit operates on the fixed model-eligible scenarios only. The primary financial objective remains uplift minus 0.1 times extra spend. Separately, evaluate illustrative cost weights 0–1 and hypothetical margin assumptions 10–100% with full incremental ad cost. Break-even cost weight = uplift/extra cost; break-even margin under full cost = extra cost/uplift. A strictly positive proxy requires the weight below, or the margin above, the respective break-even threshold. These are hypothetical accounting calculations on conditional model forecasts, not inferred margins or actual profit. Do not adjust the default threshold based on these results.

## Verification

Four new regression tests cover absolute-error quantiles, forward-only coverage, stale calibration rejection and fixed-gate sensitivity. Historical integrated CI executed the tests and forecast/recommendation consumers and reconciled the default sensitivity row against final recommendation counts. The observed coverage and counts are recorded in [reproducibility](R10-reproducibility.md). Current public CI runs offline regression tests only.
