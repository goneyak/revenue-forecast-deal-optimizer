# R12 — Integrated final review

The integration branch incorporates the R04–R11 stacked history and copies the R01–R03 audit and diagnostic files into the same candidate release. The R02/R03 workflows are retained as manual diagnostics; the integrated CI is the automatic check. The independent stage PRs remain historical review records. PR #1 is a separate, overlapping leakage fix and is deliberately excluded from this release.

## Verified evidence

The R11 integrated CI run [48304236136](https://github.com/goneyak/revenue-forecast-deal-optimizer/actions/runs/48304236136) passed 22 tests, all nine reproduction commands, dependency validation and cross-output consistency assertions. The README values agree with the historical R02, R03 and corrected R10/R11 runs. Final R12 CI must independently pass before integration into main.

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

The source is a synthetic proxy, not a validated production dataset. The original dataset generator, independent redistribution-license documentation and sponsor disclosure permissions have not been independently established. The original partner-facing report and input CSV are excluded from the current checkout. Their earlier Git objects and historical CI artifacts are not purged by this change; private preservation and rights review remain required. Preserving an existing artifact does not establish authorization to make it public. Review these permissions before further public distribution or external portfolio promotion. Do not infer a legal clearance from this technical review.

The fixed Linux environment is a version snapshot, not a hash-verified or cross-platform lock. The calibration band is marginal, not a causal uplift interval. Reused evaluation folds and weak temporal signals limit generalization. No model was replaced and no threshold was tuned to force a recommendation.

The release candidate is submitted for review as a single main-targeted PR. Main is unchanged until an authorized merge; earlier independent/stacked PRs should not be merged on top of this integration candidate.
