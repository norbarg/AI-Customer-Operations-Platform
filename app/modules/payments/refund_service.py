from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.models import Approval
from app.modules.payments.models import Payment
from app.modules.payments.repository import PaymentRepository
from app.modules.payments.schemas import PaymentStatus, PaymentUpdate
from app.modules.requests.repository import RequestRepository
from app.modules.requests.schemas import RequestStatus, RequestUpdate
from app.modules.subscriptions.repository import SubscriptionRepository


class RefundService:
    AUTO_REFUND_LIMIT = Decimal("100.00")

    @staticmethod
    async def _validate_refund(
        db: AsyncSession,
        request_id: int,
        payment_id: int,
        refund_amount: Decimal,
    ) -> tuple[Payment, object]:
        request = await RequestRepository.get_by_id(
            db,
            request_id,
        )

        if request is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Request not found",
            )

        if request.type != "refund":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Request is not a refund request",
            )

        payment = await PaymentRepository.get_by_id(
            db,
            payment_id,
        )

        if payment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Payment not found",
            )

        if payment.status == PaymentStatus.refunded:
            return payment, request

        if payment.status != PaymentStatus.paid:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only paid payments can be refunded",
            )

        if refund_amount != payment.amount:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=("This demo currently supports only full refunds"),
            )

        subscription = await SubscriptionRepository.get_by_id(
            db,
            payment.subscription_id,
        )

        if subscription is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subscription not found",
            )

        if subscription.customer_id != request.customer_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=("Payment does not belong to the request customer"),
            )

        return payment, request

    @staticmethod
    async def _complete_refund(
        db: AsyncSession,
        payment: Payment,
        request,
    ) -> Payment:
        payment = await PaymentRepository.update(
            db,
            payment,
            PaymentUpdate(
                status=PaymentStatus.refunded,
            ),
        )

        await RequestRepository.update(
            db,
            request,
            RequestUpdate(
                status=RequestStatus.resolved,
            ),
        )

        return payment

    @staticmethod
    async def execute_automatic_refund(
        db: AsyncSession,
        request_id: int,
        payment_id: int,
        refund_amount: Decimal,
    ) -> Payment:
        payment, request = await RefundService._validate_refund(
            db=db,
            request_id=request_id,
            payment_id=payment_id,
            refund_amount=refund_amount,
        )

        if payment.status == PaymentStatus.refunded:
            return payment

        if refund_amount > RefundService.AUTO_REFUND_LIMIT:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=("Refund amount exceeds the automatic refund limit"),
            )

        if payment.fraud_flagged:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=("Automatic refund is blocked by a fraud flag"),
            )

        subscription = await SubscriptionRepository.get_by_id(
            db,
            payment.subscription_id,
        )

        if subscription is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subscription not found",
            )

        if subscription.plan == "enterprise":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Enterprise refunds require human review "
                    "because custom contract conditions may apply"
                ),
            )

        return await RefundService._complete_refund(
            db=db,
            payment=payment,
            request=request,
        )

    @staticmethod
    async def execute_approved_refund(
        db: AsyncSession,
        approval: Approval,
    ) -> Payment:
        if approval.status != "approved":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Refund approval is not approved",
            )

        if approval.action_type != "refund":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Approval is not for a refund",
            )

        payment_id = approval.payload.get("payment_id")
        refund_amount_raw = approval.payload.get("refund_amount")

        if payment_id is None or refund_amount_raw is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Refund approval payload is incomplete",
            )

        refund_amount = Decimal(str(refund_amount_raw))

        payment, request = await RefundService._validate_refund(
            db=db,
            request_id=approval.request_id,
            payment_id=int(payment_id),
            refund_amount=refund_amount,
        )

        if payment.status == PaymentStatus.refunded:
            return payment

        return await RefundService._complete_refund(
            db=db,
            payment=payment,
            request=request,
        )
