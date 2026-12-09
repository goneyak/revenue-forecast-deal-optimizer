"""Empirical marginal forecast bands, not causal uplift confidence intervals."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np

CALIBRATION_VERSION = "origin-safe-absolute-error-v2"
LEVEL = 0.85


def empirical_half_width(errors, level=LEVEL):
    """Smallest empirical absolute-error order statistic covering at least level."""
    e = np.asarray(errors, dtype=float)
    if e.ndim != 1 or not len(e) or not np.isfinite(e).all() or (e < 0).any():
        raise ValueError("Expected nonempty finite nonnegative absolute errors")
    if not 0 < level < 1:
        raise ValueError("Level must lie strictly between zero and one")
    return float(np.sort(e)[math.ceil(level * len(e)) - 1])


def calibration_summary(folds):
    errors = np.concatenate([np.asarray(f["abs_errors"], dtype=float) for f in folds])
    width = empirical_half_width(errors)
    forward = []
    prior = []
    for f in folds:
        e = np.asarray(f["abs_errors"], dtype=float)
        if prior:
            q = empirical_half_width(prior)
            forward.append({"fold": f["fold"], "calibration_n": len(prior),
                            "evaluation_n": len(e), "half_width": q,
                            "coverage": float(np.mean(e <= q))})
        prior.extend(e.tolist())
    return {"version": CALIBRATION_VERSION, "level": LEVEL, "n_errors": len(errors),
            "half_width": width, "pooled_in_sample_coverage": float(np.mean(errors <= width)),
            "forward_fold_coverage": forward,
            "forward_pooled_coverage": (sum(x["coverage"]*x["evaluation_n"] for x in forward)
                                         / sum(x["evaluation_n"] for x in forward)) if forward else None,
            "interpretation": "Empirical marginal error band; not guaranteed future coverage or uplift uncertainty."}


def input_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_half_width(metrics_path, target, recency_half_life_days, raw_path, horizon=30):
    """Fail closed on missing, legacy or incompatible calibration."""
    if not 1 <= horizon <= 30:
        raise ValueError("Calibration supports horizons 1 through 30 only")
    path = Path(metrics_path)
    if not path.is_file():
        raise ValueError("Missing calibration: run backtest.py for this target first")
    summary = json.loads(path.read_text(encoding="utf-8"))["summary"]
    cal = summary.get("calibration", {})
    if (cal.get("version") != CALIBRATION_VERSION or cal.get("level") != LEVEL
        or summary.get("target") != target
        or summary.get("recency_half_life_days") != recency_half_life_days
        or summary.get("input_sha256") != input_hash(raw_path)
        or cal.get("n_errors") != 120):
        raise ValueError("Incompatible calibration: rerun the corrected backtest with matching inputs")
    width = float(cal["half_width"])
    if not np.isfinite(width) or width < 0:
        raise ValueError("Invalid calibrated half-width")
    return width
