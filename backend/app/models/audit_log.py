import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Dict, Optional
from sqlalchemy import DateTime, ForeignKey, Index, String, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON
from app.core.database import Base
from app.models.base import UUIDMixin

if TYPE_CHECKING:
    from app.models.merchant import Merchant


class AuditLog(Base, UUIDMixin):
    """
    Append-only immutable audit trail for compliance, ML decisions,
    policy evaluations, and payment recovery actions.
    Does NOT store sensitive personal data or redundant IP information.
    """
    __tablename__ = "audit_logs"

    merchant_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("merchants.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    # Actor Identification (System, User, Agent, Webhook)
    actor_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    actor_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Action & Target Domain Entity
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    entity_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)

    # AI / ML Model Context (Future-ready)
    model_version: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    # Structured Audit Metadata (Predictions, Explanations, Policy Results, State Diffs)
    decision_metadata: Mapped[Dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"),
        default=dict,
        nullable=False,
    )

    # Immutable creation timestamp (No update timestamp because audit logs are append-only)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    # Relationships
    merchant: Mapped[Optional["Merchant"]] = relationship("Merchant", back_populates="audit_logs")

    __table_args__ = (
        Index("ix_audit_logs_actor_created", "actor_type", "created_at"),
        Index("ix_audit_logs_entity_lookup", "entity_type", "entity_id"),
    )
