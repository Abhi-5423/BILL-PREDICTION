import csv
import io
import logging
from statistics import mean

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import GasModelEvaluation, GasRecord
from ..schemas.schemas import GasImport, GasRecordInput, LpgExpenseInput, PngBillInput
from ..services.gas import calculate_lpg, calculate_png, evaluate_gas_series, forecast_gas_series

router = APIRouter(prefix="/api/gas", tags=["Gas prediction"])
logger = logging.getLogger("bill_prediction.gas")


def build_record(data: GasRecordInput) -> dict:
    values = data.model_dump()
    if data.gas_type == "png":
        bill = calculate_png(
            data.previous_reading, data.current_reading, data.rate_per_scm,
            data.fixed_charges, data.additional_charges, data.taxes, data.correction_factor or 1,
        )
        values.update(consumption_scm=bill["consumption_scm"], bill_amount=bill["bill_amount"])
    else:
        bill = calculate_lpg(
            data.cylinders_purchased, data.price_per_cylinder, data.delivery_charges,
            data.subsidy, data.other_charges,
        )
        values.update(bill_amount=bill["expense_amount"])
    return values


@router.post("/calculate/png")
def png_calculate(data: PngBillInput):
    try:
        return calculate_png(**data.model_dump())
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.post("/calculate/lpg")
def lpg_calculate(data: LpgExpenseInput):
    try:
        return calculate_lpg(**data.model_dump())
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.get("/records")
def list_gas_records(
    gas_type: str | None = Query(default=None, pattern=r"^(png|lpg)$"),
    search: str | None = Query(default=None, max_length=120),
    db: Session = Depends(get_db),
):
    stmt = select(GasRecord).order_by(GasRecord.billing_month.desc(), GasRecord.gas_type)
    if gas_type:
        stmt = stmt.where(GasRecord.gas_type == gas_type)
    if search:
        stmt = stmt.where((GasRecord.billing_month.contains(search)) | (GasRecord.provider.contains(search)))
    return db.scalars(stmt).all()


@router.post("/records", status_code=201)
def create_gas_record(data: GasRecordInput, db: Session = Depends(get_db)):
    row = GasRecord(**build_record(data))
    db.add(row)
    try:
        db.commit()
        db.refresh(row)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, f"A {data.gas_type.upper()} record already exists for {data.billing_month}.")
    logger.info("Created %s gas record for %s", data.gas_type, data.billing_month)
    return row


@router.put("/records/{record_id}")
def update_gas_record(record_id: int, data: GasRecordInput, db: Session = Depends(get_db)):
    row = db.get(GasRecord, record_id)
    if not row:
        raise HTTPException(404, "Gas record not found.")
    for key, value in build_record(data).items():
        setattr(row, key, value)
    try:
        db.commit()
        db.refresh(row)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, f"A {data.gas_type.upper()} record already exists for {data.billing_month}.")
    logger.info("Updated gas record %s", record_id)
    return row


@router.delete("/records/{record_id}", status_code=204)
def delete_gas_record(record_id: int, db: Session = Depends(get_db)):
    row = db.get(GasRecord, record_id)
    if not row:
        raise HTTPException(404, "Gas record not found.")
    db.delete(row)
    db.commit()
    logger.info("Deleted gas record %s", record_id)


def chronological_series(db: Session, gas_type: str):
    rows = db.scalars(
        select(GasRecord).where(GasRecord.gas_type == gas_type).order_by(GasRecord.billing_month)
    ).all()
    if gas_type == "png":
        values = [row.consumption_scm or 0 for row in rows]
        series_name = "PNG corrected SCM consumption"
    else:
        values = [row.cylinders_purchased or 0 for row in rows]
        series_name = "LPG cylinders purchased (not actual consumption)"
    return rows, values, series_name


def contiguous_monthly_tail(rows: list[GasRecord]) -> list[GasRecord]:
    """Use the latest uninterrupted monthly run so gaps are not treated as adjacent months."""
    if not rows:
        return []
    tail = [rows[-1]]
    for row in reversed(rows[:-1]):
        current = tail[0].billing_month
        previous_index = int(current[:4]) * 12 + int(current[5:7]) - 1
        row_index = int(row.billing_month[:4]) * 12 + int(row.billing_month[5:7]) - 1
        if row_index != previous_index - 1:
            break
        tail.insert(0, row)
    return tail


@router.get("/predict")
def predict_gas(
    gas_type: str = Query(pattern=r"^(png|lpg)$"),
    model: str = Query(default="moving_average", pattern=r"^(moving_average|linear_regression|random_forest)$"),
    db: Session = Depends(get_db),
):
    all_rows, _, series_name = chronological_series(db, gas_type)
    rows = contiguous_monthly_tail(all_rows)
    values = [row.consumption_scm or 0 for row in rows] if gas_type == "png" else [row.cylinders_purchased or 0 for row in rows]
    try:
        result = forecast_gas_series(values, model)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    result.update(gas_type=gas_type, series_name=series_name, total_records=len(all_rows), continuous_records=len(rows))
    if not result["available"]:
        result.update(latest_bill=None, predicted_next_bill=None, percent_change=None, annual_expense_estimate=None)
        return result

    recent = rows[-min(len(rows), 3):]
    forecasts = result["forecasts"]
    if gas_type == "png":
        avg_rate = mean(row.rate_per_scm or 0 for row in recent)
        avg_fixed = mean(row.fixed_charges for row in recent)
        avg_additional = mean(row.additional_charges for row in recent)
        avg_taxes = mean(row.taxes for row in recent)
        for forecast in forecasts:
            forecast["estimated_bill"] = round(forecast["next_value"] * avg_rate + avg_fixed + avg_additional + avg_taxes, 2)
        selected = next(row for row in forecasts if row["model_name"] == model)
        latest_bill = rows[-1].bill_amount if rows else None
        predicted_bill = selected["estimated_bill"]
        result.update(
            estimated_next_consumption_scm=selected["next_value"],
            predicted_next_bill=predicted_bill,
            latest_bill=latest_bill,
            percent_change=round((predicted_bill / latest_bill - 1) * 100, 2) if latest_bill else None,
            annual_expense_estimate=None,
            forecast_note="PNG billed SCM forecast uses only PNG meter history. Forecast bill applies the mean entered rate and charges from up to three recent records.",
        )
    else:
        price_per_cylinder = mean(row.price_per_cylinder or 0 for row in recent)
        delivery = mean(row.delivery_charges for row in recent)
        subsidy = mean(row.subsidy for row in recent)
        other = mean(row.other_charges for row in recent)
        for forecast in forecasts:
            gross = forecast["next_value"] * price_per_cylinder + delivery + other
            forecast["estimated_bill"] = round(max(0, gross - min(subsidy, gross)), 2)
        selected = next(row for row in forecasts if row["model_name"] == model)
        latest_bill = rows[-1].bill_amount if rows else None
        predicted_bill = selected["estimated_bill"]
        annual_base = mean(row.bill_amount for row in rows[-12:]) if rows else None
        result.update(
            estimated_next_cylinders=selected["next_value"],
            estimated_cylinder_capacity_kg=rows[-1].cylinder_capacity_kg if rows else None,
            predicted_next_bill=predicted_bill,
            latest_bill=latest_bill,
            percent_change=round((predicted_bill / latest_bill - 1) * 100, 2) if latest_bill else None,
            annual_expense_estimate=round(annual_base * 12, 2) if annual_base is not None else None,
            forecast_note="LPG forecast estimates monthly cylinder purchases and expense from LPG purchase records. Purchased cylinders are not assumed consumed in the purchase month.",
        )
    return result


@router.post("/evaluate")
def evaluate_gas_models(
    gas_type: str = Query(pattern=r"^(png|lpg)$"),
    db: Session = Depends(get_db),
):
    all_rows, _, series_name = chronological_series(db, gas_type)
    rows = contiguous_monthly_tail(all_rows)
    values = [row.consumption_scm or 0 for row in rows] if gas_type == "png" else [row.cylinders_purchased or 0 for row in rows]
    try:
        evaluated = evaluate_gas_series(values)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    for item in evaluated:
        db.add(GasModelEvaluation(
            gas_type=gas_type, series_name=series_name, model_name=item["model_name"],
            sample_count=item["sample_count"], train_count=item["train_count"], test_count=item["test_count"],
            mae=item["mae"], rmse=item["rmse"], r2=item["r2"],
        ))
    db.commit()
    return {"gas_type": gas_type, "series_name": series_name, "method": "Chronological holdout on this gas type only", "models": evaluated}


@router.get("/evaluations")
def gas_model_evaluations(
    gas_type: str = Query(pattern=r"^(png|lpg)$"),
    db: Session = Depends(get_db),
):
    rows = db.scalars(
        select(GasModelEvaluation).where(GasModelEvaluation.gas_type == gas_type)
        .order_by(GasModelEvaluation.evaluated_at.desc()).limit(20)
    ).all()
    return rows


@router.get("/template.csv")
def gas_csv_template(gas_type: str = Query(pattern=r"^(png|lpg)$")):
    output = io.StringIO()
    writer = csv.writer(output)
    if gas_type == "png":
        writer.writerow(["billing_month", "provider", "previous_reading", "current_reading", "rate_per_scm", "correction_factor", "fixed_charges", "additional_charges", "taxes"])
    else:
        writer.writerow(["billing_month", "provider", "cylinder_capacity_kg", "cylinders_purchased", "price_per_cylinder", "delivery_charges", "subsidy", "other_charges"])
    filename = f"{gas_type}-history-template.csv"
    return Response(output.getvalue(), media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.post("/import")
def import_gas_history(data: GasImport, db: Session = Depends(get_db)):
    reader = csv.DictReader(io.StringIO(data.csv_text))
    headers = {header.strip().lower(): header for header in (reader.fieldnames or [])}
    if "billing_month" not in headers:
        raise HTTPException(422, "CSV needs a billing_month column.")
    added = 0
    try:
        for line, raw in enumerate(reader, start=2):
            month = (raw.get(headers["billing_month"]) or "").strip()[:7]
            existing = db.scalar(select(GasRecord).where(GasRecord.gas_type == data.gas_type, GasRecord.billing_month == month))
            if existing:
                continue
            def number(name: str, default=None):
                header = headers.get(name)
                value = (raw.get(header) or "").strip() if header else ""
                return default if value == "" else float(value)
            payload = {"gas_type": data.gas_type, "billing_month": month, "provider": ((raw.get(headers["provider"]) if "provider" in headers else "") or "CSV import").strip()}
            if data.gas_type == "png":
                payload.update(previous_reading=number("previous_reading"), current_reading=number("current_reading"), rate_per_scm=number("rate_per_scm"), correction_factor=number("correction_factor", 1), fixed_charges=number("fixed_charges", 0), additional_charges=number("additional_charges", 0), taxes=number("taxes", 0))
            else:
                payload.update(cylinder_capacity_kg=number("cylinder_capacity_kg"), cylinders_purchased=number("cylinders_purchased"), price_per_cylinder=number("price_per_cylinder"), delivery_charges=number("delivery_charges", 0), subsidy=number("subsidy", 0), other_charges=number("other_charges", 0))
            validated = GasRecordInput.model_validate(payload)
            db.add(GasRecord(**build_record(validated)))
            added += 1
        if added == 0:
            raise HTTPException(409, "No new gas records were imported; matching gas type and months already exist.")
        db.commit()
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(422, f"Invalid CSV row or value: {exc}")
    logger.info("Imported %s %s gas records", added, data.gas_type.upper())
    return {"gas_type": data.gas_type, "rows_imported": added}
