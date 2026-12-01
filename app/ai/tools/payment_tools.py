from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.tools.schemas import PaymentToolResult
from app.modules.payments.service import PaymentService


async def get_payments_for_subscription(
    db: AsyncSession,
    subscription_id: int,
) -> list[PaymentToolResult]:
    payments = await PaymentService.get_payments(
        db,
        subscription_id=subscription_id,
    )

    return [
        PaymentToolResult(
            id=payment.id,
            subscription_id=payment.subscription_id,
            amount=payment.amount,
            currency=payment.currency,
            status=payment.status,
            external_id=payment.external_id,
            paid_at=payment.paid_at,
        )
        for payment in payments
    ]
