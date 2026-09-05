import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import TYPE_CHECKING, Any, Dict, Optional
from sqlalchemy import DateTime, Enum as SaEnum, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON
from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.merchant import Merchant
    from app.models.payment import Payment


class EventProcessingStatus(str, Enum):
    RECEIVED = "received"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"
    DUPLICATE_SKIPPED = "duplicate_skipped"


class PaymentEvent(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "payment_events"

    # Core Event Identifiers
    event_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    
    # Associated Entities
    merchant_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("merchants.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    payment_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("payments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    external_payment_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)

    # Idempotency & Duplicate Webhook Protection Key (MUST BE UNIQUE)
    idempotency_key: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)

    # Ingested Payload Data (Raw Webhook or Gateway Event)
    payload: Mapped[Dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"),
        default=dict,
        nullable=False,
    )

    # Processing State Tracking
    processing_status: Mapped[EventProcessingStatus] = mapped_column(
        SaEnum(EventProcessingStatus, name="event_processing_status_enum", native_enum=False),
        default=EventProcessingStatus.RECEIVED,
        nullable=False,
        index=True,
    )
    error_detail: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Ingestion & Lifecycle Timestamps
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    merchant: Mapped[Optional["Merchant"]] = relationship("Merchant", back_populates="payment_events")
    payment: Mapped[Optional["Payment"]] = relationship("Payment", back_populates="payment_events")

    __table_args__ = (
        Index("ix_payment_events_status_received", "processing_status", "received_at"),
        Index("ix_payment_events_event_type_payment", "event_type", "payment_id"),
    )
