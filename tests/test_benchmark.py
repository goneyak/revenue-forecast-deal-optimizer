import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evaluation"))
from benchmark import rolling_origins, baseline_predictions, metrics


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.y = pd.Series(np.arange(200, dtype=float)+1,
                           index=pd.date_range("2024-01-01", periods=200))

    def test_four_nonoverlapping_fixed_origins(self):
        folds = list(rolling_origins(self.y))
        self.assertEqual([len(train) for train, _ in folds], [80, 110, 140, 170])
        self.assertEqual([len(test) for _, test in folds], [30]*4)
        pd.testing.assert_series_equal(pd.concat([test for _, test in folds]), self.y.iloc[-120:])
        for train, test in folds:
            self.assertEqual(train.index[-1]+pd.Timedelta(days=1), test.index[0])

    def test_baselines_fixed_at_origin(self):
        train, test = next(rolling_origins(self.y))
        p = baseline_predictions(train, test.index)
        self.assertEqual(len(p), 5)
        np.testing.assert_array_equal(p["naive"], np.repeat(train.iloc[-1], 30))
        np.testing.assert_array_equal(p["seasonal_naive_7"], np.resize(train.iloc[-7:].to_numpy(), 30))
        self.assertTrue(all(len(v)==30 for v in p.values()))
        for k,v in p.items():
            np.testing.assert_array_equal(v, baseline_predictions(train, (test*100).index)[k])

    def test_metric_definitions_and_bias_sign(self):
        result = metrics([100,200], [110,180])
        self.assertAlmostEqual(result["mape_pct"], 10)
        self.assertAlmostEqual(result["mae"], 15)
        self.assertAlmostEqual(result["rmse"], np.sqrt(250))
        self.assertAlmostEqual(result["wape_pct"], 10)
        self.assertAlmostEqual(result["bias"], -5)
        self.assertAlmostEqual(result["within_10_pct"], 100)

    def test_invalid_data_rejected(self):
        for bad in (self.y.iloc[:120], self.y.drop(self.y.index[20]), self.y*0):
            with self.assertRaises(ValueError):
                list(rolling_origins(bad))
        with self.assertRaises(ValueError):
            metrics([0,1], [1,1])
        with self.assertRaises(ValueError):
            metrics([1,2], [1])


if __name__ == "__main__":
    unittest.main()
