# R07 — Deal recommendation validation

This retrospective correction preserves the original model, scenario multipliers, cost weight, scoring weights and original team report. The recommendation pipeline is conditional decision support, not a causal optimizer or a validated profit estimator.

## Original objective preserved

- Uplift = scenario forecast minus baseline forecast.
- Extra ad cost = scenario planned spend minus baseline planned spend.
- Incremental profit proxy = uplift minus ad_cost_weight times extra ad cost (historical default 0.1).
- ROI proxy = incremental profit proxy divided by positive extra ad cost; undefined otherwise.

This is not accounting profit: margins, other variable costs, and causal advertising effects are unverified. Do not interpret it as realized ROI. Changing the objective, including replacing the historical cost coefficient with actual margins/costs, requires separate approval.

## Eligibility and traceability

V3 preserves the original model filter and score weights. A separate positive-proxy gate requires positive incremental cost, profit proxy and ROI proxy with finite values. Only candidates passing both gates appear in final recommendation lists. The audit table includes every candidate and its eligibility reason; the intermediate table preserves the original model-filter cohort. The score normalization cohort remains the model-filtered, finite-score subset. Candidate rows and distinct dates are separately counted.

The scenario changes only the future planned daily spend path. The model has lagged spend features, so the first forecast day cannot respond to same-day planned spend. Each date's forecast is conditional on the sustained spend path, not an isolated promotion on that day. CTR/CPC are held at origin-available values. Baseline revenue interval widths do not measure uncertainty in the uplift difference.

The older day-ranking script remains a legacy, non-financially-screened diagnostic; invalid multipliers are rejected and absent calibration no longer creates infinite confidence. The subsequent [R08 calibration stage](R08-uncertainty-sensitivity.md) removed the in-sample fallback and added sensitivity analysis.

## Evidence

R04 run 48205082532 reduced initial-filter rows from 64 (historical reproduction) to 4 after point-in-time corrections. R07 adds auditable gate counts; CI reconciles each output and checks four new regression tests. The [integrated review](R12-final-review.md) records the verified final counts: 120 scenario rows, four model-eligible rows and zero financially eligible rows.

R06 paired diagnostics (run 48206082312) found XGBoost wins 2 of 4 folds versus each mean baseline; its mean MAPE disadvantage is 0.204934 pp versus historical mean and 0.199821 pp versus last-28-day mean. Excluding the peak date from pooled paired errors does not reverse either disadvantage. This supports retaining the model for original scenario exploration only, not superiority claims.
