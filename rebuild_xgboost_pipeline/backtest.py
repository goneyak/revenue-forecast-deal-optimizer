#!/usr/bin/env python3
from __future__ import annotations

"""Run recursive rolling backtests for a selected target.

Key behavior:
- Trains on expanding history.
- Predicts each fold horizon recursively (multi-step), not one-shot X_test scoring.
- Stores fold metrics and absolute errors for uncertainty calibration.
"""

import argparse
import json

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_percentage_error

from uncertainty import calibration_summary, input_hash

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
    validate_daily_index,
    recursive_forecast,
)


def sliding_backtest(
    df: pd.DataFrame,
    config,
    ad_metrics: dict[str, pd.Series],
    fold_size: int = 30,
    n_folds: int = 4,
    recency_half_life_days: float | None = None,
    *,
    raw_history: pd.Series,
) -> list[dict]:
    """Evaluate a model with expanding-window folds and recursive rollout.

    Important detail:
    - Features are generated during rollout from raw-scale history.
    - Model predictions remain in transformed target space and are inverse-transformed
      only for metric computation and error storage.
    """
    if fold_size <= 0 or n_folds <= 0 or len(df) <= fold_size * n_folds:
        raise ValueError("Insufficient training observations or invalid fold geometry")
    validate_daily_index(df.index)
    validate_daily_index(raw_history.index)
    if not df.index.isin(raw_history.index).all():
        raise ValueError("Feature and raw history dates do not align")
    results = []
    rows = len(df)
    for fold in range(n_folds):
        train_end = rows - (n_folds - fold) * fold_size
        test_end = train_end + fold_size
        if test_end > rows:
            break

        train_df = df.iloc[:train_end]
        test_df = df.iloc[train_end:test_end]
        X_train = train_df.drop(columns=["target"])
        y_train = train_df["target"].values
        sample_weight = compute_recency_weights(train_df.index, recency_half_life_days)

        model = build_xgb_model(config)
        model.fit(X_train, y_train, sample_weight=sample_weight)

        # Recursive rollout uses raw-scale history for lag/rolling consistency.
        history_raw = raw_history.loc[raw_history.index <= train_df.index.max()].astype(float)
        pred = recursive_forecast(model, history_raw, test_df.index, config, ad_metrics)

        y_test = test_df["target"].values

        test_pred = inverse_transform(pred, config.transform)
        test_true = inverse_transform(y_test, config.transform)
        mape = float(mean_absolute_percentage_error(test_true, test_pred) * 100)
        within_10 = float(np.mean(np.abs((test_true - test_pred) / np.maximum(np.abs(test_true), 1e-6)) * 100 <= 10) * 100)

        results.append(
            {
                "fold": fold + 1,
                "train_start": str(train_df.index.min()),
                "train_end": str(train_df.index.max()),
                "test_start": str(test_df.index.min()),
                "test_end": str(test_df.index.max()),
                "mape": mape,
                "within_10": within_10,
                "n_test": len(test_df),
                "abs_errors": np.abs(test_true - test_pred).tolist(),
            }
        )
    return results


def run_backtest(target: str, recency_half_life_days: float | None = None) -> None:
    """Entry point for one target backtest and metric persistence."""
    config = TARGET_CONFIGS[target]
    raw = load_raw_data()
    ad_metrics = aggregate_ad_metrics(raw, "Transaction_Date")

    daily_target = aggregate_daily(raw, "Transaction_Date", target)
    df = build_feature_matrix(daily_target.index[1:], daily_target, config, ad_metrics).dropna().sort_index()

    if len(df) <= 120:
        raise ValueError("Not enough rows for backtest. More than 120 feature rows are required.")

    backtest_results = sliding_backtest(
        df,
        config,
        ad_metrics,
        recency_half_life_days=recency_half_life_days,
        raw_history=daily_target,
    )
    summary = {
        "target": target,
        "folds": len(backtest_results),
        "avg_mape": float(np.mean([r["mape"] for r in backtest_results])),
        "avg_within_10": float(np.mean([r["within_10"] for r in backtest_results])),
        "recency_half_life_days": recency_half_life_days,
        "input_sha256": input_hash(raw_data_path()),
        "calibration": calibration_summary(backtest_results),
    }

    out_dir = backtest_output_dir(target)
    ensure_dir(out_dir)
    (out_dir / "metrics.json").write_text(json.dumps({"summary": summary, "folds": backtest_results}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Backtest complete for {target}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run rolling CV backtest for a target.")
    parser.add_argument("--target", choices=tuple(TARGET_CONFIGS), default="Revenue")
    parser.add_argument("--recency-half-life", type=float, default=None)
    args = parser.parse_args()
    run_backtest(args.target, recency_half_life_days=args.recency_half_life)
