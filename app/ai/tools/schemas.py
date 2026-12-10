from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel


class RefundToolResult(BaseModel):
    payment_id: int
    request_id: int
    amount: Decimal
    currency: str
    payment_status: str
    request_status: str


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


class RequestToolResult(BaseModel):
    id: int
    customer_id: int
    type: str
    source: str
    subject: str
    content: str
    status: str
    priority: str
    created_at: datetime


class ApprovalToolResult(BaseModel):
    id: int
    request_id: int
    action_type: str
    payload: dict[str, Any]
    status: str
    reviewed_by: int | None
    created_at: datetime
