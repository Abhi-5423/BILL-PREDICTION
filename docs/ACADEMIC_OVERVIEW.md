# Academic project overview

## Title

AI-Based Electricity Bill Prediction and Energy Consumption Management System

## Problem statement

Households often see a utility bill only after a billing period ends. This project records monthly meter readings, estimates bills with clearly stated assumptions, and compares simple forecasting models when sufficient history is available.

## Objectives

1. Maintain monthly consumption records locally.
2. Calculate configurable bill estimates without claiming utility tariff accuracy.
3. Compare moving-average, linear-regression, and random-forest forecasts.
4. Offer appliance, budget, anomaly, and user-configured tariff tools.
5. Provide responsive, offline-capable access with export and backup.

## Scope and evaluation

Phase 1 uses a flat rate and three-month moving average. Model lab evaluation uses a chronological holdout and MAE, RMSE, and R². Results depend on dataset size and representativeness. See [MODEL_METHODOLOGY.md](MODEL_METHODOLOGY.md) for feature construction and limitations.

## Reproducibility

Run the API unit tests with `python -m unittest discover -s tests -v`. Import a sourced monthly CSV, record its source URL, train both models, and compare the saved holdout metrics. Keep the input CSV and exported backup with the project report when permitted by the dataset license.

## Limitations

There is no official tariff feed, utility account connection, weather feed, or multi-user cloud service. OCR requires review. The local password feature is a single-user lock, not production identity management. Model accuracy is not a guarantee of future bills.
