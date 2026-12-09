"""Compare fixed 30-day forecasts on identical rolling origins."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "rebuild_xgboost_pipeline"))
from utils import (TARGET_CONFIGS, aggregate_ad_metrics, aggregate_daily,
                   build_feature_matrix, build_xgb_model, inverse_transform,
                   load_raw_data, recursive_forecast)

HORIZONS = (1, 7, 14, 30)


def validate_daily(y):
    if y.empty or not y.index.is_unique or not y.index.is_monotonic_increasing:
        raise ValueError("Expected a nonempty, sorted, unique daily series")
    if not y.index.equals(pd.date_range(y.index[0], y.index[-1], freq="D")):
        raise ValueError("Missing calendar dates")
    if not np.isfinite(y.to_numpy()).all() or (y <= 0).any():
        raise ValueError("Revenue must be finite and positive for MAPE")


def rolling_origins(y, horizon=30, folds=4, min_train=56):
    validate_daily(y)
    if horizon <= 0 or folds <= 0 or len(y) < folds*horizon + min_train:
        raise ValueError("Insufficient history or invalid fold geometry")
    for i in range(folds):
        end = len(y) - (folds-i)*horizon
        yield y.iloc[:end], y.iloc[end:end+horizon]


def baseline_predictions(train, dates):
    validate_daily(train)
    expected = pd.date_range(train.index[-1]+pd.Timedelta(days=1), periods=len(dates), freq="D")
    if len(train) < 28 or not len(dates) or not dates.equals(expected):
        raise ValueError("Need at least 28 observed days and a consecutive future horizon")
    recent = train.iloc[-28:]
    weekday = recent.groupby(recent.index.dayofweek).mean()
    return {
        "historical_mean": np.full(len(dates), train.mean()),
        "last_28_mean": np.full(len(dates), recent.mean()),
        "same_weekday_4w_mean": np.array([weekday[d.dayofweek] for d in dates]),
        "naive": np.full(len(dates), train.iloc[-1]),
        "seasonal_naive_7": np.resize(train.iloc[-7:].to_numpy(), len(dates)),
    }


def metrics(actual, predicted):
    y, p = np.asarray(actual, dtype=float), np.asarray(predicted, dtype=float)
    if y.shape != p.shape or y.ndim != 1 or not len(y):
        raise ValueError("Expected nonempty aligned one-dimensional arrays")
    if not np.isfinite(y).all() or not np.isfinite(p).all() or (y <= 0).any():
        raise ValueError("Expected finite predictions and positive actuals")
    err = p - y
    rel = np.abs(err) / y
    return {"mape_pct": float(100*rel.mean()), "mae": float(np.abs(err).mean()),
            "rmse": float(np.sqrt(np.mean(err**2))),
            "wape_pct": float(100*np.abs(err).sum()/y.sum()),
            "bias": float(err.mean()), "within_10_pct": float(100*np.mean(rel <= .1))}


def evaluate(raw):
    raw = raw.copy()
    raw["Transaction_Date"] = pd.to_datetime(raw["Transaction_Date"], errors="raise").dt.normalize()
    y = aggregate_daily(raw, "Transaction_Date", "Revenue")
    ads = aggregate_ad_metrics(raw, "Transaction_Date")
    cfg = TARGET_CONFIGS["Revenue"]
    rows, scores, manifest = [], [], []
    for fold, (train, test) in enumerate(rolling_origins(y), 1):
        origin = train.index[-1]
        observed = {k: v.loc[:origin] for k,v in ads.items()}
        # Build inside each fold; no holdout targets or observed ads passed to training.
        table = build_feature_matrix(train.index[1:], train, cfg, observed).dropna()
        model = build_xgb_model(cfg)
        model.fit(table.drop(columns="target"), table["target"].to_numpy())
        preds = baseline_predictions(train, test.index)
        preds["xgboost"] = inverse_transform(
            recursive_forecast(model, train, test.index, cfg, observed), cfg.transform)
        manifest.append({"fold": fold, "origin": str(origin.date()),
                         "history_start": str(train.index[0].date()),
                         "supervised_start": str(table.index[0].date()),
                         "supervised_rows": len(table),
                         "test_start": str(test.index[0].date()), "test_end": str(test.index[-1].date())})
        for name, pred in preds.items():
            for h in HORIZONS:
                scores.append({"fold": fold, "model": name, "horizon": h,
                               **metrics(test.iloc[:h], pred[:h])})
            for step, (date, actual, forecast) in enumerate(zip(test.index, test, pred), 1):
                rows.append({"fold": fold, "origin": str(origin.date()), "date": str(date.date()),
                             "step": step, "model": name, "actual": actual, "prediction": forecast})
    daily, fold_scores = pd.DataFrame(rows), pd.DataFrame(scores)
    # Macro-average across folds: equal weight per origin, including WAPE/RMSE.
    summary = fold_scores.drop(columns="fold").groupby(["model","horizon"], as_index=False).mean()
    return daily, fold_scores, summary, manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT/"outputs"/"evaluation")
    args = parser.parse_args()
    daily, folds, summary, manifest = evaluate(load_raw_data())
    args.output.mkdir(parents=True, exist_ok=True)
    daily.to_csv(args.output/"predictions.csv", index=False)
    folds.to_csv(args.output/"fold_metrics.csv", index=False)
    summary.to_csv(args.output/"summary.csv", index=False)
    (args.output/"fold_manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    print(summary.to_string(index=False))
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
