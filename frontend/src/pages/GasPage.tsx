import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Download, Flame, Pencil, Plus, RotateCcw, Search, Trash2, Upload, WandSparkles } from 'lucide-react'
import { api } from '../services/api'

type GasType = 'png' | 'lpg'
type GasRecord = {
  id: number; gas_type: GasType; provider: string; billing_month: string; bill_amount: number
  previous_reading?: number | null; current_reading?: number | null; consumption_scm?: number | null
  correction_factor?: number | null; rate_per_scm?: number | null; fixed_charges: number; additional_charges: number; taxes: number
  cylinder_capacity_kg?: number | null; cylinders_purchased?: number | null; price_per_cylinder?: number | null
  delivery_charges: number; subsidy: number; other_charges: number
}

const thisMonth = () => new Date().toISOString().slice(0, 7)
const amount = (value?: number | null, currency = 'INR') => value == null ? '—' : new Intl.NumberFormat('en-IN', { style: 'currency', currency, maximumFractionDigits: 2 }).format(value)
const monthName = (month: string) => new Date(`${month}-02`).toLocaleDateString('en-IN', { month: 'short', year: '2-digit' })
const emptyPng = () => ({ previous_reading: '', current_reading: '', rate_per_scm: '', correction_factor: '1', fixed_charges: '0', additional_charges: '0', taxes: '0' })
const emptyLpg = () => ({ cylinder_capacity_kg: '14.2', custom_capacity: '', cylinders_purchased: '1', price_per_cylinder: '', delivery_charges: '0', subsidy: '0', other_charges: '0' })

export default function GasPage({ currency = 'INR' }: { currency?: string }) {
  const [gasType, setGasType] = useState<GasType>('png')
  const [records, setRecords] = useState<GasRecord[]>([])
  const [prediction, setPrediction] = useState<any>(null)
  const [selectedModel, setSelectedModel] = useState('moving_average')
  const [provider, setProvider] = useState('')
  const [billingMonth, setBillingMonth] = useState(thisMonth())
  const [png, setPng] = useState(emptyPng())
  const [lpg, setLpg] = useState(emptyLpg())
  const [estimate, setEstimate] = useState<any>(null)
  const [editingId, setEditingId] = useState<number | null>(null)
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [search, setSearch] = useState('')
  const [historyType, setHistoryType] = useState<'all' | GasType>('all')
  const [historyMonth, setHistoryMonth] = useState('')
  const formRef = useRef<HTMLFormElement>(null)

  async function refresh() {
    const rows = await api.gasRecords()
    setRecords(rows)
    try { setPrediction(await api.gasPredict(gasType, selectedModel)) }
    catch (e) {
      if (selectedModel === 'moving_average') throw e
      setSelectedModel('moving_average')
      setPrediction(await api.gasPredict(gasType, 'moving_average'))
    }
  }
  useEffect(() => { setSelectedModel('moving_average') }, [gasType])
  useEffect(() => { refresh().catch(e => setError(e instanceof Error ? e.message : 'Unable to load gas history')) }, [gasType, selectedModel])

  const currentRecords = useMemo(() => records.filter(r => r.gas_type === gasType).sort((a, b) => a.billing_month.localeCompare(b.billing_month)), [records, gasType])
  const chartRows = currentRecords.map(row => ({ ...row, month: monthName(row.billing_month), use: gasType === 'png' ? (row.consumption_scm || 0) : (row.cylinders_purchased || 0) }))
  const historyRows = useMemo(() => records.filter(row => (historyType === 'all' || row.gas_type === historyType) && (!historyMonth || row.billing_month === historyMonth) && (!search || `${row.billing_month} ${row.provider} ${row.gas_type}`.toLowerCase().includes(search.toLowerCase()))).sort((a, b) => b.billing_month.localeCompare(a.billing_month)), [records, historyType, historyMonth, search])
  const latest = currentRecords[currentRecords.length - 1]
  const continuousCount = prediction?.continuous_records ?? currentRecords.length
  const displayCurrentBill = estimate?.bill_amount ?? estimate?.expense_amount ?? latest?.bill_amount
  const forecastValue = gasType === 'png' ? prediction?.estimated_next_consumption_scm : prediction?.estimated_next_cylinders

  function setPngValue(key: keyof ReturnType<typeof emptyPng>, value: string) { setPng(old => ({ ...old, [key]: value })) }
  function setLpgValue(key: keyof ReturnType<typeof emptyLpg>, value: string) { setLpg(old => ({ ...old, [key]: value })) }
  function payload(): any {
    if (gasType === 'png') return {
      gas_type: 'png', provider, billing_month: billingMonth,
      previous_reading: Number(png.previous_reading), current_reading: Number(png.current_reading),
      rate_per_scm: Number(png.rate_per_scm), correction_factor: Number(png.correction_factor),
      fixed_charges: Number(png.fixed_charges), additional_charges: Number(png.additional_charges), taxes: Number(png.taxes),
    }
    return {
      gas_type: 'lpg', provider, billing_month: billingMonth,
      cylinder_capacity_kg: Number(lpg.cylinder_capacity_kg === 'custom' ? lpg.custom_capacity : lpg.cylinder_capacity_kg),
      cylinders_purchased: Number(lpg.cylinders_purchased), price_per_cylinder: Number(lpg.price_per_cylinder),
      delivery_charges: Number(lpg.delivery_charges), subsidy: Number(lpg.subsidy), other_charges: Number(lpg.other_charges),
    }
  }
  async function calculate() {
    if (!formRef.current?.reportValidity()) return
    setError(''); setBusy(true)
    try {
      const result = gasType === 'png' ? await api.gasCalculatePng({ ...payload(), gas_type: undefined, provider: undefined, billing_month: undefined }) : await api.gasCalculateLpg({ ...payload(), gas_type: undefined, provider: undefined, billing_month: undefined })
      setEstimate(gasType === 'png' ? { ...result, bill_amount: result.bill_amount } : { ...result, expense_amount: result.expense_amount })
      setNotice('Estimate calculated from the values you entered.')
    } catch (e) { setError(e instanceof Error ? e.message : 'Please check the entered values.') }
    finally { setBusy(false) }
  }
  async function save(e: FormEvent) {
    e.preventDefault(); setError(''); setBusy(true)
    try {
      const saved = await api.gasSave(payload(), editingId || undefined)
      setEstimate(gasType === 'png' ? { bill_amount: saved.bill_amount, consumption_scm: saved.consumption_scm } : { expense_amount: saved.bill_amount, cylinders_purchased: saved.cylinders_purchased })
      setProvider(''); setBillingMonth(thisMonth()); setPng(emptyPng()); setLpg(emptyLpg()); setEditingId(null)
      await refresh(); setNotice(`${gasType.toUpperCase()} record saved for ${saved.billing_month}.`)
    } catch (e) { setError(e instanceof Error ? e.message : 'Could not save gas record.') }
    finally { setBusy(false) }
  }
  function reset() {
    setProvider(''); setBillingMonth(thisMonth()); setPng(emptyPng()); setLpg(emptyLpg()); setEstimate(null); setEditingId(null); setError(''); setNotice('Form reset.')
  }
  async function predict() {
    setError(''); setBusy(true)
    try { const result = await api.gasPredict(gasType, selectedModel); setPrediction(result); setNotice(result.available ? `${gasType.toUpperCase()} forecast updated.` : result.limitation) }
    catch (e) { setError(e instanceof Error ? e.message : 'Forecast unavailable.') }
    finally { setBusy(false) }
  }
  async function evaluateModels() {
    setError(''); setBusy(true)
    try { const result = await api.gasEvaluate(gasType); await refresh(); setNotice(`${result.models.length} ${gasType.toUpperCase()} models evaluated on a chronological holdout.`) }
    catch (e) { setError(e instanceof Error ? e.message : 'Model evaluation failed.') }
    finally { setBusy(false) }
  }
  function edit(row: GasRecord) {
    setGasType(row.gas_type); setProvider(row.provider); setBillingMonth(row.billing_month); setEditingId(row.id); setEstimate(null)
    if (row.gas_type === 'png') setPng({ previous_reading: String(row.previous_reading ?? ''), current_reading: String(row.current_reading ?? ''), rate_per_scm: String(row.rate_per_scm ?? ''), correction_factor: String(row.correction_factor ?? 1), fixed_charges: String(row.fixed_charges), additional_charges: String(row.additional_charges), taxes: String(row.taxes) })
    else setLpg({ cylinder_capacity_kg: [5, 14.2, 19].includes(row.cylinder_capacity_kg || 0) ? String(row.cylinder_capacity_kg) : 'custom', custom_capacity: String(row.cylinder_capacity_kg ?? ''), cylinders_purchased: String(row.cylinders_purchased ?? 0), price_per_cylinder: String(row.price_per_cylinder ?? ''), delivery_charges: String(row.delivery_charges), subsidy: String(row.subsidy), other_charges: String(row.other_charges) })
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
  async function remove(row: GasRecord) {
    if (!window.confirm(`Delete this ${row.gas_type.toUpperCase()} record for ${row.billing_month}?`)) return
    try { await api.gasDelete(row.id); await refresh(); setNotice('Gas record deleted.') } catch (e) { setError(e instanceof Error ? e.message : 'Could not delete record.') }
  }
  async function downloadTemplate() {
    try { const blob = await api.gasTemplate(gasType); const url = URL.createObjectURL(blob); const link = document.createElement('a'); link.href = url; link.download = `${gasType}-history-template.csv`; link.click(); URL.revokeObjectURL(url) }
    catch (e) { setError(e instanceof Error ? e.message : 'Template download failed.') }
  }
  async function importCsv(file?: File) {
    if (!file) return
    try { const csv_text = await file.text(); const result = await api.gasImport({ gas_type: gasType, csv_text }); await refresh(); setNotice(`${result.rows_imported} ${gasType.toUpperCase()} records imported.`) }
    catch (e) { setError(e instanceof Error ? e.message : 'CSV import failed.') }
  }

  return <div className="gas-page">
    <div className="gas-page-heading"><div className="gas-title-mark"><Flame size={22}/></div><div><span className="gas-eyebrow">HOME ENERGY · GAS</span><h2>Gas bill prediction</h2><p>Keep PNG meter readings and LPG purchases in separate histories.</p></div></div>
    {notice && <div className="gas-notice" role="status">{notice}</div>}{error && <div className="gas-error" role="alert">{error}</div>}
    <div className="gas-tabs" role="tablist" aria-label="Gas type">
      <button type="button" role="tab" aria-selected={gasType === 'png'} className={gasType === 'png' ? 'active' : ''} onClick={() => { setGasType('png'); setEstimate(null); setError('') }}><Flame size={17}/>PNG <small>Piped natural gas</small></button>
      <button type="button" role="tab" aria-selected={gasType === 'lpg'} className={gasType === 'lpg' ? 'active' : ''} onClick={() => { setGasType('lpg'); setEstimate(null); setError('') }}><Flame size={17}/>LPG <small>Cylinder purchases</small></button>
    </div>

    <div className="gas-metrics">
      <article className="gas-metric"><span>{gasType === 'png' ? 'CURRENT CONSUMPTION' : 'CYLINDERS PURCHASED'}</span><b>{estimate?.consumption_scm != null ? `${estimate.consumption_scm} SCM` : latest ? (gasType === 'png' ? `${latest.consumption_scm} SCM` : `${latest.cylinders_purchased} cyl`) : '—'}</b><small>{latest ? monthName(latest.billing_month) : 'Enter and save a month'}</small></article>
      <article className="gas-metric"><span>{gasType === 'png' ? 'CURRENT BILL ESTIMATE' : 'CURRENT MONTHLY EXPENSE'}</span><b>{amount(displayCurrentBill, currency)}</b><small>{estimate ? 'Calculated from this form' : latest ? 'Latest saved record' : 'No gas records yet'}</small></article>
      <article className="gas-metric gas-metric-highlight"><span>{gasType === 'png' ? 'NEXT-MONTH SCM FORECAST' : 'NEXT-MONTH CYLINDER NEED'}</span><b>{forecastValue == null ? '—' : gasType === 'png' ? `${forecastValue} SCM` : `${forecastValue} cyl`}</b><small>{prediction?.available ? prediction.method : 'More monthly history needed'}</small></article>
      <article className="gas-metric"><span>PREDICTED NEXT-MONTH COST</span><b>{amount(prediction?.predicted_next_bill, currency)}</b><small>{prediction?.percent_change != null ? `${prediction.percent_change > 0 ? '+' : ''}${prediction.percent_change}% vs latest` : 'Based on saved gas history'}</small></article>
      {gasType === 'lpg' && <article className="gas-metric gas-annual"><span>ANNUALIZED LPG PURCHASE EXPENSE</span><b>{amount(prediction?.annual_expense_estimate, currency)}</b><small>Recent purchase expense × 12 · not actual consumed gas</small></article>}
    </div>

    <div className="gas-layout"><section className="panel gas-form-panel">
      <div className="gas-section-heading"><div><span className="gas-eyebrow">{editingId ? 'UPDATE RECORD' : 'NEW MONTHLY RECORD'}</span><h3>{gasType === 'png' ? 'PNG bill details' : 'LPG purchase details'}</h3></div><span className="gas-unit-pill">{gasType === 'png' ? 'SCM' : 'CYLINDERS'}</span></div>
      <form ref={formRef} className="gas-form" onSubmit={save}>
        <label>Gas provider<input required maxLength={120} value={provider} onChange={e => setProvider(e.target.value)} placeholder="Enter provider name"/></label>
        <label>Billing period<input required type="month" value={billingMonth} onChange={e => setBillingMonth(e.target.value)}/></label>
        {gasType === 'png' ? <>
          <label>Previous meter reading (SCM)<input required type="number" min="0" step="0.001" value={png.previous_reading} onChange={e => setPngValue('previous_reading', e.target.value)}/></label>
          <label>Current meter reading (SCM)<input required type="number" min="0" step="0.001" value={png.current_reading} onChange={e => setPngValue('current_reading', e.target.value)}/></label>
          <label>Gas rate per SCM<input required type="number" min="0" step="0.01" value={png.rate_per_scm} onChange={e => setPngValue('rate_per_scm', e.target.value)} placeholder="Set your provider's rate"/></label>
          <label>Correction factor<input required type="number" min="0.001" max="10" step="0.001" value={png.correction_factor} onChange={e => setPngValue('correction_factor', e.target.value)}/><small>Use 1 when no correction applies.</small></label>
          <label>Fixed charges<input required type="number" min="0" step="0.01" value={png.fixed_charges} onChange={e => setPngValue('fixed_charges', e.target.value)}/></label>
          <label>Additional charges<input required type="number" min="0" step="0.01" value={png.additional_charges} onChange={e => setPngValue('additional_charges', e.target.value)}/></label>
          <label>Applicable taxes<input required type="number" min="0" step="0.01" value={png.taxes} onChange={e => setPngValue('taxes', e.target.value)}/></label>
        </> : <>
          <label>Cylinder capacity<select value={lpg.cylinder_capacity_kg} onChange={e => setLpgValue('cylinder_capacity_kg', e.target.value)}><option value="5">5 kg</option><option value="14.2">14.2 kg</option><option value="19">19 kg</option><option value="custom">Custom capacity</option></select></label>
          {lpg.cylinder_capacity_kg === 'custom' && <label>Custom capacity (kg)<input required type="number" min="0.1" max="500" step="0.1" value={lpg.custom_capacity} onChange={e => setLpgValue('custom_capacity', e.target.value)}/></label>}
          <label>Number of cylinders purchased<input required type="number" min="0" max="1000" step="0.1" value={lpg.cylinders_purchased} onChange={e => setLpgValue('cylinders_purchased', e.target.value)}/></label>
          <label>Price per cylinder<input required type="number" min="0" step="0.01" value={lpg.price_per_cylinder} onChange={e => setLpgValue('price_per_cylinder', e.target.value)} placeholder="Enter the price paid"/></label>
          <label>Delivery charges<input required type="number" min="0" step="0.01" value={lpg.delivery_charges} onChange={e => setLpgValue('delivery_charges', e.target.value)}/></label>
          <label>Applicable subsidy<input required type="number" min="0" step="0.01" value={lpg.subsidy} onChange={e => setLpgValue('subsidy', e.target.value)}/></label>
          <label>Other charges<input required type="number" min="0" step="0.01" value={lpg.other_charges} onChange={e => setLpgValue('other_charges', e.target.value)}/></label>
          <p className="gas-inline-note">Cylinder purchases are recorded as purchases. The app does not assume all purchased gas was consumed this month.</p>
        </>}
        <div className="gas-form-actions"><button className="gas-button gas-button-primary" type="button" disabled={busy} onClick={calculate}><WandSparkles size={16}/>Calculate estimate</button><button className="gas-button gas-button-secondary" type="button" onClick={reset}><RotateCcw size={15}/>Reset</button><button className="gas-button gas-button-save" type="submit" disabled={busy}><Plus size={16}/>{editingId ? 'Save changes' : 'Save record'}</button></div>
        {estimate && <div className="gas-estimate-result"><span>{gasType === 'png' ? `Estimated gas bill · ${estimate.consumption_scm} SCM` : `Estimated LPG purchase expense · ${lpg.cylinders_purchased} cylinder(s)`}</span><b>{amount(estimate.bill_amount ?? estimate.expense_amount, currency)}</b></div>}
      </form>
    </section><section className="panel gas-forecast-panel">
      <div className="gas-section-heading"><div><span className="gas-eyebrow">SEPARATE GAS HISTORY</span><h3>Forecast & model check</h3></div><div className="gas-forecast-tools"><select aria-label="Forecasting method" value={selectedModel} onChange={e => setSelectedModel(e.target.value)}><option value="moving_average">Moving average</option><option value="linear_regression" disabled={continuousCount < 12}>Linear regression{continuousCount < 12 ? ' · needs 12 months' : ''}</option><option value="random_forest" disabled={continuousCount < 12}>Random forest{continuousCount < 12 ? ' · needs 12 months' : ''}</option></select><button className="gas-button gas-button-secondary" type="button" disabled={busy || continuousCount < 12} onClick={evaluateModels}>Evaluate models</button></div></div>
      <div className="gas-forecast-body">{prediction?.available ? <><div className="gas-forecast-big"><span>{gasType === 'png' ? 'Next-month consumption estimate' : 'Next-month purchase requirement estimate'}</span><b>{forecastValue} {gasType === 'png' ? 'SCM' : 'cylinders'}</b><small>Baseline: three-month moving average. Model inputs contain only {gasType.toUpperCase()} records.</small></div><div className="gas-forecast-cost"><span>Estimated next-month bill</span><b>{amount(prediction.predicted_next_bill, currency)}</b><span>{prediction.percent_change != null ? `${prediction.percent_change > 0 ? '+' : ''}${prediction.percent_change}% from latest saved month` : 'Saved history provides the comparison basis.'}</span></div>{prediction.evaluations?.length > 0 && <div className="gas-model-metrics"><b>Chronological holdout · gas-only data</b>{prediction.evaluations.map((m: any) => <div key={m.model_name}><span>{m.model_name.replace('_', ' ')}</span><span>MAE {m.mae} · RMSE {m.rmse} · R² {m.r2}</span></div>)}</div>}</> : <div className="gas-empty-forecast"><Flame size={23}/><b>Build a little history first</b><span>{prediction?.limitation || `At least 3 ${gasType.toUpperCase()} monthly records are needed for a baseline forecast.`}</span></div>}</div>
      <div className="gas-forecast-footer"><span>{prediction?.limitation || 'Forecasts are estimates from your own monthly history.'}</span><button className="gas-button gas-button-primary" type="button" disabled={busy} onClick={predict}>Predict bill</button></div>
    </section></div>

    <div className="gas-charts"><section className="panel gas-chart-panel"><div className="gas-section-heading"><div><span className="gas-eyebrow">{gasType === 'png' ? 'METER HISTORY' : 'PURCHASE HISTORY'}</span><h3>{gasType === 'png' ? 'Monthly gas consumption' : 'Monthly cylinders purchased'}</h3></div><span className="gas-unit-pill">{gasType === 'png' ? 'SCM' : 'CYLINDERS'}</span></div>{chartRows.length ? <div className="gas-chart"><ResponsiveContainer width="100%" height="100%"><AreaChart data={chartRows}><defs><linearGradient id="gasUseFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#f97316" stopOpacity={.27}/><stop offset="100%" stopColor="#f97316" stopOpacity={0}/></linearGradient></defs><CartesianGrid strokeDasharray="3 5" vertical={false} stroke="var(--grid)"/><XAxis dataKey="month" tickLine={false} axisLine={false} tick={{ fontSize: 11, fill: 'var(--muted)' }}/><YAxis tickLine={false} axisLine={false} tick={{ fontSize: 11, fill: 'var(--muted)' }}/><Tooltip contentStyle={{ background: 'var(--panel)', border: '1px solid var(--border)', borderRadius: 10, color: 'var(--text)' }} formatter={(v: any) => [`${v} ${gasType === 'png' ? 'SCM' : 'cylinders'}`, gasType === 'png' ? 'Corrected consumption' : 'Cylinders purchased']}/><Area type="monotone" dataKey="use" stroke="#f97316" strokeWidth={2.5} fill="url(#gasUseFill)" activeDot={{ r: 5 }}/></AreaChart></ResponsiveContainer></div> : <div className="gas-chart-empty">Gas history will appear here after you save a record.</div>}</section>
      <section className="panel gas-chart-panel"><div className="gas-section-heading"><div><span className="gas-eyebrow">MONTHLY COST COMPARISON</span><h3>{gasType === 'png' ? 'Estimated PNG bills' : 'LPG purchase expenses'}</h3></div><span className="gas-unit-pill">{currency}</span></div>{chartRows.length ? <div className="gas-chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={chartRows}><CartesianGrid strokeDasharray="3 5" vertical={false} stroke="var(--grid)"/><XAxis dataKey="month" tickLine={false} axisLine={false} tick={{ fontSize: 11, fill: 'var(--muted)' }}/><YAxis tickLine={false} axisLine={false} tick={{ fontSize: 11, fill: 'var(--muted)' }} tickFormatter={(v:number) => new Intl.NumberFormat('en-IN', { notation: 'compact' }).format(v)}/><Tooltip contentStyle={{ background: 'var(--panel)', border: '1px solid var(--border)', borderRadius: 10, color: 'var(--text)' }} formatter={(v: any) => [amount(Number(v), currency), 'Gas expense']}/><Bar dataKey="bill_amount" fill="#f97316" radius={[5, 5, 0, 0]} maxBarSize={42} activeBar={{ fill: '#c2410c' }}/></BarChart></ResponsiveContainer></div> : <div className="gas-chart-empty">Monthly expenses will appear here after you save a record.</div>}</section></div>

    <section className="panel gas-history-panel"><div className="gas-section-heading"><div><span className="gas-eyebrow">SAVED LOCALLY</span><h3>Gas history</h3><p>PNG and LPG rows remain separate and keep their own measurement units.</p></div><div className="gas-import-actions"><button className="gas-button gas-button-secondary" type="button" onClick={downloadTemplate}><Download size={15}/>CSV template</button><label className="gas-button gas-button-secondary"><Upload size={15}/>Import CSV<input hidden type="file" accept=".csv,text/csv" onChange={e => { importCsv(e.target.files?.[0]); e.currentTarget.value = '' }}/></label></div></div>
      <div className="gas-history-filters"><label className="gas-search"><Search size={15}/><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search provider or period"/></label><select aria-label="Filter by gas type" value={historyType} onChange={e => setHistoryType(e.target.value as any)}><option value="all">All gas types</option><option value="png">PNG</option><option value="lpg">LPG</option></select><input aria-label="Filter by billing period" type="month" value={historyMonth} onChange={e => setHistoryMonth(e.target.value)}/></div>
      <div className="table-wrap"><table className="gas-table"><thead><tr><th>Period</th><th>Gas type</th><th>Provider</th><th>Consumption / purchase</th><th>Estimated bill</th><th>Actions</th></tr></thead><tbody>{historyRows.map(row => <tr key={row.id}><td>{monthName(row.billing_month)}</td><td><span className={`gas-type-tag ${row.gas_type}`}>{row.gas_type.toUpperCase()}</span></td><td>{row.provider}</td><td>{row.gas_type === 'png' ? `${row.consumption_scm} SCM` : `${row.cylinders_purchased} × ${row.cylinder_capacity_kg} kg`}</td><td><b>{amount(row.bill_amount, currency)}</b></td><td><div className="gas-row-actions"><button type="button" title="Edit record" aria-label="Edit gas record" onClick={() => edit(row)}><Pencil size={15}/></button><button type="button" title="Delete record" aria-label="Delete gas record" onClick={() => remove(row)}><Trash2 size={15}/></button></div></td></tr>)}</tbody></table>{historyRows.length === 0 && <div className="gas-chart-empty">No gas records match these filters.</div>}</div>
    </section>
    <p className="gas-disclaimer">Rates, correction factors, charges, taxes, and subsidy are user-entered. PNG estimates are not provider tariffs. LPG forecasts estimate purchases and expenses, not gas actually consumed.</p>
  </div>
}
