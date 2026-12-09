import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "rebuild_xgboost_pipeline"))
from utils import (TARGET_CONFIGS, aggregate_daily, aggregate_ad_metrics,
                   get_calendar_features, load_raw_data, compute_recency_weights,
                   recursive_forecast)
from backtest import sliding_backtest


class InputContractTests(unittest.TestCase):
    def test_shopping_events_derived_from_thanksgiving(self):
        for bf, cm in [("2018-11-23", "2018-11-26"), ("2024-11-29", "2024-12-02"),
                       ("2025-11-28", "2025-12-01")]:
            for name, date in [("is_black_friday", bf), ("is_cyber_monday", cm)]:
                self.assertEqual(get_calendar_features(pd.Timestamp(date))[name], 1)
                self.assertEqual(get_calendar_features(pd.Timestamp(date)-pd.Timedelta(days=7))[name], 0)

    def test_intraday_rows_aggregate_to_calendar_day(self):
        raw = pd.DataFrame({"Transaction_Date":["2024-01-01 09:00","2024-01-01 17:00"],
                            "Revenue":[100.,200.], "Ad_Spend":[10.,20.],
                            "Clicks":[5.,10.], "Impressions":[100.,200.]})
        y = aggregate_daily(raw,"Transaction_Date","Revenue")
        ads = aggregate_ad_metrics(raw,"Transaction_Date")
        self.assertEqual(len(y),1)
        self.assertEqual(y.iloc[0],300)
        self.assertEqual(ads["Ad_Spend"].iloc[0],30)
        self.assertAlmostEqual(ads["Ad_CTR"].iloc[0],.05)
        self.assertAlmostEqual(ads["Ad_CPC"].iloc[0],2.)

    def test_raw_loader_rejects_bad_data(self):
        base = pd.DataFrame({"Transaction_Date":["2024-01-01","2024-01-02"],
                             "Transaction_ID":["a","b"],"Revenue":[10.,20.],
                             "Clicks":[1,2],"Conversion_Rate":[.1,.2],
                             "Impressions":[10,20],"Ad_Spend":[1.,2.]})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"data.csv"
            base.to_csv(path,index=False)
            self.assertEqual(len(load_raw_data(path)),2)
            for col, value in [("Transaction_Date","bad"),("Transaction_Date","2024-01-04"),
                               ("Transaction_ID","a"),("Revenue",-1),("Ad_Spend",float("inf"))]:
                bad=base.copy()
                bad.loc[1,col]=value
                bad.to_csv(path,index=False)
                with self.assertRaises(ValueError):
                    load_raw_data(path)
            base.drop(columns="Clicks").to_csv(path,index=False)
            with self.assertRaises(ValueError):
                load_raw_data(path)

    def test_invalid_fold_geometry_fails_before_training(self):
        idx = pd.date_range("2024-01-01",periods=120)
        y = pd.Series(1.,index=idx)
        df = pd.DataFrame({"target":y})
        for size,n in [(30,4),(0,4),(30,0)]:
            with self.assertRaises(ValueError):
                sliding_backtest(df,TARGET_CONFIGS["Revenue"],{},fold_size=size,n_folds=n,raw_history=y)

    def test_recency_and_forecast_date_validation(self):
        idx = pd.date_range("2024-01-01",periods=3)
        for half_life in (-1,float("nan"),float("inf")):
            with self.assertRaises(ValueError):
                compute_recency_weights(idx,half_life)
        np.testing.assert_allclose(compute_recency_weights(idx,2),[.5,2**(-.5),1.])
        with self.assertRaises(ValueError):
            recursive_forecast(None,pd.Series(1.,index=idx),pd.DatetimeIndex(["2024-01-05"]),
                               TARGET_CONFIGS["Revenue"])
