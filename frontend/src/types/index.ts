export type RecordItem = { id:number; billing_month:string; previous_reading:number; current_reading:number; units_consumed:number; rate_per_unit:number; fixed_charges:number; additional_charges:number; bill_amount:number; created_at?:string }
export type Settings = { electricity_rate:number; fixed_charges:number; currency:string; theme:'light'|'dark' }
export type RecordInput = Omit<RecordItem,'id'|'units_consumed'|'bill_amount'|'created_at'>
