from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict


class RequestType(StrEnum):
    sales = "sales"
    support = "support"
    billing = "billing"
    refund = "refund"
    other = "other"


class RequestSource(StrEnum):
    email = "email"
    web = "web"
    manual = "manual"
    api = "api"


class RequestStatus(StrEnum):
    open = "open"
    in_progress = "in_progress"
    resolved = "resolved"
    closed = "closed"


class RequestPriority(StrEnum):
    low = "low"
    normal = "normal"
    high = "high"
    urgent = "urgent"


class RequestCreate(BaseModel):
    customer_id: int
    type: RequestType = RequestType.other
    source: RequestSource = RequestSource.manual
    subject: str
    content: str
    priority: RequestPriority = RequestPriority.normal
    idempotency_key: str | None = None


class RequestUpdate(BaseModel):
    type: RequestType | None = None
    source: RequestSource | None = None
    subject: str | None = None
    content: str | None = None
    status: RequestStatus | None = None
    priority: RequestPriority | None = None


class RequestResponse(BaseModel):
    id: int
    customer_id: int
    type: RequestType
    source: RequestSource
    subject: str
    content: str
    status: RequestStatus
    priority: RequestPriority
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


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
