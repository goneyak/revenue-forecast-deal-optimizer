# Revenue Forecast + Deal Optimizer

**Industry-sponsored graduate analytics team project · Retrospective ML engineering reassessment**

A merchant decision-support pipeline for 30-day revenue forecasting and conditional promotion-spend scenario analysis. The original team delivery integrated forecasting with business-facing recommendations. The subsequent technical reassessment corrects temporal leakage, compares against simple baselines, and explicitly abstains from recommendations when financial-proxy criteria are not met.

## Key findings

| Metric | Original team report | Historical reproduction | Corrected pipeline |
|---|---:|---:|---:|
| 30-day XGBoost MAPE | 6.50% | 6.45% | 6.60% |
| Predictions within ±10% | 83.33% | 80.83% | 80.00% |
| Scenario rows evaluated | 120 | 120 | 120 |
| Rows passing model filter | 60 | 64 | 4 |
| Positive profit/ROI proxy candidates | 14* | 18 rows / 14 dates | 0 rows / 0 dates |

*The original report describes 14 executable dates but does not fully disambiguate scenario rows and unique dates. Historical reproduction retains the legacy code and its leakage; corrected results are from the post-project pipeline.*

**The corrected model does not outperform the historical mean at the original 30-day horizon (6.60% vs. 6.40% MAPE). No scenario satisfies the original financial-proxy assumptions after correction.** These are findings, not a claim of improved forecast accuracy or real-world campaign performance.

[Technical reassessment](docs/audit/R06-model-reassessment.md) · [Public code-only CI verification](https://github.com/goneyak/revenue-forecast-deal-optimizer/actions/runs/48319862121) · Historical integrated CI run (48209674701)

*Historical run and PR numbers refer to the private development archive. The linked public CI verifies the code-only edition using invented fixtures.*

## 1. Original industry project

**Business problem.** Merchants need demand-aware promotion planning rather than scheduling deals without a revenue forecast. The project was designed to forecast daily revenue, compare alternative spend intensities, and deliver structured recommendation outputs for downstream dashboard integration.

**Scope.** The final April 2026 team submission focused on revenue forecasting and day-level promotion scenarios. Orders and sessions forecasts were deferred. The team used a transaction dataset described as synthetic; its generator and redistribution permissions remain unverified. The original inputs and partner-facing report are not distributed in this checkout. No live-platform deployment or campaign outcome is established by the materials in this repository.

**Model decision.** The original report compares SARIMA, Prophet and XGBoost. Their reported errors came from different evaluation setups, so they are not a controlled ranking. XGBoost was selected for the integrated delivery because it supported feature-based scenario simulation and met the team's original within-10% threshold. Only the XGBoost implementation is included here.

## 2. Pipeline architecture

```mermaid
flowchart LR
    A[Transaction CSV] --> B[Validated daily aggregation]
    B --> C[Point-in-time features]
    C --> D[XGBoost]
    C --> E[Rolling-origin evaluation]
    B --> F[Simple baselines]
    F --> E
    D --> E
    E --> G[Empirical error calibration]
    D --> H[30-day forecast]
    G --> H
    D --> I[Planned spend scenarios]
    G --> I
    I --> J[Model eligibility]
    J --> K[Financial proxy eligibility]
    K --> L[Rank or abstain]
    K --> M[Sensitivity analysis]
```

- Daily target and ad metrics are aggregated from validated transaction records.
- Calendar, lag, rolling and observed advertising features respect feature dates and forecast origins.
- Four expanding origins each produce a fixed 30-day recursive forecast; no actual outcomes inside the forecast horizon are supplied.
- Future spend assumptions are explicit and separate from observed advertising history.
- Candidate-level audit tables retain rejection reasons, and only financially eligible candidates enter the final V3 ranking.

## 3. Post-project technical reassessment

The retrospective work is separate from the original team submission. The original team attribution, XGBoost hyperparameters, scenario multipliers and historical financial objective remain preserved. The original report and dataset are excluded from this independently initialized public repository and retained in the private development archive; retention and disclosure permissions remain subject to review.

| Engineering issue | Correction |
|---|---|
| Target and observed-ad leakage | Feature-date and forecast-origin cutoffs; future-perturbation regression tests |
| Uncontrolled model comparisons | Common-origin evaluation against five simple baselines |
| Historical spend changed by scenario | Explicit future spend plan, observed history preserved |
| Financial eligibility not enforced | Separate model and positive-proxy gates; audit and rejection records |
| Mislabelled uncertainty | Nominal 85% absolute-error band; forward-fold coverage; matching calibration required |
| Fragile execution | Validated input contracts, regression tests, pinned Linux environment, unified CI |

### Forecast evaluation

All models receive the same observed daily history and four non-overlapping 30-day evaluation windows (120 days total).

| Model | 1 day MAPE | 7 days | 14 days | 30 days |
|---|---:|---:|---:|---:|
| Historical mean | 8.75% | **6.83%** | **7.04%** | **6.40%** |
| Last-28-day mean | 8.57% | 6.94% | 7.22% | 6.40% |
| Same-weekday mean | 9.06% | 7.95% | 7.56% | 6.68% |
| Naive | 8.86% | 9.63% | 8.99% | 8.42% |
| Weekly seasonal naive | 12.74% | 10.74% | 9.52% | 8.47% |
| XGBoost | **7.69%** | 7.17% | 7.47% | 6.60% |

The historical mean has the lowest unrounded 30-day MAPE (6.395817% vs. 6.400931% for the 28-day mean). The 28-day mean also achieves 85% within-10% accuracy versus XGBoost's 80%. The one-day comparison has only four observations. The four reused origins do not establish statistical superiority or independent external validity. The XGBoost model is retained for the original conditional scenario use case, not presented as the best standalone forecast.

### Recommendation validation

The V3 engine evaluates four sustained daily spend paths (1.25x, 1.50x, 2.00x, 2.50x) for each of 30 dates. The historical financial proxy is retained:

- Incremental revenue proxy = scenario forecast − baseline forecast.
- Incremental profit proxy = incremental revenue proxy − 0.1 × incremental ad spend.
- ROI proxy = incremental profit proxy / positive incremental ad spend.

The cost coefficient is a historical assumption, not a validated cost or gross-margin estimate.

| Gate | Corrected result |
|---|---:|
| Scenarios evaluated | 120 |
| Model-eligible rows | 4 (one unique date) |
| Positive financial-proxy rows among model-eligible rows | 0 |
| Final recommended rows / dates | 0 / 0 |

All 120 rows are auditable. The recommendation pipeline correctly produces empty final candidate lists when no candidate meets the defined gates. Hypothetical full-cost margin sensitivity (10–100%) also yields zero positive candidates. These are conditional model calculations, not estimates of causal promotional uplift or actual profitability.

### Uncertainty

The final nominal 85% empirical baseline forecast band uses a half-width of approximately $16,950. Forward-only coverage across the three evaluable later folds is 80% (72/90). This is a pooled marginal error band, not a simultaneous 30-day interval, guaranteed future coverage, or an interval for uplift. Coverage limitations and financial assumptions are retained in the audit record.

## 4. Contributions and attribution

**Original team project — Goyeun Yun**

- Designed and implemented the XGBoost revenue forecasting pipeline.
- Developed calendar, lag, rolling and advertising feature engineering.
- Implemented expanding-window recursive backtesting.
- Built scenario-based recommendation logic with growth, efficiency and balanced scores.
- Packaged the integrated pipeline for reproducible delivery.

**Original team members:** Marcie (Kaixuan) Ma (SARIMA), Jisu Um (Prophet), Goyeun Yun (XGBoost). The original report is a team artifact; the other forecasting implementations are not included.

**Post-project work:** This repository includes a separately documented, AI-assisted retrospective review and corrective implementation. It is not represented as work performed for the original client or as a team-authored submission. The audit documents distinguish later changes from the original project; the development PR history is kept in a private archive.

## 5. Verify the software without project data

Reference environment: Linux x86_64, Python 3.11.18.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-linux-py311.lock.txt
python -m pip check
python -m unittest discover -s tests -v
```

The offline tests use invented fixtures. Full historical reproduction (`python scripts/reproduce.py`) additionally requires a separately obtained, authorized local dataset. It is not performed by the current public CI. The earlier integrated runs are historical evidence, not a new result.

For other operating systems, `requirements.txt` is available; numerical equivalence is not guaranteed. Generated outputs are ignored by Git. Historical CI artifacts may contain outputs requiring review; the current public CI does not upload data-derived artifacts.

| Output | Location under `outputs/` |
|---|---|
| Backtest and calibration | `backtests/revenue/metrics.json` |
| 30-day forecast | `forecasts/revenue/forecast_30d.csv` |
| Model comparison | `evaluation/summary.csv` |
| Fold predictions and diagnostics | `evaluation/` |
| All scenario decisions | `recommendations/revenue/deal_candidates_v3_audit.csv` |
| Eligible candidates | `recommendations/revenue/deal_recommendations_v3_full.csv` |
| Sensitivity and break-even results | `recommendations/revenue/sensitivity_grid.csv`, `break_even_candidates.csv` |
| Reproduction evidence | `reproduction/manifest.json` |

## 6. Data and limitations

- Input: `data/raw/synthetic_ecommerce_data.csv`; 100,000 synthetic transactions over 366 consecutive days (2023-12-07 to 2024-12-06). The original generator and independent dataset-license documentation are not supplied. This input is excluded from the checkout; do not commit or upload a local copy.
- Weak lagged signals and the single large Black Friday observation limit conclusions from the proxy data.
- Model scores are retrospective, based on reused folds; no independent production evaluation has been performed.
- Spend-path simulations are associational and are not a causal model, budget allocation optimizer, or proof of actual ROI.
- Original sponsor disclosure permissions and dataset redistribution rights have not been independently established. The original report is excluded from this checkout; the code license does not establish sponsor or dataset rights. Historical Git objects, refs and artifacts in the private archive, and any previously distributed copies, remain subject to review.

See the [audit index](docs/audit/README.md), [reproducibility protocol](docs/audit/R10-reproducibility.md).
