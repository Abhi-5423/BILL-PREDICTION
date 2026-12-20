"""Gas-specific bill arithmetic and independent forecasting helpers."""
from __future__ import annotations

from math import sqrt
from statistics import mean
from typing import Literal

from .ml import evaluate_models

GasType = Literal["png", "lpg"]
FORECAST_MODELS = {"moving_average", "linear_regression", "random_forest"}


def calculate_png(
    previous_reading: float,
    current_reading: float,
    rate_per_scm: float,
    fixed_charges: float = 0,
    additional_charges: float = 0,
    taxes: float = 0,
    correction_factor: float = 1,
) -> dict:
    if min(previous_reading, current_reading, rate_per_scm, fixed_charges, additional_charges, taxes) < 0:
        raise ValueError("PNG readings, rate, and charges must be nonnegative.")
    if current_reading < previous_reading:
        raise ValueError("Current PNG meter reading must be at least the previous reading.")
    if correction_factor <= 0:
        raise ValueError("The PNG billing correction factor must be greater than zero.")
    raw_scm = current_reading - previous_reading
    corrected_scm = raw_scm * correction_factor
    energy_charge = corrected_scm * rate_per_scm
    bill = energy_charge + fixed_charges + additional_charges + taxes
    return {
        "raw_consumption_scm": round(raw_scm, 3),
        "consumption_scm": round(corrected_scm, 3),
        "correction_factor": correction_factor,
        "energy_charge": round(energy_charge, 2),
        "bill_amount": round(bill, 2),
        "method": "Meter difference × configured correction factor × entered rate, plus entered charges and taxes",
    }


def calculate_lpg(
    cylinders_purchased: float,
    price_per_cylinder: float,
    delivery_charges: float = 0,
    subsidy: float = 0,
    other_charges: float = 0,
) -> dict:
    values = (cylinders_purchased, price_per_cylinder, delivery_charges, subsidy, other_charges)
    if min(values) < 0:
        raise ValueError("LPG quantities and charges must be nonnegative.")
    gross = cylinders_purchased * price_per_cylinder + delivery_charges + other_charges
    if subsidy > gross:
        raise ValueError("Subsidy cannot exceed the LPG charges before subsidy.")
    return {
        "gross_expense": round(gross, 2),
        "expense_amount": round(gross - subsidy, 2),
        "cylinders_purchased": cylinders_purchased,
        "method": "Purchased cylinders × entered price, plus delivery and other charges, less entered subsidy",
        "usage_note": "Cylinder purchases and cylinder contents are purchase measures, not confirmed same-month consumption.",
    }


def evaluate_gas_series(values: list[float]) -> list[dict]:
    """Fit fresh models to one gas-only series with a chronological holdout."""
    if len(values) < 12:
        raise ValueError("At least 12 consecutive monthly records of this gas type are required to evaluate regression models.")
    predictions = evaluate_models(values)
    target_count = len(values) - 3
    split = max(1, int(target_count * .8))
    split = min(split, target_count - 1)
    test_indexes = range(3 + split, len(values))
    actual = [values[index] for index in test_indexes]
    baseline = [mean(values[index - 3:index]) for index in test_indexes]
    baseline_result = {
        "model_name": "moving_average",
        "sample_count": len(values),
        "train_count": split,
        "test_count": len(actual),
        **regression_metrics(actual, baseline),
        "next_units": round(max(0, mean(values[-3:])), 2),
    }
    return [baseline_result, *predictions]


def forecast_gas_series(values: list[float], model: str = "moving_average") -> dict:
    if model not in FORECAST_MODELS:
        raise ValueError("Choose moving_average, linear_regression, or random_forest.")
    if len(values) < 3:
        return {
            "available": False,
            "records_required": 3,
            "records_available": len(values),
            "series_counted": len(values),
            "selected_model": model,
            "forecasts": [],
            "evaluations": [],
            "limitation": "Add at least three consecutive monthly records for this gas type to show a moving-average forecast.",
        }

    baseline = mean(values[-3:])
    forecasts = [{"model_name": "moving_average", "next_value": round(max(0, baseline), 3)}]
    evaluations: list[dict] = []
    if len(values) >= 12:
        evaluations = evaluate_gas_series(values)
        forecasts = [{"model_name": row["model_name"], "next_value": row["next_units"]} for row in evaluations]

    selected = next((row for row in forecasts if row["model_name"] == model), None)
    if selected is None:
        raise ValueError("At least 12 consecutive monthly records of this gas type are required for regression forecasts.")
    return {
        "available": True,
        "records_required": 3,
        "records_available": len(values),
        "series_counted": len(values),
        "selected_model": model,
        "estimated_next_value": selected["next_value"],
        "forecasts": forecasts,
        "evaluations": evaluations,
        "method": "Three-month moving average" if model == "moving_average" else f"Gas-only {model.replace('_', ' ')} with chronological holdout evaluation",
        "limitation": "LPG forecasts describe purchase quantities from purchase history, not confirmed gas consumed during each month." if model == "moving_average" else "Experimental gas-only forecast. Short histories, changing prices, seasons, and supplier changes can affect results.",
    }


def regression_metrics(actual: list[float], predicted: list[float]) -> dict:
    errors = [p - a for a, p in zip(actual, predicted)]
    mae = sum(abs(error) for error in errors) / len(errors)
    rmse = sqrt(sum(error * error for error in errors) / len(errors))
    avg = mean(actual)
    total = sum((value - avg) ** 2 for value in actual)
    r2 = 1 - sum(error * error for error in errors) / total if total else 0.0
    return {"mae": round(mae, 3), "rmse": round(rmse, 3), "r2": round(r2, 4)}
