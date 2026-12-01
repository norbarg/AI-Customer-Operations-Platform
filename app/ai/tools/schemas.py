from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class CustomerToolResult(BaseModel):
    id: int
    name: str
    email: str
    company_name: str | None = None
    phone: str | None = None
    status: str


class SubscriptionToolResult(BaseModel):
    id: int
    customer_id: int
    plan: str
    seats: int
    status: str
    started_at: datetime
    ends_at: datetime | None = None


class PaymentToolResult(BaseModel):
    id: int
    subscription_id: int
    amount: Decimal
    currency: str
    status: str
    external_id: str | None = None
    paid_at: datetime
