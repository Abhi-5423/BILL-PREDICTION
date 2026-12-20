import re
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

class RecordInput(BaseModel):
    billing_month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    previous_reading: float = Field(ge=0)
    current_reading: float = Field(ge=0)
    rate_per_unit: float = Field(ge=0)
    fixed_charges: float = Field(ge=0)
    additional_charges: float = Field(default=0, ge=0)
    @model_validator(mode="after")
    def readings_ordered(self):
        if self.current_reading < self.previous_reading:
            raise ValueError("Current meter reading must be at least the previous reading.")
        return self

class RecordOut(RecordInput):
    model_config = ConfigDict(from_attributes=True)
    id: int
    units_consumed: float
    bill_amount: float
    created_at: datetime | None = None

class CalculatorInput(BaseModel):
    previous_reading: float = Field(ge=0)
    current_reading: float = Field(ge=0)
    rate_per_unit: float = Field(ge=0)
    fixed_charges: float = Field(ge=0)
    additional_charges: float = Field(default=0, ge=0)
    @model_validator(mode="after")
    def readings_ordered(self):
        if self.current_reading < self.previous_reading:
            raise ValueError("Current meter reading must be at least the previous reading.")
        return self

class SettingsInput(BaseModel):
    electricity_rate: float = Field(ge=0)
    fixed_charges: float = Field(ge=0)
    currency: str = Field(pattern=r"^(INR|USD|EUR|GBP)$")
    theme: str = Field(pattern=r"^(light|dark)$")

class DatasetImport(BaseModel):
    source_name: str = Field(min_length=2,max_length=180)
    source_url: str | None = Field(default=None,max_length=500)
    csv_text: str = Field(min_length=5,max_length=5_000_000)

class ApplianceInput(BaseModel):
    name: str = Field(min_length=1,max_length=100)
    watts: float = Field(gt=0,le=100_000)
    hours_per_day: float = Field(ge=0,le=24)
    days_per_month: int = Field(ge=1,le=31,default=30)

class BudgetInput(BaseModel):
    monthly_limit: float = Field(gt=0,le=100_000_000)

class TariffInput(BaseModel):
    state: str = Field(min_length=2,max_length=80)
    utility_name: str = Field(min_length=2,max_length=120)
    category: str = Field(default="Domestic",max_length=80)
    effective_from: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    slabs: list[dict] = Field(min_length=1,max_length=20)
    fixed_charge: float = Field(default=0,ge=0)
    source_url: str | None = Field(default=None,max_length=500)

class SavingsInput(BaseModel):
    reductions: dict[str,float] = Field(default_factory=dict)

class PasswordInput(BaseModel):
    password: str = Field(min_length=12,max_length=200)

class PngBillInput(BaseModel):
    previous_reading: float = Field(ge=0)
    current_reading: float = Field(ge=0)
    rate_per_scm: float = Field(ge=0)
    fixed_charges: float = Field(default=0, ge=0)
    additional_charges: float = Field(default=0, ge=0)
    taxes: float = Field(default=0, ge=0)
    correction_factor: float = Field(default=1, gt=0, le=10)

    @model_validator(mode="after")
    def validate_meter_readings(self):
        if self.current_reading < self.previous_reading:
            raise ValueError("Current PNG meter reading must be at least the previous reading.")
        return self

class LpgExpenseInput(BaseModel):
    cylinders_purchased: float = Field(ge=0, le=1000)
    price_per_cylinder: float = Field(ge=0)
    delivery_charges: float = Field(default=0, ge=0)
    subsidy: float = Field(default=0, ge=0)
    other_charges: float = Field(default=0, ge=0)

class GasRecordInput(BaseModel):
    gas_type: Literal["png", "lpg"]
    provider: str = Field(min_length=1, max_length=120)
    billing_month: str = Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    previous_reading: float | None = Field(default=None, ge=0)
    current_reading: float | None = Field(default=None, ge=0)
    correction_factor: float | None = Field(default=None, gt=0, le=10)
    rate_per_scm: float | None = Field(default=None, ge=0)
    fixed_charges: float = Field(default=0, ge=0)
    additional_charges: float = Field(default=0, ge=0)
    taxes: float = Field(default=0, ge=0)
    cylinder_capacity_kg: float | None = Field(default=None, gt=0, le=500)
    cylinders_purchased: float | None = Field(default=None, ge=0, le=1000)
    price_per_cylinder: float | None = Field(default=None, ge=0)
    delivery_charges: float = Field(default=0, ge=0)
    subsidy: float = Field(default=0, ge=0)
    other_charges: float = Field(default=0, ge=0)

    @field_validator("provider")
    @classmethod
    def provider_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Gas provider is required.")
        return value.strip()

    @model_validator(mode="after")
    def validate_gas_fields(self):
        if self.gas_type == "png":
            if self.previous_reading is None or self.current_reading is None or self.rate_per_scm is None:
                raise ValueError("PNG records require meter readings and a gas rate per SCM.")
            if self.current_reading < self.previous_reading:
                raise ValueError("Current PNG meter reading must be at least the previous reading.")
            if self.correction_factor is None:
                self.correction_factor = 1.0
        else:
            if self.cylinder_capacity_kg is None or self.cylinders_purchased is None or self.price_per_cylinder is None:
                raise ValueError("LPG records require cylinder capacity, purchase quantity, and price per cylinder.")
            gross = self.cylinders_purchased * self.price_per_cylinder + self.delivery_charges + self.other_charges
            if self.subsidy > gross:
                raise ValueError("Subsidy cannot exceed the LPG charges before subsidy.")
        return self

class GasImport(BaseModel):
    gas_type: Literal["png", "lpg"]
    csv_text: str = Field(min_length=10, max_length=5_000_000)
