import unittest
from types import SimpleNamespace
from backend.app.services.billing import calculate, forecast

class BillingTests(unittest.TestCase):
    def test_flat_rate_calculation(self):
        self.assertEqual(calculate(120, 320, 7.5, 100, 25), {"units_consumed": 200, "bill_amount": 1625})

    def test_forecast_requires_three_records(self):
        records = [SimpleNamespace(units_consumed=100), SimpleNamespace(units_consumed=150)]
        self.assertFalse(forecast(records, 7.5, 100)["available"])

    def test_forecast_moving_average(self):
        records = [SimpleNamespace(units_consumed=n) for n in [300, 200, 100]]
        result = forecast(records, 7.5, 100)
        self.assertTrue(result["available"])
        self.assertEqual(result["estimated_units"], 200)
        self.assertEqual(result["estimated_bill"], 1600)

if __name__ == "__main__": unittest.main()
