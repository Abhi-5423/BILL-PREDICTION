from statistics import mean

def calculate(previous_reading: float, current_reading: float, rate_per_unit: float, fixed_charges: float, additional_charges: float = 0):
    units = current_reading - previous_reading
    return {"units_consumed": round(units, 2), "bill_amount": round(units * rate_per_unit + fixed_charges + additional_charges, 2)}

def forecast(records: list, rate: float, fixed: float):
    # Baseline forecast: arithmetic mean of the most recent three monthly values.
    if len(records) < 3:
        return {"available": False, "records_required": 3, "records_available": len(records), "method": "Three-month moving average"}
    units = round(mean(r.units_consumed for r in records[:3]), 2)
    return {"available": True, "estimated_units": units, "estimated_bill": round(units * rate + fixed, 2), "method": "Three-month moving average", "records_used": min(3, len(records))}
