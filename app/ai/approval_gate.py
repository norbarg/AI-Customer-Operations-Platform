from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.service import ApprovalService


@dataclass
class ApprovalGateResult:
    approval_id: int
    status: str
    allowed: bool
    reason: str


class ApprovalGate:
    @staticmethod
    async def check(
        db: AsyncSession,
        approval_id: int,
    ) -> ApprovalGateResult:
        approval = await ApprovalService.get_approval(
            db,
            approval_id,
        )

        if approval.status == "approved":
            return ApprovalGateResult(
                approval_id=approval.id,
                status=approval.status,
                allowed=True,
                reason="Approval granted by human reviewer.",
            )

        if approval.status == "rejected":
            return ApprovalGateResult(
                approval_id=approval.id,
                status=approval.status,
                allowed=False,
                reason="Approval was rejected by human reviewer.",
            )

        return ApprovalGateResult(
            approval_id=approval.id,
            status=approval.status,
            allowed=False,
            reason="Approval is still pending human review.",
        )
