from datetime import datetime
from sqlalchemy import CheckConstraint, DateTime, Float, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column
from ..database import Base

class ConsumptionRecord(Base):
    __tablename__ = "consumption_records"
    __table_args__ = (
        UniqueConstraint("billing_month", name="uq_billing_month"),
        CheckConstraint("previous_reading >= 0 AND current_reading >= previous_reading", name="valid_readings"),
        CheckConstraint("units_consumed >= 0 AND rate_per_unit >= 0 AND fixed_charges >= 0 AND additional_charges >= 0 AND bill_amount >= 0", name="nonnegative_amounts"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    billing_month: Mapped[str] = mapped_column(String(7), nullable=False, index=True)
    previous_reading: Mapped[float] = mapped_column(Float, nullable=False)
    current_reading: Mapped[float] = mapped_column(Float, nullable=False)
    units_consumed: Mapped[float] = mapped_column(Float, nullable=False)
    rate_per_unit: Mapped[float] = mapped_column(Float, nullable=False)
    fixed_charges: Mapped[float] = mapped_column(Float, nullable=False)
    additional_charges: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    bill_amount: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

class Settings(Base):
    __tablename__ = "settings"
    __table_args__ = (
        CheckConstraint("electricity_rate >= 0 AND fixed_charges >= 0", name="nonnegative_settings_amounts"),
        CheckConstraint("currency IN ('INR', 'USD', 'EUR', 'GBP')", name="supported_currency"),
        CheckConstraint("theme IN ('light', 'dark')", name="supported_theme"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    electricity_rate: Mapped[float] = mapped_column(Float, nullable=False, default=7.5)
    fixed_charges: Mapped[float] = mapped_column(Float, nullable=False, default=100)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    theme: Mapped[str] = mapped_column(String(8), nullable=False, default="light")

class ImportedUsage(Base):
    __tablename__ = "imported_usage"
    __table_args__ = (UniqueConstraint("source_name", "billing_month", name="uq_imported_source_month"), CheckConstraint("units_consumed >= 0", name="imported_nonnegative_units"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_name: Mapped[str] = mapped_column(String(180), nullable=False)
    source_url: Mapped[str | None] = mapped_column(String(500))
    billing_month: Mapped[str] = mapped_column(String(7), nullable=False)
    units_consumed: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

class ModelEvaluation(Base):
    __tablename__ = "model_evaluations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_name: Mapped[str] = mapped_column(String(40), nullable=False)
    sample_count: Mapped[int] = mapped_column(Integer, nullable=False)
    train_count: Mapped[int] = mapped_column(Integer, nullable=False)
    test_count: Mapped[int] = mapped_column(Integer, nullable=False)
    mae: Mapped[float] = mapped_column(Float, nullable=False)
    rmse: Mapped[float] = mapped_column(Float, nullable=False)
    r2: Mapped[float] = mapped_column(Float, nullable=False)
    trained_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

class ApplianceEntry(Base):
    __tablename__ = "appliance_entries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    watts: Mapped[float] = mapped_column(Float, nullable=False)
    hours_per_day: Mapped[float] = mapped_column(Float, nullable=False)
    days_per_month: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    monthly_kwh: Mapped[float] = mapped_column(Float, nullable=False)
    monthly_cost: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

class Budget(Base):
    __tablename__ = "budgets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    monthly_limit: Mapped[float] = mapped_column(Float, nullable=False, default=3000)

class TariffProfile(Base):
    __tablename__ = "tariff_profiles"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    state: Mapped[str] = mapped_column(String(80), nullable=False)
    utility_name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False, default="Domestic")
    effective_from: Mapped[str] = mapped_column(String(10), nullable=False)
    slabs_json: Mapped[str] = mapped_column(Text, nullable=False)
    fixed_charge: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    source_url: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

class LocalUser(Base):
    __tablename__ = "local_users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    salt: Mapped[str] = mapped_column(String(64), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

class GasRecord(Base):
    """PNG statements and LPG purchases share a table, with type-specific columns."""
    __tablename__ = "gas_records"
    __table_args__ = (
        UniqueConstraint("gas_type", "billing_month", name="uq_gas_type_billing_month"),
        CheckConstraint("gas_type IN ('png', 'lpg')", name="valid_gas_type"),
        CheckConstraint("correction_factor IS NULL OR correction_factor > 0", name="positive_gas_correction"),
        CheckConstraint("(previous_reading IS NULL OR previous_reading >= 0) AND (current_reading IS NULL OR current_reading >= previous_reading)", name="valid_gas_readings"),
        CheckConstraint("(consumption_scm IS NULL OR consumption_scm >= 0) AND (rate_per_scm IS NULL OR rate_per_scm >= 0) AND fixed_charges >= 0 AND additional_charges >= 0 AND taxes >= 0 AND bill_amount >= 0", name="nonnegative_png_amounts"),
        CheckConstraint("(cylinder_capacity_kg IS NULL OR cylinder_capacity_kg > 0) AND (cylinders_purchased IS NULL OR cylinders_purchased >= 0) AND (price_per_cylinder IS NULL OR price_per_cylinder >= 0) AND delivery_charges >= 0 AND subsidy >= 0 AND other_charges >= 0", name="nonnegative_lpg_amounts"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    gas_type: Mapped[str] = mapped_column(String(3), nullable=False, index=True)
    provider: Mapped[str] = mapped_column(String(120), nullable=False)
    billing_month: Mapped[str] = mapped_column(String(7), nullable=False, index=True)
    previous_reading: Mapped[float | None] = mapped_column(Float)
    current_reading: Mapped[float | None] = mapped_column(Float)
    correction_factor: Mapped[float | None] = mapped_column(Float)
    consumption_scm: Mapped[float | None] = mapped_column(Float)
    rate_per_scm: Mapped[float | None] = mapped_column(Float)
    fixed_charges: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    additional_charges: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    taxes: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    cylinder_capacity_kg: Mapped[float | None] = mapped_column(Float)
    cylinders_purchased: Mapped[float | None] = mapped_column(Float)
    price_per_cylinder: Mapped[float | None] = mapped_column(Float)
    delivery_charges: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    subsidy: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    other_charges: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    bill_amount: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

class GasModelEvaluation(Base):
    __tablename__ = "gas_model_evaluations"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    gas_type: Mapped[str] = mapped_column(String(3), nullable=False, index=True)
    series_name: Mapped[str] = mapped_column(String(40), nullable=False)
    model_name: Mapped[str] = mapped_column(String(40), nullable=False)
    sample_count: Mapped[int] = mapped_column(Integer, nullable=False)
    train_count: Mapped[int] = mapped_column(Integer, nullable=False)
    test_count: Mapped[int] = mapped_column(Integer, nullable=False)
    mae: Mapped[float] = mapped_column(Float, nullable=False)
    rmse: Mapped[float] = mapped_column(Float, nullable=False)
    r2: Mapped[float] = mapped_column(Float, nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
