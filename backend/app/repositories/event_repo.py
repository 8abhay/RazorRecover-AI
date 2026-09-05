import uuid
from typing import Optional, Sequence, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.payment_event import EventProcessingStatus, PaymentEvent
from app.repositories.base import BaseRepository


class PaymentEventRepository(BaseRepository[PaymentEvent]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(PaymentEvent, session)

    async def get_by_idempotency_key(self, idempotency_key: str) -> Optional[PaymentEvent]:
        stmt = select(PaymentEvent).where(PaymentEvent.idempotency_key == idempotency_key)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_event_id(self, event_id: str) -> Optional[PaymentEvent]:
        stmt = select(PaymentEvent).where(PaymentEvent.event_id == event_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_events_for_payment(self, payment_id: uuid.UUID) -> Sequence[PaymentEvent]:
        stmt = (
            select(PaymentEvent)
            .where(PaymentEvent.payment_id == payment_id)
            .order_by(PaymentEvent.received_at.asc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def list_filtered(
        self,
        merchant_id: Optional[uuid.UUID] = None,
        event_type: Optional[str] = None,
        processing_status: Optional[EventProcessingStatus] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[Sequence[PaymentEvent], int]:
        stmt = select(PaymentEvent)
        count_stmt = select(func.count()).select_from(PaymentEvent)

        if merchant_id:
            stmt = stmt.where(PaymentEvent.merchant_id == merchant_id)
            count_stmt = count_stmt.where(PaymentEvent.merchant_id == merchant_id)

        if event_type:
            stmt = stmt.where(PaymentEvent.event_type == event_type)
            count_stmt = count_stmt.where(PaymentEvent.event_type == event_type)

        if processing_status:
            stmt = stmt.where(PaymentEvent.processing_status == processing_status)
            count_stmt = count_stmt.where(PaymentEvent.processing_status == processing_status)

        stmt = stmt.order_by(PaymentEvent.received_at.desc()).offset(skip).limit(limit)

        total_count = (await self.session.execute(count_stmt)).scalar_one()
        items = (await self.session.execute(stmt)).scalars().all()

        return items, total_count
