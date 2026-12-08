from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, model_validator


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
    reading_m3: float = Field(
        ge=0,
        allow_inf_nan=False,
        validation_alias=AliasChoices("register_m3", "reading_m3"),
    )
    recorded_at: datetime | None = Field(
        default=None,
        validation_alias=AliasChoices("ts", "recorded_at"),
    )
    source: str = "manual"


class ReadingRead(ORMModel):
    id: int
    meter_id: int
    reading_m3: float
    recorded_at: datetime
    source: str


class TariffBlockCreate(BaseModel):
    up_to_m3: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    rate_per_m3: float = Field(ge=0, allow_inf_nan=False)


class TariffCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    rate_per_m3: float = Field(default=0, ge=0, allow_inf_nan=False)
    fixed_charge: float = Field(default=0, ge=0, allow_inf_nan=False)
    status: str = "active"
    blocks: list[TariffBlockCreate] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_blocks(self):
        previous_limit = 0.0
        for index, block in enumerate(self.blocks):
            if block.up_to_m3 is None:
                if index != len(self.blocks) - 1:
                    raise ValueError("Only the final tariff block can have no upper limit")
            elif block.up_to_m3 <= previous_limit:
                raise ValueError("Tariff block limits must increase")
            else:
                previous_limit = block.up_to_m3

        if self.blocks and self.blocks[-1].up_to_m3 is not None:
            raise ValueError("The final tariff block must have no upper limit")
        return self

class TariffBlockRead(ORMModel):
    id: int
    position: int
    up_to_m3: float | None
    rate_per_m3: float


class TariffRead(ORMModel):
    id: int
    name: str
    rate_per_m3: float
    fixed_charge: float
    status: str
    blocks: list[TariffBlockRead] = Field(default_factory=list)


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


class PaymentCreate(BaseModel):
    bill_id: int
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    channel: Literal["cash"] = "cash"
    reference: str = Field(min_length=1, max_length=120)
    idempotency_key: str = Field(min_length=1, max_length=120)


class PaymentRead(ORMModel):
    id: int
    bill_id: int
    amount: float
    channel: str
    reference: str
    status: str
    recorded_at: datetime


class AccountBalanceRead(BaseModel):
    account_id: int
    balance: float


class CustomerPortalSetup(BaseModel):
    activation_code: str = Field(min_length=20, max_length=128)
    password: str = Field(min_length=12, max_length=128)


class CustomerPortalLogin(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class CustomerPortalSession(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_at: datetime


class CustomerPortalCustomer(BaseModel):
    full_name: str
    email: str | None


class CustomerPortalAccount(BaseModel):
    id: int
    account_number: str
    status: str
    balance: float
    meter_serial_number: str | None
    latest_reading_m3: float | None
    latest_reading_at: datetime | None


class CustomerPortalBill(BaseModel):
    id: int
    account_id: int
    previous_reading_m3: float
    current_reading_m3: float
    usage_m3: float
    amount: float
    balance: float
    issued_at: datetime
    due_date: datetime
    status: str


class CustomerPortalReading(BaseModel):
    account_number: str
    meter_serial_number: str
    reading_m3: float
    recorded_at: datetime
    source: str


class CustomerPortalPayment(BaseModel):
    reference: str
    bill_id: int
    amount: float
    channel: str
    recorded_at: datetime


class CustomerPortalOverview(BaseModel):
    customer: CustomerPortalCustomer
    accounts: list[CustomerPortalAccount]
    bills: list[CustomerPortalBill]
    readings: list[CustomerPortalReading]
    payments: list[CustomerPortalPayment]


class AdminLogin(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=128)


class AdminSessionResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_at: datetime
