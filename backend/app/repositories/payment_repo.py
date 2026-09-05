import uuid
from typing import Optional, Sequence, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.payment import Payment, PaymentStatus
from app.repositories.base import BaseRepository


class PaymentRepository(BaseRepository[Payment]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Payment, session)

    async def get_by_razorpay_id(self, razorpay_payment_id: str) -> Optional[Payment]:
        stmt = select(Payment).where(Payment.razorpay_payment_id == razorpay_payment_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_filtered(
        self,
        merchant_id: Optional[uuid.UUID] = None,
        status: Optional[PaymentStatus] = None,
        payment_method: Optional[str] = None,
        failure_code: Optional[str] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[Sequence[Payment], int]:
        stmt = select(Payment)
        count_stmt = select(func.count()).select_from(Payment)

        if merchant_id:
            stmt = stmt.where(Payment.merchant_id == merchant_id)
            count_stmt = count_stmt.where(Payment.merchant_id == merchant_id)

        if status:
            stmt = stmt.where(Payment.status == status)
            count_stmt = count_stmt.where(Payment.status == status)

        if payment_method:
            stmt = stmt.where(Payment.payment_method == payment_method)
            count_stmt = count_stmt.where(Payment.payment_method == payment_method)

        if failure_code:
            stmt = stmt.where(Payment.failure_code == failure_code)
            count_stmt = count_stmt.where(Payment.failure_code == failure_code)

        stmt = stmt.order_by(Payment.created_at.desc()).offset(skip).limit(limit)

        total_count = (await self.session.execute(count_stmt)).scalar_one()
        items = (await self.session.execute(stmt)).scalars().all()

        return items, total_count
