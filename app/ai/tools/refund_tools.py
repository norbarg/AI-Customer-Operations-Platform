from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.tools.schemas import RefundToolResult
from app.modules.payments.refund_service import RefundService
from app.modules.requests.repository import RequestRepository


async def execute_automatic_refund(
    db: AsyncSession,
    request_id: int,
    payment_id: int,
    refund_amount: Decimal,
) -> RefundToolResult:
    payment = await RefundService.execute_automatic_refund(
        db=db,
        request_id=request_id,
        payment_id=payment_id,
        refund_amount=refund_amount,
    )

    request = await RequestRepository.get_by_id(
        db,
        request_id,
    )

    if request is None:
        raise RuntimeError("Request disappeared after refund execution")

    return RefundToolResult(
        payment_id=payment.id,
        request_id=request.id,
        amount=payment.amount,
        currency=payment.currency,
        payment_status=payment.status,
        request_status=request.status,
    )
