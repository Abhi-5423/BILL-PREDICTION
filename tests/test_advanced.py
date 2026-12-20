import unittest
from backend.app.services.energy import appliance_usage, detect_anomaly, simulate_savings
from backend.app.services.ml import evaluate_models

class AdvancedFeatureTests(unittest.TestCase):
    def test_appliance_monthly_estimate(self):
        self.assertEqual(appliance_usage(1000,3,30,7.5),{"monthly_kwh":90,"monthly_cost":675})

    def test_energy_saving_scenario(self):
        result=simulate_savings([{"name":"Fan","watts":60,"hours_per_day":10,"days_per_month":30}],{"Fan":20},7.5)
        self.assertEqual(result["estimated_savings_kwh"],3.6)

    def test_anomaly_requires_history(self):
        self.assertFalse(detect_anomaly([100,100,100])["available"])

    def test_regression_models_are_evaluated(self):
        result=evaluate_models([150+i*8 for i in range(18)])
        self.assertEqual({m["model_name"] for m in result},{"linear_regression","random_forest"})
        self.assertTrue(all(m["test_count"]>0 and m["next_units"]>=0 for m in result))

if __name__ == "__main__": unittest.main()
