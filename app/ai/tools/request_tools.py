from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.tools.schemas import RequestToolResult
from app.modules.requests.schemas import (
    RequestCreate,
    RequestPriority,
    RequestSource,
    RequestType,
)
from app.modules.requests.service import RequestService


async def create_request(
    db: AsyncSession,
    customer_id: int,
    request_type: str,
    subject: str,
    content: str,
    priority: str = "normal",
    payment_id: int | None = None,
    refund_amount: Decimal | None = None,
) -> RequestToolResult:
    idempotency_key: str | None = None

    if request_type == "refund":
        if payment_id is None or refund_amount is None:
            raise ValueError(
                "payment_id and refund_amount are required for refund requests"
            )

        normalized_amount = refund_amount.quantize(Decimal("0.01"))

        idempotency_key = (
            f"refund_request:{customer_id}:{payment_id}:{normalized_amount}"
        )

    data = RequestCreate(
        customer_id=customer_id,
        type=RequestType(request_type),
        source=RequestSource.api,
        subject=subject,
        content=content,
        priority=RequestPriority(priority),
        idempotency_key=idempotency_key,
    )

    request = await RequestService.create_request(
        db,
        data,
    )

    return RequestToolResult(
        id=request.id,
        customer_id=request.customer_id,
        type=request.type,
        source=request.source,
        subject=request.subject,
        content=request.content,
        status=request.status,
        priority=request.priority,
        created_at=request.created_at,
    )
