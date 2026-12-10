# R01 — Post-project technical audit (2026-12-09)

This is a retrospective static audit of the packaged graduate industry-sponsored team project, not an amendment to the original submission. The original report, dataset, model family, team attribution and license are unchanged. No new sponsor-specific information is disclosed here.

## Scope and evidence

Reviewed the README, original executive summary, raw-data README, license, dependency list and all six Python pipeline modules on main (commit c5da468209f864d758877cee9e116f93fb1033d0). This pass did not execute the pipeline or inspect the full CSV. Historical report metrics are not independently reproduced. The current repository is public; the MIT file alone does not establish sponsor permission or dataset provenance.

## Findings

| ID | Severity | Evidence and impact | Planned resolution |
|---|---|---|---|
| F01 | Critical | `utils.py:build_feature_matrix` passes the full target series to `build_feature_row`; `weekday_history_mean` selects the last eight same-weekday observations without a date cutoff. Training rows can include their own target and later targets, including holdout observations. | R04: strictly truncate history before each training date; add future-perturbation invariance tests. |
| F02 | Critical | `build_feature_row` fills unavailable target lags with `history.iloc[-1]` and missing ad lags with `series.iloc[-1]`. In historical feature construction those can be end-of-dataset observations. | R04: use only eligible historical values or explicit warm-up/missing policies. |
| F03 | Critical | `backtest.py:run_backtest/sliding_backtest` passes full-period ad metrics into recursive rollout. After the first horizon step, lagged actual spend and click/impression-derived CTR/CPC can come from inside the holdout horizon. Previous-day relative to a prediction date is not equivalent to known at forecast origin. | R04–R06: freeze observed inputs at each origin; separate explicit planned spend scenarios from observed metrics; test holdout perturbation. |
| F04 | High | `sliding_backtest` loads a precomputed feature table and constructs rollout history from only the retained training rows. Historical feature generation sees a longer history; feature availability, trend origin and initial lag values can differ between training and rollout. | R04–R05: share origin-safe construction and full eligible raw history; make warm-up and calendar alignment explicit. |
| F05 | High | README reports 6.50% MAPE without simple baselines. The historical report compares models under different evaluation protocols; those figures do not establish a common ranking. | R02/R05–R06: preserve reported results, attempt reproduction, evaluate all implemented baselines on identical folds; do not claim improvement until measured. |
| F06 | High | `deal_scheduling_recommender.py:make_scenario_ad_metrics` multiplies historical spend, including already observed dates, rather than only future planned spend. | R07: preserve observed history; label the older script and align scenario semantics. |
| F07 | High | `deal_recommendations.py:run_recommendations` computes a profit proxy as uplift minus 0.1 times extra spend by default. It has no gross-margin term and does not enforce positive profit/ROI in `recommend_flag` or top lists. Reported execution-ready count is not directly emitted by current metadata. | R07–R08: document assumptions, separate eligible from profitable candidates, verify counts and sensitivity; seek approval before changing the original objective. |
| F08 | High | Scenario forecasts change spend while CTR/CPC are carried forward. Resulting uplift is a conditional model response, not an identified causal advertising effect. A sustained spend path also differs from a one-day intervention. | R07–R08: describe scenario semantics and limits; preserve objective and model family. |
| F09 | High | `backtest.py` uses the 0.925 quantile of absolute residuals; `forecast_30d.py` and V3 label symmetric bounds as 85%. Absolute-error quantile 0.925 is not the 85th percentile. In-sample fallback is not calibrated; older recommender assigns infinite signal-to-noise if uncertainty is missing. | R07–R08: define empirical interval coverage, mark missing calibration explicitly, test coverage and avoid unwarranted confidence. |
| F10 | Medium | `sliding_backtest` accepts insufficient data for a positive training window (exactly 120 rows passes the outer check with default folds). Date aggregation groups timestamps as supplied, and row-count folds need not represent calendar days if dates are missing. | R03/R05: validate input, fold geometry and daily index. |
| F11 | Medium | Calendar shopping-event rules use fixed November ranges; Cyber Monday can occur in December, and Black Friday may occur on Nov 23. | R09: derive event dates from Thanksgiving and test boundaries. |
| F12 | Medium | No tracked tests or CI; dependency lower bounds without a lock, generated metrics excluded, and no checked-in run manifest. The data README does not specify origin or license of the synthetic input. The report discusses strategic anomaly filtering, which is not explicit in the packaged build/backtest CLI. | R02/R03/R10: record input hash, environment, run arguments, anomaly handling and provenance limitations; add automated tests and reproducible evidence. |

## Preservation and evaluation rules

- Treat the original report as a historical artifact; distinguish reported from reproduced and corrected metrics.
- Preserve XGBoost hyperparameters/model family, original data and business objective unless separately approved. Do not fabricate signal or tune against the final test folds.
- R02 must attempt reproduction on the unmodified original snapshot first. Record discrepancies rather than forcing historical numbers.
- R04 tests should demonstrate that changing future targets or actual ad metrics cannot alter origin-safe inputs or forecasts.
- R05–R06 must compare identical origins, target definitions, horizons and metrics, with no access to future observed values.
- R07–R08 must keep historical observations immutable, distinguish scenario rows from unique dates, and avoid causal or guaranteed-profit claims.
- R11 must disclose synthetic-data and deployment-validation limits; do not expand sponsor details without permission.

## Status

This document records the initial static audit before corrective work. Subsequent stages completed historical reproduction, implementation corrections, comparative evaluation and regression testing. See the [audit index](README.md) and [integrated review](R12-final-review.md) for later evidence. The findings above describe the original code snapshot, not unresolved defects in the current implementation.
