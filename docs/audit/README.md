# Retrospective technical audit

The original industry-sponsored team project and its April 2026 report are preserved. These documents track the later AI-assisted reassessment. The numerical history must not be mistaken for independent external validation or revised original team results.

| Stage | Evidence |
|---|---|
| R01 — Static audit | [findings](R01-technical-review.md), [PR #2](https://github.com/goneyak/revenue-forecast-deal-optimizer/pull/2) |
| R02 — Historical reproduction | [protocol and results](R02-original-reproduction.md), [PR #3](https://github.com/goneyak/revenue-forecast-deal-optimizer/pull/3), [run](https://github.com/goneyak/revenue-forecast-deal-optimizer/actions/runs/48204124007) |
| R03 — Data diagnostics | [diagnostics](R03-data-diagnostics.md), [PR #4](https://github.com/goneyak/revenue-forecast-deal-optimizer/pull/4), [run](https://github.com/goneyak/revenue-forecast-deal-optimizer/actions/runs/48204463747) |
| R04 — Point-in-time correctness | [protocol](R04-point-in-time.md), [run](https://github.com/goneyak/revenue-forecast-deal-optimizer/actions/runs/48205082532) |
| R05 — Common-origin evaluation | [protocol](R05-evaluation-protocol.md), [run](https://github.com/goneyak/revenue-forecast-deal-optimizer/actions/runs/48205677281) |
| R06 — Model reassessment | [findings](R06-model-reassessment.md), [run](https://github.com/goneyak/revenue-forecast-deal-optimizer/actions/runs/48206082312) |
| R07 — Deal validation | [protocol](R07-deal-validation.md), [run](https://github.com/goneyak/revenue-forecast-deal-optimizer/actions/runs/48206600510) |
| R08 — Uncertainty and sensitivity | [protocol](R08-uncertainty-sensitivity.md), [run](https://github.com/goneyak/revenue-forecast-deal-optimizer/actions/runs/48207147138) |
| R09 — Code quality | [protocol](R09-code-quality.md), [run](https://github.com/goneyak/revenue-forecast-deal-optimizer/actions/runs/48207797587) |
| R10 — Reproducibility | [protocol](R10-reproducibility.md), [integrated run](https://github.com/goneyak/revenue-forecast-deal-optimizer/actions/runs/48209674701) |
| R11 — Portfolio documentation | [README](../../README.md) |
| R12 — Integrated review | [review](R12-final-review.md) |

R01–R03 were developed in independent PRs and their files are incorporated in the R12 integration branch. R04–R11 were stacked changes. The original stage PRs retain their review histories. Original source snapshot: `c5da468209f864d758877cee9e116f93fb1033d0`.

## Verified integrated reference (R10)

- CI run 48209674701: success; 22 regression tests; all nine commands completed; clean checkout; dependency check passed.
- Synthetic CSV SHA-256: `ca35a9fc1f7b050b63fa502bc5666f0878b0e5b47dcf467a12f6d7e724b8b8a2`.
- Corrected XGBoost MAPE: 6.60075178197715%; within ±10%: 80%; forward empirical coverage: 80%.
- Recommendation counts: 120 total, 4 model-eligible, 0 financially eligible.
- Historical mean MAPE: 6.395817%; 28-day mean MAPE: 6.400931%.

CI artifacts expire according to repository retention settings; the tracked findings remain. Final integration and disclosure review are separate from these numerical results.
