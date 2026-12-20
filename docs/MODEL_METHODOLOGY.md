# Model and analytics methodology

## Data handling

Data is read from the local consumption table and optional user-supplied CSV datasets. Values are ordered by month. Existing user readings take precedence when a month appears in both sources. Imported sources remain separately identifiable and can be deleted from the model lab.

## Forecast models

Each supervised row contains the previous two monthly values, a three-month mean, and sine/cosine month-cycle features. The last 20% of the derived rows are held out chronologically. Linear regression uses standardized inputs and gradient descent. The random forest uses bootstrapped, shallow regression trees with random feature selection. Evaluation includes MAE, RMSE, and R²; each trained comparison is saved for review. Twelve monthly values is the minimum, but more complete multi-year data is recommended. The model does not account for weather, household changes, tariff changes, outages, or appliance-level behavior.

## Other estimates

Appliance energy uses rated watts and entered usage time. Savings simulation is a scenario, not a guaranteed saving. High-usage alerts use the latest value and up to six prior months. The threshold is a simple anomaly flag and does not diagnose the cause. User-configured tariff slabs are progressive and are not an official tariff database.

## Data quality

Use CSV headers `billing_month,units_consumed`; months must use `YYYY-MM` and kWh must be nonnegative. Keep source URL and effective period when known. Review duplicate months before training.
