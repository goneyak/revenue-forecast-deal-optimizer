# R09 — Code quality and regression coverage

Post-project correctness improvements; the original dataset, model hyperparameters, recommendation objective, team attribution and report are preserved.

- Centralized validated CSV ingestion for the five pipeline entry points and benchmark CLI. Reject empty datasets, missing required columns, malformed/missing dates, missing/duplicate transaction IDs and negative/nonfinite numeric inputs. Normalize timestamps to calendar dates, and reject missing days rather than silently treating them as zero revenue.
- Aggregate intraday transactions and recompute CTR/CPC from daily totals, without requiring the unused precomputed CTR/CPC columns.
- Reject invalid fold geometry before model fitting, validate supervised date alignment, and require consecutive forecast days. Preserve the existing partial-history lag fallback.
- Derive Black Friday and Cyber Monday from the fourth Thursday of November, correcting dates that fall outside the legacy hardcoded range. The other calendar features are intentionally unchanged.
- Reject negative or nonfinite recency half-lives; zero/None retain uniform weights.
- Increment the calibration contract version because calendar features change, requiring a new backtest before forecast/recommendation consumers can use the calibration.
- Add five regression tests for calendar boundaries, intraday aggregation, malformed data, fold geometry, recency and forecast-date validation.

R08 verified all 17 prior tests and the full pipeline (run 48207147138). Its observed forward coverage was 80% (72/90), with nominal empirical half-width 16950.43. The four model-eligible scenarios belonged to one date; at the original 0.1 cost weight no candidate was financially eligible. Full-cost hypothetical margins 10–100% produced no positive candidates. R09 calendar correction may alter these metrics, so all headline numbers must be regenerated and recorded from the final pipeline before publishing documentation.

Existing CI workflows exercise the complete regression suite and forecast, benchmark, recommendation and sensitivity entry points on the R09 branch. Status is determined by actual checks. This is not a general-purpose production data ingestion system; schema assumptions are scoped to the existing synthetic dataset.
