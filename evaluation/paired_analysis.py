"""Descriptive paired comparison of existing common-origin predictions."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd


def analyze(predictions):
    required = {"fold", "origin", "date", "step", "model", "actual", "prediction"}
    if not required.issubset(predictions.columns):
        raise ValueError("Missing prediction fields")
    key = ["fold", "origin", "date", "step"]
    if predictions.duplicated(key + ["model"]).any():
        raise ValueError("Duplicate predictions")
    if (predictions["actual"] <= 0).any() or not np.isfinite(predictions[["actual", "prediction"]]).all().all():
        raise ValueError("Expected finite predictions and positive actuals")
    if (predictions.groupby(key)["actual"].nunique() != 1).any():
        raise ValueError("Models disagree on actual values")
    actual = predictions.groupby(key)["actual"].first()
    wide = predictions.pivot(index=key, columns="model", values="prediction")
    if wide.isna().any().any():
        raise ValueError("Unaligned model predictions")
    if "xgboost" not in wide or "historical_mean" not in wide or "last_28_mean" not in wide:
        raise ValueError("Required models missing")
    errors = wide.sub(actual, axis=0).abs().div(actual, axis=0) * 100
    peak = actual.idxmax()
    result = {"peak_date": str(peak[2]), "peak_actual": float(actual.loc[peak]),
              "peak_absolute_percentage_error": errors.loc[peak].to_dict(),
              "comparisons": {}}
    for name in ("historical_mean", "last_28_mean"):
        delta = errors["xgboost"] - errors[name]
        by_fold = delta.groupby(level="fold").mean()
        result["comparisons"][name] = {
            "fold_mape_delta_pp": {str(k): float(v) for k, v in by_fold.items()},
            "mean_delta_pp": float(by_fold.mean()),
            "fold_delta_sd_pp": float(by_fold.std(ddof=1)),
            "xgboost_fold_wins": int((by_fold < 0).sum()),
            "ties": int((by_fold == 0).sum()),
            "peak_excluded_pooled_delta_pp": float(delta.drop(peak).mean()),
        }
    result["limitations"] = "Descriptive paired results only; four reused origins, no inference. Peak-excluded result is sensitivity analysis, not a replacement headline metric."
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=Path("outputs/evaluation/predictions.csv"))
    args = parser.parse_args()
    result = analyze(pd.read_csv(args.input))
    payload = json.dumps(result, indent=2, allow_nan=False)
    (args.input.parent / "paired_analysis.json").write_text(payload + "\n")
    print(payload)
