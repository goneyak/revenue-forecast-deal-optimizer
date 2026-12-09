#!/usr/bin/env python3
from __future__ import annotations

"""Train final model and generate a 30-day recursive forecast.

Highlights:
- Uses the same recursive mechanics as backtest for consistency.
- Builds 85% intervals from backtest out-of-fold error quantiles when available.
"""

import argparse
import pandas as pd
import numpy as np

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
    forecast_output_dir,
    inverse_transform,
    raw_data_path,
    load_raw_data,
    recursive_forecast,
)


def run_forecast(target: str, recency_half_life_days: float | None = None) -> None:
    """Train on full history and forecast next 30 daily points."""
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
    future_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=30, freq="D")

    # Keep autoregressive feature generation on raw scale during rollout.
    history_raw = daily_target.astype(float).copy()
    preds_transformed = recursive_forecast(model, history_raw, future_dates, config, ad_metrics)
    preds = inverse_transform(preds_transformed, config.transform)

    metrics_path = backtest_output_dir(target) / "metrics.json"
    quantile_85 = load_half_width(metrics_path, target, recency_half_life_days, raw_data_path())

    lower_bounds = np.maximum(preds - quantile_85, 0)
    upper_bounds = preds + quantile_85

    out_dir = forecast_output_dir(target)
    ensure_dir(out_dir)
    forecast_df = pd.DataFrame({
        "date": future_dates,
        "prediction": preds,
        "lower_85": lower_bounds,
        "upper_85": upper_bounds
    })
    forecast_df.to_csv(out_dir / "forecast_30d.csv", index=False)
    print(f"Saved 30-day forecast with nominal 85% empirical error bands for {target} to {out_dir / 'forecast_30d.csv'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train final XGBoost model and forecast next 30 days.")
    parser.add_argument("--target", choices=tuple(TARGET_CONFIGS), default="Revenue")
    parser.add_argument("--recency-half-life", type=float, default=None)
    args = parser.parse_args()
    run_forecast(args.target, recency_half_life_days=args.recency_half_life)
