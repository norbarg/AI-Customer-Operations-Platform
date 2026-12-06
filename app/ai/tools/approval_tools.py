from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.tools.schemas import ApprovalToolResult
from app.modules.approvals.schemas import ApprovalCreate
from app.modules.approvals.service import ApprovalService


async def get_approval(
    db: AsyncSession,
    approval_id: int,
) -> ApprovalToolResult:
    approval = await ApprovalService.get_approval(
        db,
        approval_id,
    )

    return ApprovalToolResult(
        id=approval.id,
        request_id=approval.request_id,
        action_type=approval.action_type,
        payload=approval.payload,
        status=approval.status,
        reviewed_by=approval.reviewed_by,
        created_at=approval.created_at,
    )


async def create_refund_approval(
    db: AsyncSession,
    request_id: int,
    customer_id: int,
    payment_id: int,
    refund_amount: Decimal,
    currency: str,
    reason: str,
) -> ApprovalToolResult:
    normalized_amount = refund_amount.quantize(Decimal("0.01"))

    idempotency_key = f"refund_approval:{request_id}:{payment_id}:{normalized_amount}"

    data = ApprovalCreate(
        request_id=request_id,
        action_type="refund",
        payload={
            "customer_id": customer_id,
            "payment_id": payment_id,
            "refund_amount": str(normalized_amount),
            "currency": currency,
            "reason": reason,
            "support_request_id": request_id,
        },
        idempotency_key=idempotency_key,
    )

    approval = await ApprovalService.create_approval(
        db,
        data,
    )

    return ApprovalToolResult(
        id=approval.id,
        request_id=approval.request_id,
        action_type=approval.action_type,
        payload=approval.payload,
        status=approval.status,
        reviewed_by=approval.reviewed_by,
        created_at=approval.created_at,
    )
