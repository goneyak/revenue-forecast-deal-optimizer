import unittest
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rebuild_xgboost_pipeline"))
from utils import TARGET_CONFIGS, build_feature_matrix, build_feature_row, recursive_forecast
from deal_scheduling_recommender import make_spend_plan

CFG = TARGET_CONFIGS["Revenue"]


class RecordingModel:
    def __init__(self):
        self.rows = []

    def predict(self, frame):
        self.rows.append(frame.copy())
        return np.log1p(frame["Ad_Spend_prev_day"].to_numpy() + 100)


class PointInTimeTests(unittest.TestCase):
    def setUp(self):
        self.dates = pd.date_range("2024-01-01", periods=100)
        self.history = pd.Series(np.arange(100, dtype=float) + 100, index=self.dates)
        self.ads = {
            "Ad_Spend": pd.Series(np.arange(100, dtype=float) + 10, index=self.dates),
            "Ad_CTR": pd.Series(0.2, index=self.dates),
            "Ad_CPC": pd.Series(0.5, index=self.dates),
        }

    def test_feature_row_invariant_to_current_and_future_targets_and_ads(self):
        for current in (self.dates[1], self.dates[65]):
            changed_y = self.history.copy()
            changed_y.loc[current:] = 1e7
            changed_ads = {k: v.copy() for k, v in self.ads.items()}
            for v in changed_ads.values():
                v.loc[current:] = 1e7
            a = build_feature_row(current, self.history, CFG, self.ads)
            b = build_feature_row(current, changed_y, CFG, changed_ads)
            self.assertEqual(a, b)

    def test_feature_matrix_prefix_invariant(self):
        cutoff = self.dates[70]
        full = build_feature_matrix(self.dates, self.history, CFG, self.ads)
        prefix = build_feature_matrix(self.dates[:71], self.history.loc[:cutoff], CFG,
                                      {k: v.loc[:cutoff] for k, v in self.ads.items()})
        pd.testing.assert_frame_equal(full.loc[:cutoff], prefix)

    def test_recursive_forecast_ignores_observed_ads_after_origin(self):
        origin = self.dates[69]
        history = self.history.loc[:origin]
        dates = self.dates[70:]
        altered = {k: v.copy() for k, v in self.ads.items()}
        for v in altered.values():
            v.loc[dates] = 1e7
        a, b = RecordingModel(), RecordingModel()
        p = recursive_forecast(a, history, dates, CFG, self.ads)
        q = recursive_forecast(b, history, dates, CFG, altered)
        np.testing.assert_array_equal(p, q)
        for ar, br in zip(a.rows, b.rows):
            pd.testing.assert_frame_equal(ar, br)
        self.assertEqual(a.rows[-1]["Ad_Spend_prev_day"].iloc[0],
                         self.ads["Ad_Spend"].loc[origin])

    def test_explicit_future_spend_plan_respects_lag_and_history(self):
        history = self.history.iloc[:70]
        dates = self.dates[70:]
        observed = {k: v.iloc[:70].copy() for k, v in self.ads.items()}
        saved = observed["Ad_Spend"].copy()
        plan = make_spend_plan(observed, dates, 2.0)
        a, b = RecordingModel(), RecordingModel()
        p = recursive_forecast(a, history, dates, CFG, observed)
        q = recursive_forecast(b, history, dates, CFG, observed, planned_spend=plan)
        self.assertEqual(p[0], q[0])
        self.assertNotEqual(p[1], q[1])
        self.assertEqual(b.rows[1]["Ad_Spend_prev_day"].iloc[0], plan.iloc[0])
        self.assertEqual(b.rows[-1]["Ad_CTR_prev_day"].iloc[0], 0.2)
        pd.testing.assert_series_equal(observed["Ad_Spend"], saved)

    def test_reject_spend_plan_that_overwrites_history(self):
        history = self.history.iloc[:70]
        dates = self.dates[70:]
        plan = pd.Series(100.0, index=[history.index[-1]])
        with self.assertRaises(ValueError):
            recursive_forecast(RecordingModel(), history, dates, CFG, self.ads, planned_spend=plan)


if __name__ == "__main__":
    unittest.main()
