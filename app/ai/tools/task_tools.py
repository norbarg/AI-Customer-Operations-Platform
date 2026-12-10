from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.schemas import (
    TaskCreate,
    TaskPriority,
    TaskResponse,
)
from app.modules.tasks.service import TaskService


async def create_refund_review_task(
    db: AsyncSession,
    request_id: int,
    customer_name: str,
    customer_email: str,
    payment_id: int,
    refund_amount: Decimal,
    currency: str,
    reason: str,
) -> TaskResponse:
    title = f"Review refund request #{request_id}"

    # Idempotency without adding another DB column:
    # if the AI retries the same workflow, do not create another task.
    existing_tasks = await TaskService.get_tasks(
        db=db,
        request_id=request_id,
    )

    for task in existing_tasks:
        if task.title == title:
            return TaskResponse.model_validate(task)

    description = (
        f"Customer: {customer_name} ({customer_email})\n"
        f"Payment ID: {payment_id}\n"
        f"Refund amount: {refund_amount} {currency}\n"
        f"Reason: {reason}\n\n"
        "Human review is required before this refund can be executed."
    )

    task = await TaskService.create_task(
        db=db,
        data=TaskCreate(
            request_id=request_id,
            assigned_to=None,
            title=title,
            description=description,
            priority=TaskPriority.high,
        ),
    )

    return TaskResponse.model_validate(task)
