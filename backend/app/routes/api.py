import logging
import csv, io, json
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import ApplianceEntry, Budget, ConsumptionRecord, ImportedUsage, LocalUser, ModelEvaluation, Settings, TariffProfile
from ..schemas.schemas import ApplianceInput, BudgetInput, CalculatorInput, DatasetImport, PasswordInput, RecordInput, RecordOut, SavingsInput, SettingsInput, TariffInput
from ..services.billing import calculate, forecast
from ..services.energy import appliance_usage, detect_anomaly, recommendations, simulate_savings
from ..services.ml import evaluate_models
from ..services.security import issue_token, password_hash

router = APIRouter(prefix="/api")
logger = logging.getLogger("bill_prediction")

def get_settings(db: Session):
    settings = db.get(Settings, 1)
    if not settings:
        settings = Settings(id=1); db.add(settings); db.commit(); db.refresh(settings)
    return settings

@router.get("/health")
def health(): return {"status": "ok", "service": "bill-prediction-api"}

@router.get("/auth/status")
def auth_status(db: Session = Depends(get_db)):
    return {"enabled":db.get(LocalUser,1) is not None}

@router.post("/auth/setup")
def auth_setup(data: PasswordInput,db: Session = Depends(get_db)):
    if db.get(LocalUser,1): raise HTTPException(409,"Local password is already configured.")
    salt,digest=password_hash(data.password); db.add(LocalUser(id=1,salt=salt,password_hash=digest)); db.commit()
    token,expiry=issue_token(); return {"enabled":True,"access_token":token,"expires_at":expiry}

@router.post("/auth/login")
def auth_login(data: PasswordInput,db: Session = Depends(get_db)):
    user=db.get(LocalUser,1)
    if not user: raise HTTPException(404,"No local password is configured.")
    _,digest=password_hash(data.password,user.salt)
    import hmac
    if not hmac.compare_digest(digest,user.password_hash): raise HTTPException(401,"Incorrect password.")
    token,expiry=issue_token(); return {"enabled":True,"access_token":token,"expires_at":expiry}

@router.get("/consumption", response_model=list[RecordOut])
def list_consumption(search: str | None = Query(default=None, max_length=7), db: Session = Depends(get_db)):
    stmt = select(ConsumptionRecord).order_by(ConsumptionRecord.billing_month.desc())
    if search: stmt = stmt.where(ConsumptionRecord.billing_month.contains(search))
    return db.scalars(stmt).all()

@router.post("/consumption", response_model=RecordOut, status_code=201)
def add_consumption(data: RecordInput, db: Session = Depends(get_db)):
    values = data.model_dump(); values.update(calculate(data.previous_reading, data.current_reading, data.rate_per_unit, data.fixed_charges, data.additional_charges))
    row = ConsumptionRecord(**values); db.add(row)
    try: db.commit(); db.refresh(row)
    except IntegrityError:
        db.rollback(); raise HTTPException(409, "A record already exists for this billing month.")
    logger.info("Created consumption record for %s", row.billing_month); return row

@router.put("/consumption/{record_id}", response_model=RecordOut)
def update_consumption(record_id: int, data: RecordInput, db: Session = Depends(get_db)):
    row = db.get(ConsumptionRecord, record_id)
    if not row: raise HTTPException(404, "Consumption record not found.")
    values = data.model_dump(); values.update(calculate(data.previous_reading, data.current_reading, data.rate_per_unit, data.fixed_charges, data.additional_charges))
    for key, value in values.items(): setattr(row, key, value)
    try: db.commit(); db.refresh(row)
    except IntegrityError: db.rollback(); raise HTTPException(409, "A record already exists for this billing month.")
    logger.info("Updated consumption record %s", record_id); return row

@router.delete("/consumption/{record_id}", status_code=204)
def delete_consumption(record_id: int, db: Session = Depends(get_db)):
    row = db.get(ConsumptionRecord, record_id)
    if not row: raise HTTPException(404, "Consumption record not found.")
    db.delete(row); db.commit(); logger.info("Deleted consumption record %s", record_id)

@router.post("/bill/calculate")
def calculate_bill(data: CalculatorInput): return {**calculate(**data.model_dump()), "method": "Configurable flat-rate estimate"}

@router.post("/bill/predict")
def predict_bill(db: Session = Depends(get_db)):
    settings = get_settings(db); rows = db.scalars(select(ConsumptionRecord).order_by(ConsumptionRecord.billing_month.desc())).all()
    result = forecast(rows, settings.electricity_rate, settings.fixed_charges); result["currency"] = settings.currency
    return result

@router.get("/settings")
def read_settings(db: Session = Depends(get_db)):
    s = get_settings(db); return {"electricity_rate": s.electricity_rate, "fixed_charges": s.fixed_charges, "currency": s.currency, "theme": s.theme}

@router.put("/settings")
def update_settings(data: SettingsInput, db: Session = Depends(get_db)):
    s = get_settings(db)
    for key, value in data.model_dump().items(): setattr(s, key, value)
    db.commit(); db.refresh(s); logger.info("Updated application settings")
    return {"electricity_rate": s.electricity_rate, "fixed_charges": s.fixed_charges, "currency": s.currency, "theme": s.theme}

@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db)):
    rows = db.scalars(select(ConsumptionRecord).order_by(ConsumptionRecord.billing_month.desc())).all()
    s = get_settings(db); predicted = forecast(rows, s.electricity_rate, s.fixed_charges)
    return {"records": rows[:6], "latest": rows[0] if rows else None, "previous": rows[1] if len(rows) > 1 else None, "prediction": predicted, "record_count": len(rows), "currency": s.currency}

@router.post("/datasets/import")
def import_dataset(data: DatasetImport, db: Session = Depends(get_db)):
    reader=csv.DictReader(io.StringIO(data.csv_text)); headers={h.strip().lower():h for h in (reader.fieldnames or [])}
    month_col=next((headers[k] for k in ("billing_month","month","date") if k in headers),None)
    units_col=next((headers[k] for k in ("units_consumed","consumption_kwh","kwh","consumption") if k in headers),None)
    if not month_col or not units_col: raise HTTPException(422,"CSV needs a month/date column and a units_consumed/consumption_kwh column.")
    added=0
    try:
        for line,row in enumerate(reader,start=2):
            month=(row.get(month_col) or "").strip()[:7]; units=float((row.get(units_col) or "").strip())
            if len(month)!=7 or month[4]!="-" or not month[:4].isdigit() or not 1<=int(month[5:])<=12 or units<0: raise ValueError(f"Invalid month or units on CSV row {line}.")
            exists=db.scalar(select(ImportedUsage).where(ImportedUsage.source_name==data.source_name,ImportedUsage.billing_month==month))
            if exists: continue
            db.add(ImportedUsage(source_name=data.source_name,source_url=data.source_url,billing_month=month,units_consumed=units)); added+=1
        if added==0: raise HTTPException(409,"No new rows to import; this source already has these months.")
        db.commit()
    except HTTPException: db.rollback(); raise
    except Exception as exc: db.rollback(); raise HTTPException(422,str(exc))
    return {"source_name":data.source_name,"rows_imported":added,"source_url":data.source_url}

@router.get("/datasets")
def list_datasets(db: Session = Depends(get_db)):
    rows=db.scalars(select(ImportedUsage)).all(); grouped={}
    for r in rows:
        item=grouped.setdefault(r.source_name,{"source_name":r.source_name,"source_url":r.source_url,"rows":0,"first_month":r.billing_month,"last_month":r.billing_month})
        item["rows"]+=1; item["first_month"]=min(item["first_month"],r.billing_month); item["last_month"]=max(item["last_month"],r.billing_month)
    return list(grouped.values())

@router.delete("/datasets/{source_name}",status_code=204)
def delete_dataset(source_name:str,db: Session = Depends(get_db)):
    rows=db.scalars(select(ImportedUsage).where(ImportedUsage.source_name==source_name)).all()
    if not rows: raise HTTPException(404,"Imported dataset not found.")
    for row in rows: db.delete(row)
    db.commit()

def training_values(db: Session):
    values={r.billing_month:r.units_consumed for r in db.scalars(select(ConsumptionRecord)).all()}
    for r in db.scalars(select(ImportedUsage)).all(): values.setdefault(r.billing_month,r.units_consumed)
    return [values[k] for k in sorted(values)]

@router.post("/ml/train")
def train_models(db: Session = Depends(get_db)):
    try: evaluated=evaluate_models(training_values(db))
    except ValueError as exc: raise HTTPException(422,str(exc))
    for result in evaluated:
        db.add(ModelEvaluation(model_name=result["model_name"],sample_count=result["sample_count"],train_count=result["train_count"],test_count=result["test_count"],mae=result["mae"],rmse=result["rmse"],r2=result["r2"]))
    db.commit(); return {"method":"chronological holdout evaluation","models":evaluated,"note":"Forecasts are experimental and depend on the quality and representativeness of imported or saved data."}

@router.get("/ml/evaluations")
def ml_evaluations(db: Session = Depends(get_db)):
    rows=db.scalars(select(ModelEvaluation).order_by(ModelEvaluation.trained_at.desc()).limit(20)).all()
    return [{"id":r.id,"model_name":r.model_name,"sample_count":r.sample_count,"train_count":r.train_count,"test_count":r.test_count,"mae":r.mae,"rmse":r.rmse,"r2":r.r2,"trained_at":r.trained_at} for r in rows]

@router.get("/ml/forecast")
def ml_forecast(model: str = Query(default="linear_regression",pattern=r"^(linear_regression|random_forest)$"),db: Session = Depends(get_db)):
    try: models=evaluate_models(training_values(db))
    except ValueError as exc: raise HTTPException(422,str(exc))
    result=next(m for m in models if m["model_name"]==model); settings=get_settings(db)
    return {"model_name":model,"estimated_units":result["next_units"],"estimated_bill":round(result["next_units"]*settings.electricity_rate+settings.fixed_charges,2),"currency":settings.currency,"training_samples":result["sample_count"],"limitation":"Experimental supervised forecast; it is only as representative as the supplied history."}

@router.get("/appliances")
def list_appliances(db: Session = Depends(get_db)):
    return db.scalars(select(ApplianceEntry).order_by(ApplianceEntry.name)).all()

@router.post("/appliances",status_code=201)
def add_appliance(data: ApplianceInput,db: Session = Depends(get_db)):
    rate=get_settings(db).electricity_rate; usage=appliance_usage(data.watts,data.hours_per_day,data.days_per_month,rate)
    row=ApplianceEntry(**data.model_dump(),**usage); db.add(row); db.commit(); db.refresh(row); return row

@router.delete("/appliances/{entry_id}",status_code=204)
def delete_appliance(entry_id:int,db: Session = Depends(get_db)):
    row=db.get(ApplianceEntry,entry_id)
    if not row: raise HTTPException(404,"Appliance entry not found.")
    db.delete(row); db.commit()

@router.post("/energy/simulate")
def energy_simulate(data: SavingsInput,db: Session = Depends(get_db)):
    appliances=db.scalars(select(ApplianceEntry)).all()
    return simulate_savings([{"name":a.name,"watts":a.watts,"hours_per_day":a.hours_per_day,"days_per_month":a.days_per_month} for a in appliances],data.reductions,get_settings(db).electricity_rate)

@router.get("/budget")
def get_budget(db: Session = Depends(get_db)):
    budget=db.get(Budget,1)
    return {"monthly_limit":budget.monthly_limit if budget else 3000}

@router.put("/budget")
def put_budget(data: BudgetInput,db: Session = Depends(get_db)):
    budget=db.get(Budget,1) or Budget(id=1); budget.monthly_limit=data.monthly_limit; db.add(budget); db.commit(); return {"monthly_limit":budget.monthly_limit}

@router.get("/analytics")
def analytics(db: Session = Depends(get_db)):
    rows=db.scalars(select(ConsumptionRecord).order_by(ConsumptionRecord.billing_month.desc())).all(); values=[r.units_consumed for r in rows]
    anomaly=detect_anomaly(values); budget=db.get(Budget,1); latest_bill=rows[0].bill_amount if rows else None
    return {"anomaly":anomaly,"recommendations":recommendations(values[0] if values else None,sum(values[1:7])/len(values[1:7]) if len(values)>1 else None,budget.monthly_limit if budget else None,latest_bill),"records_analyzed":len(rows)}

@router.get("/tariffs")
def list_tariffs(db: Session = Depends(get_db)):
    rows=db.scalars(select(TariffProfile).order_by(TariffProfile.state,TariffProfile.utility_name)).all()
    return [{"id":r.id,"state":r.state,"utility_name":r.utility_name,"category":r.category,"effective_from":r.effective_from,"slabs":json.loads(r.slabs_json),"fixed_charge":r.fixed_charge,"source_url":r.source_url} for r in rows]

@router.post("/tariffs",status_code=201)
def save_tariff(data: TariffInput,db: Session = Depends(get_db)):
    slabs=[]; previous=0
    for index,slab in enumerate(data.slabs):
        limit=slab.get("up_to_units"); rate=slab.get("rate")
        if not isinstance(rate,(int,float)) or rate<0 or (limit is not None and (not isinstance(limit,(int,float)) or limit<=previous)): raise HTTPException(422,"Tariff slabs require ascending positive limits and nonnegative unit rates.")
        if limit is None and index!=len(data.slabs)-1: raise HTTPException(422,"Only the final tariff slab can have a null limit.")
        slabs.append({"up_to_units":limit,"rate":float(rate)}); previous=limit if limit is not None else previous
    if slabs[-1]["up_to_units"] is not None: raise HTTPException(422,"The final tariff slab must have a null up_to_units limit.")
    row=TariffProfile(state=data.state,utility_name=data.utility_name,category=data.category,effective_from=data.effective_from,slabs_json=json.dumps(slabs),fixed_charge=data.fixed_charge,source_url=data.source_url)
    db.add(row); db.commit(); db.refresh(row); return {"id":row.id,"state":row.state,"utility_name":row.utility_name,"category":row.category,"effective_from":row.effective_from,"slabs":slabs,"fixed_charge":row.fixed_charge,"source_url":row.source_url,"configured_by_user":True}

@router.post("/tariffs/{tariff_id}/calculate")
def tariff_calculate(tariff_id:int,units:float=Query(ge=0),db: Session = Depends(get_db)):
    row=db.get(TariffProfile,tariff_id)
    if not row: raise HTTPException(404,"Tariff profile not found.")
    remaining=units; lower=0; charge=0
    for slab in json.loads(row.slabs_json):
        limit=slab["up_to_units"]; block=remaining if limit is None else min(remaining,limit-lower); charge+=block*slab["rate"]; remaining-=block
        if limit is not None: lower=limit
        if remaining<=0: break
    return {"units":units,"energy_charge":round(charge,2),"fixed_charge":row.fixed_charge,"estimated_bill":round(charge+row.fixed_charge,2),"state":row.state,"utility_name":row.utility_name,"category":row.category,"effective_from":row.effective_from,"configured_by_user":True,"warning":"Verify this user-configured schedule with the utility before relying on it."}

@router.get("/reports/usage.csv")
def usage_csv(db: Session = Depends(get_db)):
    output=io.StringIO(); writer=csv.writer(output); writer.writerow(["billing_month","units_kwh","bill_amount"])
    for r in db.scalars(select(ConsumptionRecord).order_by(ConsumptionRecord.billing_month)).all(): writer.writerow([r.billing_month,r.units_consumed,r.bill_amount])
    return Response(output.getvalue(),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=bill-prediction-report.csv"})

@router.get("/backup")
def create_backup(db: Session = Depends(get_db)):
    return {"version":1,"records":[RecordOut.model_validate(r).model_dump(mode="json") for r in db.scalars(select(ConsumptionRecord)).all()],"imported_usage":[{"source_name":r.source_name,"source_url":r.source_url,"billing_month":r.billing_month,"units_consumed":r.units_consumed} for r in db.scalars(select(ImportedUsage)).all()],"settings":read_settings(db),"budget":get_budget(db),"created_at":__import__('datetime').datetime.now().isoformat()}

@router.post("/backup/restore")
def restore_backup(payload:dict,db: Session = Depends(get_db)):
    if payload.get("version")!=1 or not isinstance(payload.get("records"),list): raise HTTPException(422,"Unsupported or invalid backup format.")
    try:
        for item in payload["records"]:
            item=dict(item); item.pop("id",None); item.pop("created_at",None); validated=RecordInput.model_validate(item); fields=validated.model_dump(); fields.update(calculate(validated.previous_reading,validated.current_reading,validated.rate_per_unit,validated.fixed_charges,validated.additional_charges)); row=db.scalar(select(ConsumptionRecord).where(ConsumptionRecord.billing_month==validated.billing_month))
            if row:
                for key,value in fields.items(): setattr(row,key,value)
            else: db.add(ConsumptionRecord(**fields))
        for item in payload.get("imported_usage",[]):
            exists=db.scalar(select(ImportedUsage).where(ImportedUsage.source_name==item["source_name"],ImportedUsage.billing_month==item["billing_month"]))
            if not exists: db.add(ImportedUsage(**item))
        if isinstance(payload.get("settings"),dict):
            settings=db.get(Settings,1) or Settings(id=1)
            for key,value in SettingsInput.model_validate(payload["settings"]).model_dump().items(): setattr(settings,key,value)
            db.add(settings)
        if isinstance(payload.get("budget"),dict):
            data=BudgetInput.model_validate(payload["budget"]); budget=db.get(Budget,1) or Budget(id=1); budget.monthly_limit=data.monthly_limit; db.add(budget)
        db.commit(); return {"restored_records":len(payload["records"]),"restored_datasets":len(payload.get("imported_usage",[]))}
    except Exception as exc: db.rollback(); raise HTTPException(422,f"Backup restore failed: {exc}")
