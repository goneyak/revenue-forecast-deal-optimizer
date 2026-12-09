#!/usr/bin/env python3
from __future__ import annotations

"""Deal Recommendations V3: day-level multi-scenario Revenue recommender.

This script ranks recommendation candidates under multiple Ad_Spend scenarios
using separate growth, efficiency, and balanced scoring modes.

Important constraints:
- Recommendations are conditional on Ad_Spend scenarios.
- This is still a day-level scenario recommender.
- This does not optimize promo type or hour-level timing.
- Uplift and profit/ROI are conditional model proxies, not causal estimates.
- Each scenario is a sustained spend path, not an isolated daily intervention.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from uncertainty import load_half_width

from utils import (
    TARGET_CONFIGS,
    aggregate_ad_metrics,
    build_feature_matrix,
    aggregate_daily,
    backtest_output_dir,
    build_xgb_model,
    compute_recency_weights,
    ensure_dir,
    inverse_transform,
    raw_data_path,
    load_raw_data,
    recommendation_output_dir,
    recursive_forecast,
)


SCENARIO_LIBRARY: dict[str, float] = {
    "light_push": 1.25,
    "standard_push": 1.50,
    "aggressive_push": 2.00,
    "heavy_push": 2.50,
}


def minmax_norm(values: pd.Series) -> pd.Series:
    """Normalize a numeric series to [0, 1]; return 0.5 when all values are identical."""
    if values.empty:
        return pd.Series(dtype=float)

    min_value = float(values.min())
    max_value = float(values.max())
    if np.isclose(min_value, max_value):
        return pd.Series(0.5, index=values.index, dtype=float)

    return ((values - min_value) / (max_value - min_value)).astype(float)


def effective_max_interval_width_pct(
    dates: pd.Series,
    max_interval_width_pct: float,
    year_end_relaxation: float,
) -> pd.Series:
    """Return date-specific uncertainty thresholds with Nov/Dec relaxation."""
    dt = pd.to_datetime(dates)
    is_year_end = dt.dt.month.isin([11, 12])
    return pd.Series(
        np.where(
            is_year_end,
            max_interval_width_pct + year_end_relaxation,
            max_interval_width_pct,
        ),
        index=dates.index,
        dtype=float,
    )


def extend_ad_metrics_for_future(
    ad_metrics: dict[str, pd.Series],
    future_dates: pd.DatetimeIndex,
    ad_spend_multiplier: float,
) -> dict[str, pd.Series]:
    """Extend daily ad metrics into the forecast horizon.

    Future Ad_Spend is multiplied by the provided scenario multiplier.
    Ad_CTR and Ad_CPC remain unchanged unless future logic changes later.
    """
    extended: dict[str, pd.Series] = {}
    if not np.isfinite(ad_spend_multiplier) or ad_spend_multiplier <= 0:
        raise ValueError("Spend multiplier must be finite and positive")
    if future_dates.empty or not future_dates.is_unique or not future_dates.is_monotonic_increasing:
        raise ValueError("Scenario dates must be nonempty, unique and increasing")
    for metric_name, series in ad_metrics.items():
        base_series = series.astype(float).sort_index()
        if base_series.empty:
            raise ValueError(f"Ad metric series is empty: {metric_name}")
        if not base_series.index.is_unique or future_dates.min() <= base_series.index.max():
            raise ValueError("Scenario dates must follow all observed dates")
        if not np.isfinite(base_series.to_numpy()).all():
            raise ValueError(f"Non-finite observed metric: {metric_name}")
        if metric_name == "Ad_Spend" and (base_series < 0).any():
            raise ValueError("Observed spend cannot be negative")

        last_value = float(base_series.iloc[-1])
        future_values = pd.Series(last_value, index=future_dates, dtype=float)
        if metric_name == "Ad_Spend":
            future_values = future_values * float(ad_spend_multiplier)

        extended_series = pd.concat([base_series, future_values]).sort_index()
        extended[metric_name] = extended_series.astype(float)

    return extended


def build_baseline_and_scenario_forecasts(
    model,
    history_raw: pd.Series,
    future_dates: pd.DatetimeIndex,
    config,
    baseline_ad_metrics: dict[str, pd.Series],
    scenario_ad_metrics: dict[str, pd.Series],
    interval_half_width: float,
) -> pd.DataFrame:
    """Create baseline/scenario forecasts and baseline empirical error bands."""
    baseline_pred_t = recursive_forecast(
        model, history_raw, future_dates, config, baseline_ad_metrics,
        planned_spend=baseline_ad_metrics["Ad_Spend"].reindex(future_dates),
    )
    scenario_pred_t = recursive_forecast(
        model, history_raw, future_dates, config, scenario_ad_metrics,
        planned_spend=scenario_ad_metrics["Ad_Spend"].reindex(future_dates),
    )

    baseline_revenue = inverse_transform(baseline_pred_t, config.transform)
    scenario_revenue = inverse_transform(scenario_pred_t, config.transform)

    lower_85 = np.maximum(baseline_revenue - interval_half_width, 0)
    upper_85 = baseline_revenue + interval_half_width
    interval_width = upper_85 - lower_85
    interval_width_pct = interval_width / np.maximum(np.abs(baseline_revenue), 1e-6)

    return pd.DataFrame(
        {
            "date": future_dates.date.astype(str),
            "weekday": future_dates.day_name(),
            "baseline_revenue": baseline_revenue.astype(float),
            "scenario_revenue": scenario_revenue.astype(float),
            "uplift": (scenario_revenue - baseline_revenue).astype(float),
            "uplift_pct": ((scenario_revenue - baseline_revenue) / np.maximum(np.abs(baseline_revenue), 1e-6) * 100.0).astype(float),
            "lower_85": lower_85.astype(float),
            "upper_85": upper_85.astype(float),
            "interval_width": interval_width.astype(float),
            "interval_width_pct": interval_width_pct.astype(float),
        }
    )


def add_v3_scores(df: pd.DataFrame) -> pd.DataFrame:
    """Add growth, efficiency, and balanced scores to a filtered candidate frame."""
    if df.empty:
        out = df.copy()
        out["growth_score"] = pd.Series(dtype=float)
        out["efficiency_score"] = pd.Series(dtype=float)
        out["balanced_score"] = pd.Series(dtype=float)
        return out

    out = df.copy()
    uplift_norm = minmax_norm(out["uplift"])
    uplift_pct_norm = minmax_norm(out["uplift_pct"])
    width_norm = minmax_norm(out["interval_width_pct"])
    profit_norm = minmax_norm(out["incremental_profit_proxy"])
    roi_norm = minmax_norm(out["roi_proxy"])

    out["growth_score"] = (0.60 * uplift_norm + 0.20 * uplift_pct_norm - 0.20 * width_norm).astype(float)
    out["efficiency_score"] = (0.45 * profit_norm + 0.35 * roi_norm - 0.20 * width_norm).astype(float)
    out["balanced_score"] = (
        0.35 * uplift_norm
        + 0.25 * profit_norm
        + 0.20 * roi_norm
        + 0.10 * uplift_pct_norm
        - 0.10 * width_norm
    ).astype(float)
    return out


def add_reason_tags(df: pd.DataFrame) -> pd.DataFrame:
    """Attach transparent primary/secondary reason tags for recommendation rows."""
    out = df.copy()
    if out.empty:
        out["primary_reason"] = pd.Series(dtype=str)
        out["secondary_reason"] = pd.Series(dtype=str)
        return out

    low_uncertainty_cut = float(out["interval_width_pct"].quantile(0.25))
    weekday_profit = out.groupby("weekday", as_index=False)["incremental_profit_proxy"].mean()
    best_weekday = str(weekday_profit.sort_values("incremental_profit_proxy", ascending=False).iloc[0]["weekday"])
    eff_strong_cut = float(out["efficiency_score"].quantile(0.70))

    primary: list[str] = []
    secondary: list[str] = []

    for _, row in out.iterrows():
        growth = float(row["growth_score"])
        eff = float(row["efficiency_score"])
        bal = float(row["balanced_score"])
        month = int(pd.to_datetime(row["date"]).month)
        weekday = str(row["weekday"])
        scenario = str(row["scenario_name"])
        interval_pct = float(row["interval_width_pct"])

        if growth >= eff and growth >= bal:
            pri = "High growth candidate"
        elif eff >= growth and eff >= bal:
            pri = "High efficiency candidate"
        else:
            pri = "Balanced candidate"

        sec = ""
        if interval_pct <= low_uncertainty_cut:
            sec = "Stable low-uncertainty opportunity"
        if month in (11, 12):
            sec = "Year-end seasonal opportunity"
        if weekday == "Saturday" and best_weekday == "Saturday":
            sec = "Strong Saturday pattern"
        if scenario == "light_push" and eff >= eff_strong_cut:
            sec = "Moderate spend efficiency"

        primary.append(pri)
        secondary.append(sec)

    out["primary_reason"] = primary
    out["secondary_reason"] = secondary
    return out


def build_weekday_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate weekday decomposition metrics for retained candidates."""
    if df.empty:
        return pd.DataFrame(
            columns=[
                "weekday",
                "avg_uplift",
                "avg_incremental_profit_proxy",
                "avg_roi_proxy",
                "recommended_days_count",
            ]
        )
    return (
        df.groupby("weekday", as_index=False)
        .agg(
            avg_uplift=("uplift", "mean"),
            avg_incremental_profit_proxy=("incremental_profit_proxy", "mean"),
            avg_roi_proxy=("roi_proxy", "mean"),
            recommended_days_count=("date", "count"),
        )
        .sort_values("avg_incremental_profit_proxy", ascending=False)
        .reset_index(drop=True)
    )


def build_scenario_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate scenario decomposition metrics for retained candidates."""
    if df.empty:
        return pd.DataFrame(
            columns=[
                "scenario_name",
                "avg_uplift",
                "avg_incremental_profit_proxy",
                "avg_roi_proxy",
                "recommended_days_count",
            ]
        )
    return (
        df.groupby("scenario_name", as_index=False)
        .agg(
            avg_uplift=("uplift", "mean"),
            avg_incremental_profit_proxy=("incremental_profit_proxy", "mean"),
            avg_roi_proxy=("roi_proxy", "mean"),
            recommended_days_count=("date", "count"),
        )
        .sort_values("avg_incremental_profit_proxy", ascending=False)
        .reset_index(drop=True)
    )


def filter_candidates(
    df: pd.DataFrame,
    min_uplift_pct: float,
    max_interval_width_pct: float,
    year_end_relaxation: float,
) -> pd.DataFrame:
    """Apply V3 candidate filters before scoring."""
    out = df.copy()
    out["effective_max_interval_width_pct"] = effective_max_interval_width_pct(
        out["date"],
        max_interval_width_pct=max_interval_width_pct,
        year_end_relaxation=year_end_relaxation,
    )
    return out.loc[
        (out["uplift"] > 0)
        & (out["uplift_pct"] >= min_uplift_pct * 100.0)
        & (out["interval_width_pct"] <= out["effective_max_interval_width_pct"])
    ].copy()


def add_financial_proxies(df: pd.DataFrame, ad_cost_weight: float) -> pd.DataFrame:
    """Preserve the historical proxy objective; do not imply accounting profit."""
    if not np.isfinite(ad_cost_weight) or ad_cost_weight < 0:
        raise ValueError("Ad cost weight must be finite and nonnegative")
    out = df.copy()
    out["extra_ad_cost"] = out["future_scenario_ad_spend"] - out["future_baseline_ad_spend"]
    out["incremental_profit_proxy"] = out["uplift"] - ad_cost_weight * out["extra_ad_cost"]
    # ROI is undefined for a zero or negative incremental spend denominator.
    out["roi_proxy"] = out["incremental_profit_proxy"].div(out["extra_ad_cost"].where(out["extra_ad_cost"] > 0))
    return out


def classify_candidates(df: pd.DataFrame, min_uplift_pct: float,
                        max_interval_width_pct: float, year_end_relaxation: float) -> pd.DataFrame:
    """Keep audit evidence for every scenario, with separate model and financial gates."""
    out = df.copy()
    out["effective_max_interval_width_pct"] = effective_max_interval_width_pct(
        out["date"], max_interval_width_pct, year_end_relaxation
    )
    required = ["baseline_revenue", "scenario_revenue", "uplift", "uplift_pct",
                "interval_width_pct", "extra_ad_cost", "incremental_profit_proxy", "roi_proxy"]
    finite = pd.Series(np.isfinite(out[required].to_numpy(dtype=float)).all(axis=1), index=out.index)
    # Keep the historical initial filter separate from the financial gate.
    out["model_filter_pass"] = (
        (out["uplift"] > 0) & (out["uplift_pct"] >= min_uplift_pct * 100.0)
        & (out["interval_width_pct"] <= out["effective_max_interval_width_pct"])
    )
    out["positive_proxy_pass"] = (
        finite & (out["extra_ad_cost"] > 0) & (out["incremental_profit_proxy"] > 0)
        & (out["roi_proxy"] > 0)
    )
    out["recommend_flag"] = out["model_filter_pass"] & out["positive_proxy_pass"]
    out["eligibility_reason"] = np.select(
        [~finite, out["uplift"] <= 0, out["uplift_pct"] < min_uplift_pct*100.0,
         out["interval_width_pct"] > out["effective_max_interval_width_pct"],
         out["extra_ad_cost"] <= 0, ~out["positive_proxy_pass"]],
        ["undefined_or_nonfinite_proxy", "nonpositive_uplift", "below_uplift_threshold",
         "baseline_interval_too_wide", "nonpositive_extra_cost", "nonpositive_financial_proxy"],
        default="eligible_conditional_proxy"
    )
    return out


def run_recommendations(
    target: str,
    horizon: int,
    top_n: int,
    min_uplift_pct: float,
    max_interval_width_pct: float,
    year_end_relaxation: float,
    ad_cost_weight: float,
    recency_half_life_days: float | None = None,
) -> None:
    """Run the full recommendation pipeline and save outputs."""
    if target != "Revenue":
        raise ValueError("This recommender is designed for Revenue only.")

    if horizon <= 0 or top_n <= 0:
        raise ValueError("Horizon and top_n must be positive")
    if any(not np.isfinite(v) or v < 0 for v in
           (min_uplift_pct, max_interval_width_pct, year_end_relaxation, ad_cost_weight)):
        raise ValueError("Thresholds and cost weight must be finite and nonnegative")

    config = TARGET_CONFIGS[target]

    raw = load_raw_data()

    daily_target = aggregate_daily(raw, "Transaction_Date", target)
    ad_metrics = aggregate_ad_metrics(raw, "Transaction_Date")

    df = build_feature_matrix(daily_target.index[1:], daily_target, config, ad_metrics).dropna().sort_index()

    X_train = df.drop(columns=["target"])
    y_train = df["target"].values
    sample_weight = compute_recency_weights(df.index, recency_half_life_days)

    model = build_xgb_model(config)
    model.fit(X_train, y_train, sample_weight=sample_weight)

    last_date = daily_target.index.max()
    future_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=horizon, freq="D")

    history_raw = daily_target.astype(float).copy()

    baseline_ad_metrics = extend_ad_metrics_for_future(ad_metrics, future_dates, ad_spend_multiplier=1.0)
    baseline_spend_future = baseline_ad_metrics["Ad_Spend"].reindex(future_dates).astype(float)

    backtest_metrics_path = backtest_output_dir(target) / "metrics.json"
    interval_half_width = load_half_width(
        backtest_metrics_path, target, recency_half_life_days, raw_data_path(), horizon
    )

    all_scenarios: list[pd.DataFrame] = []
    for scenario_name, mult in SCENARIO_LIBRARY.items():
        scenario_ad_metrics = extend_ad_metrics_for_future(ad_metrics, future_dates, ad_spend_multiplier=mult)
        scenario_spend_future = scenario_ad_metrics["Ad_Spend"].reindex(future_dates).astype(float)

        scenario_df = build_baseline_and_scenario_forecasts(
            model=model,
            history_raw=history_raw,
            future_dates=future_dates,
            config=config,
            baseline_ad_metrics=baseline_ad_metrics,
            scenario_ad_metrics=scenario_ad_metrics,
            interval_half_width=interval_half_width,
        )

        scenario_df["scenario_name"] = scenario_name
        scenario_df["ad_spend_multiplier"] = float(mult)
        scenario_df["future_baseline_ad_spend"] = baseline_spend_future.values
        scenario_df["future_scenario_ad_spend"] = scenario_spend_future.values
        scenario_df = add_financial_proxies(scenario_df, ad_cost_weight)

        all_scenarios.append(scenario_df)

    all_candidates = classify_candidates(
        pd.concat(all_scenarios, ignore_index=True),
        min_uplift_pct, max_interval_width_pct, year_end_relaxation,
    )
    filtered = all_candidates.loc[all_candidates["model_filter_pass"]].copy()
    # Preserve historical scoring weights and normalisation cohort where proxies are defined.
    scoreable = filtered.loc[np.isfinite(filtered[["uplift", "uplift_pct", "interval_width_pct",
                                                     "incremental_profit_proxy", "roi_proxy"]]).all(axis=1)]
    scored = add_reason_tags(add_v3_scores(scoreable))
    recommend_df = scored.loc[scored["recommend_flag"]].copy()

    top_growth = recommend_df.sort_values(["growth_score", "uplift"], ascending=[False, False]).head(top_n).reset_index(drop=True)
    top_efficiency = recommend_df.sort_values(
        ["efficiency_score", "incremental_profit_proxy"], ascending=[False, False]
    ).head(top_n).reset_index(drop=True)
    top_balanced = recommend_df.sort_values(["balanced_score", "uplift"], ascending=[False, False]).head(top_n).reset_index(drop=True)

    weekday_summary = build_weekday_summary(recommend_df)
    scenario_summary = build_scenario_summary(recommend_df)

    out_dir = recommendation_output_dir(target)
    ensure_dir(out_dir)

    full_columns = [
        "date",
        "weekday",
        "scenario_name",
        "ad_spend_multiplier",
        "baseline_revenue",
        "scenario_revenue",
        "uplift",
        "uplift_pct",
        "future_baseline_ad_spend",
        "future_scenario_ad_spend",
        "extra_ad_cost",
        "incremental_profit_proxy",
        "roi_proxy",
        "lower_85",
        "upper_85",
        "interval_width",
        "interval_width_pct",
        "effective_max_interval_width_pct",
        "growth_score",
        "efficiency_score",
        "balanced_score",
        "primary_reason",
        "secondary_reason",
        "recommend_flag",
        "model_filter_pass",
        "positive_proxy_pass",
        "eligibility_reason",
    ]

    recommend_df = recommend_df.reindex(columns=full_columns)
    top_growth = top_growth.reindex(columns=full_columns)
    top_efficiency = top_efficiency.reindex(columns=full_columns)
    top_balanced = top_balanced.reindex(columns=full_columns)

    all_candidates.to_csv(out_dir / "deal_candidates_v3_audit.csv", index=False)
    filtered.to_csv(out_dir / "deal_candidates_v3_model_filtered.csv", index=False)
    recommend_df.to_csv(out_dir / "deal_recommendations_v3_full.csv", index=False)
    top_growth.to_csv(out_dir / "deal_recommendations_v3_top_growth.csv", index=False)
    top_efficiency.to_csv(out_dir / "deal_recommendations_v3_top_efficiency.csv", index=False)
    top_balanced.to_csv(out_dir / "deal_recommendations_v3_top_balanced.csv", index=False)
    weekday_summary.to_csv(out_dir / "deal_weekday_decomposition_v3.csv", index=False)
    scenario_summary.to_csv(out_dir / "deal_scenario_decomposition_v3.csv", index=False)

    metadata = {
        "target": target,
        "horizon_days": horizon,
        "scenario_names": list(SCENARIO_LIBRARY.keys()),
        "min_uplift_pct": min_uplift_pct,
        "max_interval_width_pct": max_interval_width_pct,
        "year_end_relaxation": year_end_relaxation,
        "ad_cost_weight": ad_cost_weight,
        "top_n": top_n,
        "recency_half_life_days": recency_half_life_days,
        "rows_considered": int(len(all_candidates)),
        "rows_model_filtered": int(len(filtered)),
        "rows_recommended": int(len(recommend_df)),
        "unique_recommended_dates": int(recommend_df["date"].nunique()),
        "eligibility_reason_counts": {str(k): int(v) for k, v in all_candidates["eligibility_reason"].value_counts().items()},
        "objective": "historical proxy: uplift minus weighted extra ad cost; not accounting profit",
        "scenario_semantics": "sustained future daily spend; lagged model response; not causal",
        "uncertainty_note": "nominal 85% empirical baseline error band only; not an uplift interval",
    }
    (out_dir / "metadata_v3.json").write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")

    print("Deal recommendations V3 run complete")
    print(json.dumps(metadata, indent=2, ensure_ascii=False))
    print(f"Saved: {out_dir / 'deal_recommendations_v3_full.csv'}")
    print(f"Saved: {out_dir / 'deal_recommendations_v3_top_growth.csv'}")
    print(f"Saved: {out_dir / 'deal_recommendations_v3_top_efficiency.csv'}")
    print(f"Saved: {out_dir / 'deal_recommendations_v3_top_balanced.csv'}")
    print(f"Saved: {out_dir / 'deal_weekday_decomposition_v3.csv'}")
    print(f"Saved: {out_dir / 'deal_scenario_decomposition_v3.csv'}")
    print(f"Saved: {out_dir / 'metadata_v3.json'}")


def main() -> None:
    """Parse CLI arguments and execute the recommender."""
    parser = argparse.ArgumentParser(description="Deal Recommendations V3 for Revenue (day-level multi-scenario).")
    parser.add_argument("--target", type=str, default="Revenue")
    parser.add_argument("--horizon", type=int, default=30)
    parser.add_argument("--top-n", type=int, default=5)
    parser.add_argument("--min-uplift-pct", type=float, default=0.003)
    parser.add_argument("--max-interval-width-pct", type=float, default=0.27)
    parser.add_argument("--year-end-relaxation", type=float, default=0.15)
    parser.add_argument("--ad-cost-weight", type=float, default=0.1)
    parser.add_argument("--recency-half-life", type=float, default=None)
    args = parser.parse_args()

    run_recommendations(
        target=args.target,
        horizon=args.horizon,
        top_n=args.top_n,
        min_uplift_pct=args.min_uplift_pct,
        max_interval_width_pct=args.max_interval_width_pct,
        year_end_relaxation=args.year_end_relaxation,
        ad_cost_weight=args.ad_cost_weight,
        recency_half_life_days=args.recency_half_life,
    )


if __name__ == "__main__":
    main()
