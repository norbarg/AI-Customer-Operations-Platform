from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.tools.schemas import SubscriptionToolResult
from app.modules.subscriptions.service import SubscriptionService


async def get_subscription(
    db: AsyncSession,
    customer_id: int,
) -> SubscriptionToolResult:
    subscription = await SubscriptionService.get_subscription_by_customer_id(
        db,
        customer_id,
    )

    return SubscriptionToolResult(
        id=subscription.id,
        customer_id=subscription.customer_id,
        plan=subscription.plan,
        seats=subscription.seats,
        status=subscription.status,
        started_at=subscription.started_at,
        ends_at=subscription.ends_at,
    )
