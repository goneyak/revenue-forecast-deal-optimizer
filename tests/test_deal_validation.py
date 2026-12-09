import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rebuild_xgboost_pipeline"))
from deal_recommendations import add_financial_proxies, classify_candidates, extend_ad_metrics_for_future
from deal_scheduling_recommender import parse_multipliers


class DealValidationTests(unittest.TestCase):
    def test_proxy_formula_and_undefined_roi(self):
        raw = pd.DataFrame({"uplift": [50., 5., 20., 20.],
                            "future_scenario_ad_spend": [200., 200., 100., 90.],
                            "future_baseline_ad_spend": [100.]*4})
        result = add_financial_proxies(raw, .1)
        np.testing.assert_allclose(result["incremental_profit_proxy"], [40., -5., 20., 21.])
        np.testing.assert_allclose(result["roi_proxy"].iloc[:2], [.4, -.05])
        self.assertTrue(result["roi_proxy"].iloc[2:].isna().all())

    def test_distinct_model_and_financial_gates(self):
        data = pd.DataFrame({"date": ["2025-01-01"]*5,
                             "baseline_revenue": [1000.]*5,
                             "scenario_revenue": [1050., 1005., 1050., 999., 1050.],
                             "uplift": [50., 5., 50., -1., 50.],
                             "uplift_pct": [5., .5, 5., -.1, 5.],
                             "interval_width_pct": [.2, .2, .9, .2, .2],
                             "future_scenario_ad_spend": [200., 200., 200., 200., 100.],
                             "future_baseline_ad_spend": [100.]*5})
        result = classify_candidates(add_financial_proxies(data, .1), .003, .27, .15)
        self.assertEqual(result["model_filter_pass"].tolist(), [True,True,False,False,True])
        self.assertEqual(result["recommend_flag"].tolist(), [True,False,False,False,False])
        self.assertEqual(result["eligibility_reason"].iloc[1], "nonpositive_financial_proxy")
        self.assertEqual(result["eligibility_reason"].iloc[2], "baseline_interval_too_wide")

    def test_spend_plan_does_not_rewrite_observations(self):
        dates = pd.date_range("2024-01-01", periods=4)
        ads = {"Ad_Spend": pd.Series([10.,20.], index=dates[:2]),
               "Ad_CTR": pd.Series([.1,.2], index=dates[:2])}
        out = extend_ad_metrics_for_future(ads, dates[2:], 1.5)
        for key, original in ads.items():
            pd.testing.assert_series_equal(out[key].iloc[:2], original, check_freq=False)
        np.testing.assert_allclose(out["Ad_Spend"].iloc[2:], [30.,30.])
        np.testing.assert_allclose(out["Ad_CTR"].iloc[2:], [.2,.2])
        with self.assertRaises(ValueError):
            extend_ad_metrics_for_future(ads, dates[1:], 1.5)
        with self.assertRaises(ValueError):
            extend_ad_metrics_for_future(ads, dates[2:], float("nan"))

    def test_invalid_parameters(self):
        for value in ("nan", "inf", "0", "-1"):
            with self.assertRaises(ValueError):
                parse_multipliers(value)
        with self.assertRaises(ValueError):
            add_financial_proxies(pd.DataFrame(), -1)


if __name__ == "__main__":
    unittest.main()
