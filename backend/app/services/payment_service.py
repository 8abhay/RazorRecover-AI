import uuid
from decimal import Decimal
from typing import Optional, Sequence, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.exceptions import NotFoundException
from app.models.payment import Payment, PaymentStatus
from app.repositories.payment_repo import PaymentRepository
from app.schemas.payment import PaymentCreate, PaymentFilterParams, PaymentUpdate
from app.services.audit_service import AuditService
from app.services.base import BaseService


class PaymentService(BaseService):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)
        self.repo = PaymentRepository(session)
        self.audit_service = AuditService(session)

    async def get_payment_by_id(self, payment_id: uuid.UUID) -> Payment:
        payment = await self.repo.get_by_id(payment_id)
        if not payment:
            raise NotFoundException(f"Payment with ID {payment_id} not found")
        return payment

    async def list_payments(
        self,
        filters: PaymentFilterParams,
    ) -> Tuple[Sequence[Payment], int]:
        skip = (filters.page - 1) * filters.page_size
        return await self.repo.list_filtered(
            merchant_id=filters.merchant_id,
            status=filters.status,
            payment_method=filters.payment_method,
            failure_code=filters.failure_code,
            skip=skip,
            limit=filters.page_size,
        )

    async def create_payment(self, data: PaymentCreate) -> Payment:
        payment = Payment(
            merchant_id=data.merchant_id,
            customer_id=data.customer_id,
            amount=data.amount,
            currency=data.currency,
            payment_method=data.payment_method,
            razorpay_payment_id=data.razorpay_payment_id,
            razorpay_order_id=data.razorpay_order_id,
            status=data.status,
            failure_code=data.failure_code,
            failure_reason=data.failure_reason,
            metadata_fields=data.metadata_fields,
        )
        created = await self.repo.create(payment)

        await self.audit_service.log_action(
            action="PAYMENT_RECORD_CREATED",
            actor_type="SYSTEM",
            entity_type="Payment",
            merchant_id=data.merchant_id,
            entity_id=str(created.id),
            decision_metadata={
                "amount": str(data.amount),
                "currency": data.currency,
                "status": data.status.value,
            },
        )
        return created

    async def update_payment_status(
        self,
        payment_id: uuid.UUID,
        update_data: PaymentUpdate,
    ) -> Payment:
        payment = await self.get_payment_by_id(payment_id)
        data_dict = update_data.model_dump(exclude_unset=True)
        updated = await self.repo.update(payment, data_dict)

        await self.audit_service.log_action(
            action="PAYMENT_STATUS_UPDATED",
            actor_type="SYSTEM",
            entity_type="Payment",
            merchant_id=updated.merchant_id,
            entity_id=str(updated.id),
            decision_metadata=data_dict,
        )
        return updated
