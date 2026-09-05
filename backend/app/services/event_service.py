import uuid
from datetime import datetime, timezone
from typing import Optional, Sequence, Tuple
import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.logging import get_logger
from app.models.payment_event import EventProcessingStatus, PaymentEvent
from app.repositories.event_repo import PaymentEventRepository
from app.schemas.payment_event import EventIngestResponse, PaymentEventCreate
from app.services.audit_service import AuditService
from app.services.base import BaseService

logger = get_logger(__name__)


class EventService(BaseService):
    def __init__(
        self,
        session: AsyncSession,
        redis: Optional[aioredis.Redis] = None,
    ) -> None:
        super().__init__(session, redis)
        self.repo = PaymentEventRepository(session)
        self.audit_service = AuditService(session)

    async def ingest_event(self, data: PaymentEventCreate) -> EventIngestResponse:
        """
        Idempotent payment event ingestion.
        Protects against duplicate webhook deliveries via database constraints & Redis locks.
        """
        # 1. Multi-layered Idempotency Check: Fast Redis Check (if available)
        redis_lock_key = f"idempotency:event:{data.idempotency_key}"
        if self.redis:
            try:
                # Set lock for 60 seconds to prevent concurrent double-inserts
                acquired = await self.redis.set(redis_lock_key, "1", nx=True, ex=60)
                if not acquired:
                    logger.info(f"Duplicate event detected via Redis lock: {data.idempotency_key}")
                    existing = await self.repo.get_by_idempotency_key(data.idempotency_key)
                    return EventIngestResponse(
                        event_id=data.event_id,
                        idempotency_key=data.idempotency_key,
                        status=EventProcessingStatus.DUPLICATE_SKIPPED,
                        message="Event already received and skipped by Redis concurrency gate",
                        received_at=existing.received_at if existing else datetime.now(timezone.utc),
                    )
            except Exception as e:
                logger.warning(f"Redis idempotency check bypassed due to error: {str(e)}")

        # 2. Database Idempotency Check
        existing_event = await self.repo.get_by_idempotency_key(data.idempotency_key)
        if existing_event:
            logger.info(f"Duplicate event identified in DB: {data.idempotency_key}")
            return EventIngestResponse(
                event_id=existing_event.event_id,
                idempotency_key=existing_event.idempotency_key,
                status=EventProcessingStatus.DUPLICATE_SKIPPED,
                message="Event previously recorded; duplicate skipped",
                received_at=existing_event.received_at,
            )

        # 3. Create & Persist PaymentEvent
        new_event = PaymentEvent(
            event_id=data.event_id,
            event_type=data.event_type,
            merchant_id=data.merchant_id,
            payment_id=data.payment_id,
            external_payment_id=data.external_payment_id,
            idempotency_key=data.idempotency_key,
            payload=data.payload,
            processing_status=EventProcessingStatus.RECEIVED,
            received_at=datetime.now(timezone.utc),
        )
        persisted_event = await self.repo.create(new_event)

        # 4. Record Audit Log Entry (Append-Only)
        await self.audit_service.log_action(
            action="PAYMENT_EVENT_INGESTED",
            actor_type="WEBHOOK",
            entity_type="PaymentEvent",
            merchant_id=data.merchant_id,
            entity_id=str(persisted_event.id),
            decision_metadata={
                "event_id": data.event_id,
                "event_type": data.event_type,
                "idempotency_key": data.idempotency_key,
            },
        )

        logger.info(f"Successfully ingested payment event {data.event_id} (Type: {data.event_type})")

        return EventIngestResponse(
            event_id=persisted_event.event_id,
            idempotency_key=persisted_event.idempotency_key,
            status=EventProcessingStatus.RECEIVED,
            message="Event successfully ingested and queued for processing",
            received_at=persisted_event.received_at,
        )

    async def list_events(
        self,
        merchant_id: Optional[uuid.UUID] = None,
        event_type: Optional[str] = None,
        processing_status: Optional[EventProcessingStatus] = None,
        skip: int = 0,
        limit: int = 20,
    ) -> Tuple[Sequence[PaymentEvent], int]:
        return await self.repo.list_filtered(
            merchant_id=merchant_id,
            event_type=event_type,
            processing_status=processing_status,
            skip=skip,
            limit=limit,
        )
