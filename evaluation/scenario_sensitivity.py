"""Conditional sensitivity of fixed scenario forecasts; no causal interpretation."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def analyze(candidates):
    required = ["date", "scenario_name", "uplift", "extra_ad_cost", "model_filter_pass"]
    if not set(required).issubset(candidates):
        raise ValueError("Missing scenario audit columns")
    if candidates.duplicated(["date", "scenario_name"]).any():
        raise ValueError("Duplicate date/scenario rows")
    valid = candidates.loc[candidates.model_filter_pass & (candidates.extra_ad_cost > 0)].copy()
    if not np.isfinite(valid[["uplift","extra_ad_cost"]].to_numpy()).all():
        raise ValueError("Nonfinite candidate values")
    valid["break_even_cost_weight"] = valid.uplift / valid.extra_ad_cost
    valid["break_even_margin_full_cost"] = valid.extra_ad_cost / valid.uplift
    rows = []
    def record(family, margin, weight):
        proxy = margin * valid.uplift - weight * valid.extra_ad_cost
        positive = valid.loc[proxy > 0]
        rows.append({"family": family, "margin_assumption": margin,
                     "cost_weight": weight, "positive_rows": len(positive),
                     "unique_dates": int(positive.date.nunique()),
                     "model_eligible_rows": len(valid)})
    for weight in (0, .025, .05, .075, .1, .25, .5, 1):
        record("historical_proxy_sensitivity", 1., weight)
    for margin in (.1, .2, .3, .4, .5, .75, 1.):
        record("hypothetical_full_cost_margin", margin, 1.)
    return pd.DataFrame(rows), valid


def main():
    root = ROOT / "outputs" / "recommendations" / "revenue"
    raw = pd.read_csv(root/"deal_candidates_v3_audit.csv")
    sensitivity, eligible = analyze(raw)
    sensitivity.to_csv(root/"sensitivity_grid.csv", index=False)
    eligible[["date","scenario_name","uplift","extra_ad_cost","break_even_cost_weight",
              "break_even_margin_full_cost"]].to_csv(root/"break_even_candidates.csv", index=False)
    print(sensitivity.to_string(index=False))
    print(eligible[["date","scenario_name","break_even_cost_weight","break_even_margin_full_cost"]].to_string(index=False))
    print("Illustrative assumptions, fixed forecasts and model gates; not causal effects or estimated actual margins.")


if __name__ == "__main__":
    main()
