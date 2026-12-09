"""Descriptive diagnostics on the original synthetic dataset; no model fitting."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/raw/synthetic_ecommerce_data.csv"


def summarize(path=DATA):
    raw = pd.read_csv(path)
    dates = pd.to_datetime(raw["Transaction_Date"], errors="raise").dt.normalize()
    daily = raw.assign(date=dates).groupby("date").agg(
        revenue=("Revenue", "sum"), transactions=("Revenue", "size"),
        spend=("Ad_Spend", "sum"), clicks=("Clicks", "sum"),
        impressions=("Impressions", "sum"),
    ).sort_index()
    expected = pd.date_range(daily.index.min(), daily.index.max(), freq="D")
    if not daily.index.equals(expected):
        raise ValueError("Missing calendar dates; define an explicit policy before backtesting")
    y = daily["revenue"]
    if len(y) <= 120 or (y <= 0).any():
        raise ValueError("Diagnostics require positive revenue and more than 120 daily observations")
    peak_date = y.idxmax()
    no_peak = y.drop(peak_date)
    daily_without_peak = daily.drop(peak_date)
    def moments(s):
        return {"mean": float(s.mean()), "std_sample": float(s.std()),
                "cv": float(s.std() / s.mean()), "median": float(s.median()),
                "min": float(s.min()), "max": float(s.max())}
    folds = []
    for i in range(4):
        end = len(y) - (4-i)*30
        train, test = y.iloc[:end], y.iloc[end:end+30]
        recent = train.iloc[-28:]
        weekday = recent.groupby(recent.index.dayofweek).mean()
        predictions = {
            "historical_mean": np.repeat(train.mean(), len(test)),
            "last_28_mean": np.repeat(recent.mean(), len(test)),
            "same_weekday_4w_mean": np.array([weekday[d.dayofweek] for d in test.index]),
            "last_observation": np.repeat(train.iloc[-1], len(test)),
            "seasonal_naive_7": np.resize(train.iloc[-7:].to_numpy(), len(test)),
        }
        folds.append({"origin": str(train.index[-1].date()), "test_start": str(test.index[0].date()),
                      "test_end": str(test.index[-1].date()), "train_days": len(train),
                      "mape_pct": {k: float(np.mean(np.abs((test.to_numpy()-p)/test.to_numpy()))*100)
                                   for k,p in predictions.items()}})
    baseline = {k: float(np.mean([f["mape_pct"][k] for f in folds]))
                for k in folds[0]["mape_pct"]}
    return {
        "input_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "rows": len(raw), "days": len(y), "start": str(y.index[0].date()),
        "end": str(y.index[-1].date()), "missing_cells": int(raw.isna().sum().sum()),
        "duplicate_transaction_ids": int(raw["Transaction_ID"].duplicated().sum()),
        "transactions_per_day": moments(daily.transactions),
        "revenue": moments(y), "revenue_excluding_peak_descriptive_only": moments(no_peak),
        "peak_date": str(peak_date.date()), "peak_revenue": float(y.max()),
        "autocorrelation": {str(k): float(y.autocorr(k)) for k in (1,2,7,14,28)},
        "weekday_mean": {str(k): float(v) for k,v in y.groupby(y.index.day_name()).mean().items()},
        "same_day_correlations_descriptive_not_predictive": daily.corr()["revenue"].drop("revenue").to_dict(),
        "correlations_without_peak_descriptive_only": daily_without_peak.corr()["revenue"].drop("revenue").to_dict(),
        "lagged_ad_correlations_descriptive_only": {
            f"{col}_lag_{lag}": float(y.corr(daily[col].shift(lag)))
            for col in ("spend","clicks","impressions") for lag in (1,7,14)},
        "baseline_mape_pct": baseline, "folds": folds,
        "limitations": "Full-series diagnostics are retrospective, not model selection evidence. Baselines use only observations before each origin; all test days including the peak are retained. R05 will align the exact original feature-table training start. Correlations are not causal."
    }


if __name__ == "__main__":
    result = summarize()
    output = ROOT / "r03-evidence"
    output.mkdir(exist_ok=True)
    payload = json.dumps(result, indent=2, allow_nan=False)
    (output / "diagnostics.json").write_text(payload + "\n")
    print(payload)
