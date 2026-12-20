from math import sqrt

def appliance_usage(watts: float, hours_per_day: float, days_per_month: int, rate: float):
    units=watts*hours_per_day*days_per_month/1000
    return {"monthly_kwh":round(units,2),"monthly_cost":round(units*rate,2)}

def detect_anomaly(values: list[float]):
    if len(values)<5: return {"available":False,"records_required":5,"records_available":len(values),"alerts":[]}
    baseline=values[1:7]; avg=sum(baseline)/len(baseline); variance=sum((v-avg)**2 for v in baseline)/len(baseline); sd=sqrt(variance)
    latest=values[0]; score=0 if sd==0 and latest==avg else (999 if sd==0 else (latest-avg)/sd)
    return {"available":True,"baseline_units":round(avg,2),"latest_units":latest,"z_score":round(score,2),"unusual":score>=2.5,"method":"One-sided 2.5 standard-deviation comparison","alerts":[{"severity":"warning","message":f"Latest use ({latest:g} kWh) is unusually high compared with the recent baseline ({avg:.1f} kWh)."}] if score>=2.5 else []}

def simulate_savings(appliances: list[dict], reductions: dict[str,float], rate: float):
    base=sum(a["watts"]*a["hours_per_day"]*a["days_per_month"]/1000 for a in appliances)
    saved=0
    for a in appliances:
        cut=max(0,min(100,float(reductions.get(a["name"],0))))/100
        saved+=a["watts"]*a["hours_per_day"]*a["days_per_month"]/1000*cut
    return {"baseline_kwh":round(base,2),"estimated_savings_kwh":round(saved,2),"estimated_savings_amount":round(saved*rate,2),"projected_kwh":round(base-saved,2)}

def recommendations(latest: float | None, baseline: float | None, budget: float | None, bill: float | None):
    tips=[]
    if latest is not None and baseline and latest>baseline*1.15: tips.append({"title":"Check the recent increase","body":"Usage is more than 15% above your recent average. Review appliance run time and meter readings."})
    if budget and bill is not None and bill>=budget*.8: tips.append({"title":"Budget watch","body":"Your latest estimated bill is at least 80% of the monthly budget you set."})
    if not tips: tips.append({"title":"Keep tracking","body":"Add monthly readings and appliance usage to make these suggestions more specific."})
    return tips
