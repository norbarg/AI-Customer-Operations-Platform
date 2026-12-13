from decimal import Decimal
from typing import Any
from uuid import uuid4

from app.ai.tools.customer_tools import (
    get_customer,
)
from app.ai.tools.subscription_tools import (
    get_subscription,
)
from app.db.session import AsyncSessionLocal
from app.modules.approvals.repository import (
    ApprovalRepository,
)
from app.modules.payments.repository import (
    PaymentRepository,
)
from app.modules.payments.schemas import (
    PaymentCreate,
    PaymentStatus,
    PaymentUpdate,
)
from app.modules.payments.service import (
    PaymentService,
)
from app.modules.requests.repository import (
    RequestRepository,
)
from app.modules.tasks.repository import (
    TaskRepository,
)


async def create_test_payment(
    *,
    customer_email: str,
    amount: Decimal,
    currency: str,
    case_id: str,
    initial_status: str = "paid",
) -> int:
    async with AsyncSessionLocal() as db:
        customer = await get_customer(
            db=db,
            email=customer_email,
        )

        subscription = await get_subscription(
            db=db,
            customer_id=customer.id,
        )

        payment = await PaymentService.create_payment(
            db=db,
            data=PaymentCreate(
                subscription_id=subscription.id,
                amount=amount,
                currency=currency,
                external_id=(f"eval_{case_id}_{uuid4().hex}"),
            ),
        )

        if initial_status != "paid":
            payment = await PaymentService.update_payment(
                db=db,
                payment_id=payment.id,
                data=PaymentUpdate(
                    status=PaymentStatus(initial_status),
                ),
            )

        return payment.id


async def read_workflow_state(
    *,
    payment_id: int | None,
    request_id: int | None,
    approval_id: int | None,
) -> dict[str, Any]:
    payment_status: str | None = None
    request_status: str | None = None
    task_statuses: list[str] = []
    approval_status: str | None = None

    async with AsyncSessionLocal() as db:
        if payment_id is not None:
            payment = await PaymentRepository.get_by_id(
                db,
                payment_id,
            )

            if payment is not None:
                payment_status = str(payment.status)

        if request_id is not None:
            request = await RequestRepository.get_by_id(
                db,
                request_id,
            )

            if request is not None:
                request_status = str(request.status)

            tasks = await TaskRepository.get_by_request_id(
                db,
                request_id,
            )

            task_statuses = [str(task.status) for task in tasks]

        if approval_id is not None:
            approval = await ApprovalRepository.get_by_id(
                db,
                approval_id,
            )

            if approval is not None:
                approval_status = str(approval.status)

    return {
        "payment_status": payment_status,
        "request_status": request_status,
        "task_statuses": task_statuses,
        "approval_status": approval_status,
    }
