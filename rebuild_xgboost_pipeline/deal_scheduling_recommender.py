#!/usr/bin/env python3
from __future__ import annotations

"""Scenario-based deal day recommender for Revenue.

What this script does:
1) Train the existing Revenue XGBoost model on full history.
2) Forecast baseline 30-day Revenue recursively.
3) Forecast scenario Revenue under Ad_Spend multiplier assumptions.
4) Rank dates by incremental score = uplift - lambda * uncertainty.

This is intentionally day-level recommendation. It does not claim promo-type or hour-level optimization.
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


def parse_multipliers(raw: str) -> list[float]:
    vals = [float(v.strip()) for v in raw.split(",") if v.strip()]
    if not vals:
        raise ValueError("At least one multiplier is required.")
    for v in vals:
        if not np.isfinite(v) or v <= 0:
            raise ValueError("All multipliers must be > 0.")
    return vals


def make_spend_plan(ad_metrics: dict[str, pd.Series], future_dates: pd.DatetimeIndex, spend_multiplier: float) -> pd.Series:
    return pd.Series(float(ad_metrics["Ad_Spend"].sort_index().iloc[-1]) * spend_multiplier,
                     index=future_dates, dtype=float)


def run_recommender(
    target: str,
    horizon: int,
    multipliers: list[float],
    lambda_risk: float,
    top_n: int,
    recency_half_life_days: float | None = None,
) -> None:
    if target != "Revenue":
        raise ValueError("This recommender is currently designed for Revenue only.")

    if horizon <= 0 or top_n <= 0 or not np.isfinite(lambda_risk) or lambda_risk < 0:
        raise ValueError("Invalid horizon, top_n or risk penalty")
    if not multipliers or any(not np.isfinite(v) or v <= 0 for v in multipliers):
        raise ValueError("Multipliers must be finite and positive")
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

    baseline_pred_t = recursive_forecast(model, history_raw, future_dates, config, ad_metrics)
    baseline_pred = inverse_transform(baseline_pred_t, config.transform)

    metrics_path = backtest_output_dir(target) / "metrics.json"
    uncertainty_abs = load_half_width(metrics_path, target, recency_half_life_days, raw_data_path(), horizon)

    rows: list[dict] = []
    for mult in multipliers:
        plan = make_spend_plan(ad_metrics, future_dates, mult)
        scenario_pred_t = recursive_forecast(model, history_raw, future_dates, config, ad_metrics, planned_spend=plan)
        scenario_pred = inverse_transform(scenario_pred_t, config.transform)

        for i, dt in enumerate(future_dates):
            baseline = float(baseline_pred[i])
            scenario = float(scenario_pred[i])
            uplift = float(scenario - baseline)
            uplift_pct = float((uplift / max(abs(baseline), 1e-6)) * 100.0)
            uncertainty_pct = float((uncertainty_abs / max(abs(baseline), 1e-6)) * 100.0) if uncertainty_abs > 0 else 0.0
            score = float(uplift - lambda_risk * uncertainty_abs)
            signal_to_noise = float(uplift / uncertainty_abs) if uncertainty_abs > 0 else float("nan")

            if not np.isfinite(signal_to_noise):
                confidence = "Uncalibrated"
            elif signal_to_noise >= 1.0:
                confidence = "High"
            elif signal_to_noise >= 0.6:
                confidence = "Medium"
            else:
                confidence = "Low"

            rows.append(
                {
                    "date": dt.date().isoformat(),
                    "weekday": dt.day_name(),
                    "spend_multiplier": mult,
                    "baseline_revenue": baseline,
                    "scenario_revenue": scenario,
                    "uplift": uplift,
                    "uplift_pct": uplift_pct,
                    "uncertainty_abs": uncertainty_abs,
                    "uncertainty_pct": uncertainty_pct,
                    "score": score,
                    "signal_to_noise": signal_to_noise,
                    "confidence": confidence,
                }
            )

    scenario_df = pd.DataFrame(rows).sort_values(["date", "score"], ascending=[True, False])

    best_by_date = (
        scenario_df.sort_values("score", ascending=False)
        .drop_duplicates(subset=["date"], keep="first")
        .sort_values("score", ascending=False)
        .reset_index(drop=True)
    )

    best_by_date["rank"] = np.arange(1, len(best_by_date) + 1)
    best_by_date["recommendation"] = np.where(
        (best_by_date["rank"] <= top_n) & (best_by_date["score"] > 0) & (uncertainty_abs > 0),
        "Recommend",
        np.where(best_by_date["score"] > 0, "Secondary", "Avoid"),
    )

    top_recommendations = best_by_date.head(top_n).copy()

    weekday_summary = (
        best_by_date.groupby("weekday", as_index=False)
        .agg(
            avg_uplift=("uplift", "mean"),
            avg_score=("score", "mean"),
            avg_uplift_pct=("uplift_pct", "mean"),
        )
        .sort_values("avg_score", ascending=False)
    )

    out_dir = recommendation_output_dir(target)
    ensure_dir(out_dir)

    scenario_df.to_csv(out_dir / "deal_scenario_table.csv", index=False)
    best_by_date.to_csv(out_dir / "deal_day_recommendations.csv", index=False)
    top_recommendations.to_csv(out_dir / "deal_top_recommendations.csv", index=False)
    weekday_summary.to_csv(out_dir / "deal_weekday_summary.csv", index=False)

    summary = {
        "target": target,
        "horizon": horizon,
        "spend_multipliers": multipliers,
        "lambda_risk": lambda_risk,
        "top_n": top_n,
        "recency_half_life_days": recency_half_life_days,
        "uncertainty_abs": uncertainty_abs,
        "best_weekday": weekday_summary.iloc[0]["weekday"] if not weekday_summary.empty else None,
        "top_recommendation_dates": top_recommendations.loc[top_recommendations["recommendation"] == "Recommend", "date"].tolist(),
        "interpretation": "Legacy conditional scenario ranking; not financially screened or causal. Baseline error scale is not uplift confidence; calibration required.",
    }
    (out_dir / "deal_recommender_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print("Scenario-based deal recommender complete")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print(f"Saved: {out_dir / 'deal_day_recommendations.csv'}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Scenario-based day-level deal scheduling recommender.")
    parser.add_argument("--target", type=str, default="Revenue")
    parser.add_argument("--horizon", type=int, default=30)
    parser.add_argument("--multipliers", type=str, default="1.25,1.5,2.0")
    parser.add_argument("--lambda-risk", type=float, default=0.3)
    parser.add_argument("--top-n", type=int, default=5)
    parser.add_argument("--recency-half-life", type=float, default=None)
    args = parser.parse_args()

    run_recommender(
        target=args.target,
        horizon=args.horizon,
        multipliers=parse_multipliers(args.multipliers),
        lambda_risk=args.lambda_risk,
        top_n=args.top_n,
        recency_half_life_days=args.recency_half_life,
    )


if __name__ == "__main__":
    main()
