# R10 — Reproducibility and CI

## Reproduce the corrected pipeline

The reference environment is Linux x86_64, Python 3.11.18. Historical full reproduction requires a separately authorized local input. For current code-only checkout use the offline tests first:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-linux-py311.lock.txt
python -m pip check
python -m unittest discover -s tests -v
```

Full reproduction with authorized local inputs: `python scripts/reproduce.py`.

The pinned dependency snapshot records versions observed in successful Linux CI. It is not a hash-verified supply-chain lock or a cross-platform environment guarantee. The runner fixes thread counts and PYTHONHASHSEED, runs 22 regression tests, rebuilds features, performs backtesting, forecasting, both recommendation pipelines, aligned benchmarking, paired analysis, and sensitivity analysis. No original data, report, model parameters, or financial objective is changed. The historical CSV is no longer distributed. For non-Linux environments, the existing requirements.txt is retained, but equivalent results are not guaranteed.

## Verification and evidence

The earlier consolidated CI ran full reproduction. The current public workflow runs offline fixture tests only. Historical data-dependent workflows are excluded from the current checkout. Historical CI reconciled the benchmark and backtest metrics and the recommendation and sensitivity output counts.

The runner records the commit, initial working-tree status, platform, Python version, dependency freeze, input CSV and dependency snapshot hashes, commands, status, and SHA-256 hashes of key outputs in outputs/reproduction/. The CI artifact is retained for 30 days; download for durable archival. Git-tracked audit documents retain headline results and links without committing generated transaction-level outputs. The [integrated review](R12-final-review.md) preserves the verified historical summary.

## Verified evidence before consolidation

R09 head 281aba7e3931acbafe225ec9e07db79769ba635f:

- R08 workflow on R09 (run 48207797587): 22 tests passed; MAPE 6.60075178197715%, within 10% 80.0%, empirical half-width 16950.43332801439, forward coverage 0.8. Recommendation counts: 120 total, 4 model-eligible, 0 financially eligible.
- R05 workflow on R09 (run 48207797503): historical mean MAPE 6.395817%; 28-day mean 6.400931%; corrected XGBoost 6.600752%.
- R07 workflow on R09 (run 48207797559) and R04 workflow on R09 (run 48207797458): success.

These are verified pre-consolidation results. Subsequent integrated run 48209674701 passed 22 tests and all nine reproduction commands, with the same headline metrics. The [public offline CI run 48324571959](https://github.com/goneyak/revenue-forecast-deal-optimizer/actions/runs/48324571959) passed 22 fixture-based tests; it did not reproduce the historical dataset. The original historical project and corrected re-evaluation are separate; observed synthetic-data performance does not establish production performance or causal advertising impact.
