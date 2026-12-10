# R12 — Integrated final review

This is a historical record of the integrated private development candidate, not the current public repository's PR state. The integration combined the R04–R11 stacked history with R01–R03 audit and diagnostic files. Its independent stage PRs and manual diagnostics belong to the historical development record.

## Verified evidence

The R11 integrated CI run 48304236136 passed 22 tests, all nine reproduction commands, dependency validation and cross-output consistency assertions. The README values agree with the historical R02, R03 and corrected R10/R11 runs. The subsequent independently initialized public edition uses offline fixture-based CI; the [public verification record](R10-reproducibility.md) distinguishes that check from the data-dependent historical results.

| Metric | Historical report | Legacy reproduction | Corrected |
|---|---:|---:|---:|
| XGBoost MAPE | 6.50% | 6.4530768334% | 6.6007517820% |
| Within ±10% | 83.33% | 80.8333333333% | 80.00% |
| Scenario rows | 120 | 120 | 120 |
| Model-filter rows | 60 | 64 | 4 |
| Positive proxy rows / distinct dates | 14 (ambiguous) | 18 / 14 | 0 / 0 |

The historical mean achieved 6.395817% MAPE and last-28-day mean 6.400931%. Corrected forward-only empirical coverage is 80% with a nominal 85% band. The corrected results do not demonstrate superior forecasting accuracy or causal advertising effect. An empty final recommendation is a valid outcome.

## Historical preservation (before code-only checkout)

Original source: commit `c5da468209f864d758877cee9e116f93fb1033d0`. Git blob comparisons and the integrated CI preservation checks protect:

| Artifact | Original and integrated blob SHA |
|---|---|
| data/raw/synthetic_ecommerce_data.csv | bc83c829c30173ef385793e54a278de8674e7bb9 |
| report/executive-summary.html | 1c574001506b1cf70ab2ceea17dca7bcf973e65e |
| LICENSE | 579cb21e5f4a240f24193a1281889d03f446a8ad |

All original TARGET_CONFIGS, including XGBoost model hyperparameters, match the original source text. Original scenario multipliers, score weights and default financial proxy objective are preserved; eligibility, calibration and information-availability handling are corrected. The README distinguishes the original team contribution and the AI-assisted retrospective work.

## Release limitations and decisions

The source is a synthetic proxy, not a validated production dataset. The original dataset generator, independent redistribution-license documentation and sponsor disclosure permissions have not been independently established. The original partner-facing report and input CSV are excluded from the current checkout. The original files and historical Git objects and CI artifacts remain in the private development archive; retention and disclosure permissions remain subject to review. Preserving an existing artifact does not establish authorization to make it public. Review these permissions before further public distribution or external portfolio promotion. Do not infer a legal clearance from this technical review.

The fixed Linux environment is a version snapshot, not a hash-verified or cross-platform lock. The calibration band is marginal, not a causal uplift interval. Reused evaluation folds and weak temporal signals limit generalization. No model was replaced and no threshold was tuned to force a recommendation.

This page preserves the historical integrated results and does not describe an active release candidate. The current public repository has separate Git history and excludes the historical input and report.
