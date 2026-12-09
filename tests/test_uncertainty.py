import sys
import tempfile
import json
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/"rebuild_xgboost_pipeline"), str(ROOT/"evaluation")]
from uncertainty import empirical_half_width, calibration_summary, load_half_width, input_hash, CALIBRATION_VERSION
from scenario_sensitivity import analyze


class CalibrationTests(unittest.TestCase):
    def test_absolute_error_quantile_uses_85_not_92_5(self):
        self.assertEqual(empirical_half_width(range(1,101)), 85)
        for bad in ([], [-1], [float("nan")]):
            with self.assertRaises(ValueError):
                empirical_half_width(bad)

    def test_forward_fold_does_not_calibrate_on_current_errors(self):
        folds = [{"fold":1, "abs_errors":[1]*30},
                 {"fold":2, "abs_errors":[100]*30}]
        result = calibration_summary(folds)
        self.assertEqual(result["forward_fold_coverage"][0]["half_width"], 1)
        self.assertEqual(result["forward_pooled_coverage"], 0)
        self.assertEqual(result["half_width"], 100)

    def test_missing_legacy_and_mismatched_calibration_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            raw, met = Path(d)/"raw.csv", Path(d)/"metrics.json"
            raw.write_text("data")
            with self.assertRaises(ValueError):
                load_half_width(met,"Revenue",None,raw)
            met.write_text(json.dumps({"summary":{"abs_error_quantile_925":10}}))
            with self.assertRaises(ValueError):
                load_half_width(met,"Revenue",None,raw)
            met.write_text(json.dumps({"summary":{"target":"Revenue",
                "recency_half_life_days":None, "input_sha256":input_hash(raw),
                "calibration":{"version":CALIBRATION_VERSION,"level":.85,
                               "n_errors":120,"half_width":10}}}))
            self.assertEqual(load_half_width(met,"Revenue",None,raw),10)
            for recency, horizon in ((30,30),(None,31)):
                with self.assertRaises(ValueError):
                    load_half_width(met,"Revenue",recency,raw,horizon)
            raw.write_text("changed")
            with self.assertRaises(ValueError):
                load_half_width(met,"Revenue",None,raw)


class SensitivityTests(unittest.TestCase):
    def test_cost_sensitivity_uses_fixed_model_gate(self):
        df = pd.DataFrame({"date":["2025-01-01","2025-01-02"],
                           "scenario_name":["a","a"],"uplift":[5.,1000.],
                           "extra_ad_cost":[100.,100.],"model_filter_pass":[True,False]})
        grid, eligible = analyze(df)
        self.assertEqual(len(eligible),1)
        self.assertAlmostEqual(eligible.break_even_cost_weight.iloc[0],.05)
        self.assertAlmostEqual(eligible.break_even_margin_full_cost.iloc[0],20.)
        historical = grid[grid.family=="historical_proxy_sensitivity"]
        self.assertEqual(historical.positive_rows.tolist(),[1,1,0,0,0,0,0,0])
        self.assertEqual(grid[grid.family=="hypothetical_full_cost_margin"].positive_rows.sum(),0)
