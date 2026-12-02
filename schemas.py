from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class CustomerCreate(BaseModel):
    full_name: str = Field(min_length=1, max_length=160)
    email: str | None = Field(default=None, max_length=254)
    phone: str | None = Field(default=None, max_length=40)


class CustomerRead(ORMModel):
    id: int
    full_name: str
    email: str | None
    phone: str | None


class AccountCreate(BaseModel):
    account_number: str = Field(min_length=1, max_length=40)
    customer_id: int
    status: str = "active"


class AccountRead(ORMModel):
    id: int
    account_number: str
    customer_id: int
    status: str


class MeterCreate(BaseModel):
    serial_number: str = Field(min_length=1, max_length=64)
    account_id: int
    status: str = "active"


class MeterRead(ORMModel):
    id: int
    serial_number: str
    account_id: int
    status: str


class ReadingCreate(BaseModel):
    meter_id: int
    reading_m3: float = Field(ge=0)
    recorded_at: datetime | None = None
    source: str = "manual"


class ReadingRead(ORMModel):
    id: int
    meter_id: int
    reading_m3: float
    recorded_at: datetime
    source: str


class TariffCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    rate_per_m3: float = Field(ge=0)
    fixed_charge: float = Field(default=0, ge=0)
    status: str = "active"


class TariffRead(ORMModel):
    id: int
    name: str
    rate_per_m3: float
    fixed_charge: float
    status: str


class BillGenerate(BaseModel):
    account_id: int
    due_days: int = Field(default=14, ge=1, le=90)


class BillRead(ORMModel):
    id: int
    account_id: int
    previous_reading_m3: float
    current_reading_m3: float
    usage_m3: float
    amount: float
    issued_at: datetime
    due_date: datetime
    status: str
