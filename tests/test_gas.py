import unittest
from types import SimpleNamespace

from backend.app.routes.gas import contiguous_monthly_tail
from backend.app.services.gas import calculate_lpg, calculate_png, forecast_gas_series


class GasServiceTests(unittest.TestCase):
    def test_png_applies_correction_factor_before_rate(self):
        result = calculate_png(120, 150, 10, fixed_charges=20, additional_charges=5, taxes=15, correction_factor=1.1)
        self.assertEqual(result["raw_consumption_scm"], 30)
        self.assertEqual(result["consumption_scm"], 33)
        self.assertEqual(result["bill_amount"], 370)

    def test_png_rejects_reversed_meter_readings(self):
        with self.assertRaises(ValueError):
            calculate_png(150, 120, 10)

    def test_lpg_subtracts_subsidy_and_tracks_purchases(self):
        result = calculate_lpg(2, 900, delivery_charges=40, subsidy=100, other_charges=10)
        self.assertEqual(result["gross_expense"], 1850)
        self.assertEqual(result["expense_amount"], 1750)
        self.assertIn("not confirmed same-month consumption", result["usage_note"])

    def test_lpg_subsidy_cannot_exceed_gross_charges(self):
        with self.assertRaises(ValueError):
            calculate_lpg(1, 500, subsidy=501)

    def test_forecast_requires_three_months_and_uses_moving_average(self):
        self.assertFalse(forecast_gas_series([20, 30])["available"])
        result = forecast_gas_series([20, 30, 40, 50])
        self.assertEqual(result["estimated_next_value"], 40)
        self.assertEqual({r["model_name"] for r in result["forecasts"]}, {"moving_average"})

    def test_gas_regressors_require_twelve_months(self):
        with self.assertRaises(ValueError):
            forecast_gas_series([10, 11, 12, 13, 14], "linear_regression")
        result = forecast_gas_series([30 + 2 * i for i in range(18)])
        self.assertEqual({r["model_name"] for r in result["forecasts"]}, {"moving_average", "linear_regression", "random_forest"})
        self.assertEqual({r["model_name"] for r in result["evaluations"]}, {"moving_average", "linear_regression", "random_forest"})
        self.assertTrue(all(row["test_count"] > 0 for row in result["evaluations"]))

    def test_forecasts_use_only_uninterrupted_monthly_history(self):
        rows = [SimpleNamespace(billing_month=m) for m in ("2024-10", "2024-11", "2025-01", "2025-02", "2025-03")]
        self.assertEqual([r.billing_month for r in contiguous_monthly_tail(rows)], ["2025-01", "2025-02", "2025-03"])


if __name__ == "__main__":
    unittest.main()
