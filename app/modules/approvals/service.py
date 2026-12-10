from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.models import Approval
from app.modules.approvals.repository import ApprovalRepository
from app.modules.approvals.schemas import ApprovalCreate, ApprovalReview
from app.modules.payments.refund_service import RefundService
from app.modules.requests.repository import RequestRepository
from app.modules.tasks.schemas import TaskStatus, TaskUpdate
from app.modules.tasks.service import TaskService
from app.modules.users.repository import UserRepository


class ApprovalService:
    @staticmethod
    async def create_approval(
        db: AsyncSession,
        data: ApprovalCreate,
    ) -> Approval:
        if data.idempotency_key is not None:
            existing_approval = await ApprovalRepository.get_by_idempotency_key(
                db,
                data.idempotency_key,
            )

            if existing_approval is not None:
                return existing_approval

        request = await RequestRepository.get_by_id(
            db,
            data.request_id,
        )

        if request is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Request not found",
            )

        return await ApprovalRepository.create(
            db,
            data,
        )

    @staticmethod
    async def get_approval(
        db: AsyncSession,
        approval_id: int,
    ) -> Approval:
        approval = await ApprovalRepository.get_by_id(
            db,
            approval_id,
        )

        if approval is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Approval not found",
            )

        return approval

    @staticmethod
    async def get_approvals(
        db: AsyncSession,
    ) -> list[Approval]:
        return await ApprovalRepository.get_all(db)

    @staticmethod
    async def review_approval(
        db: AsyncSession,
        approval_id: int,
        data: ApprovalReview,
        new_status: str,
    ) -> Approval:
        approval = await ApprovalService.get_approval(
            db,
            approval_id,
        )

        if approval.status != "pending":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Approval has already been reviewed",
            )

        reviewer = await UserRepository.get_by_id(
            db,
            data.reviewed_by,
        )

        if reviewer is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reviewer not found",
            )

        reviewed_approval = await ApprovalRepository.review(
            db,
            approval,
            new_status,
            data.reviewed_by,
            data.comment,
        )

        if new_status == "approved" and reviewed_approval.action_type == "refund":
            await RefundService.execute_approved_refund(
                db=db,
                approval=reviewed_approval,
            )

        await ApprovalService._complete_request_tasks(
            db=db,
            request_id=reviewed_approval.request_id,
        )

        return reviewed_approval

    @staticmethod
    async def _complete_request_tasks(
        db: AsyncSession,
        request_id: int,
    ) -> None:
        tasks = await TaskService.get_tasks(
            db=db,
            request_id=request_id,
        )

        for task in tasks:
            if task.status not in {
                TaskStatus.done,
                TaskStatus.cancelled,
            } and task.title.startswith("Review refund request"):
                await TaskService.update_task(
                    db=db,
                    task_id=task.id,
                    data=TaskUpdate(
                        status=TaskStatus.done,
                    ),
                )
