import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import TYPE_CHECKING, Any, Dict, Optional
from sqlalchemy import DateTime, ForeignKey, Index, Integer, Numeric, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON
from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.payment import Payment
    from app.models.customer import Customer


class RecoveryActionType:
    """Types of recovery actions that can be executed."""
    SMART_AUTO_RETRY = "smart_auto_retry"
    COMMUNICATION_WHATSAPP = "communication_whatsapp"
    COMMUNICATION_SMS = "communication_sms"
    COMMUNICATION_EMAIL = "communication_email"
    GATEWAY_FAILOVER = "gateway_failover"
    ROUTING_SWITCH = "routing_switch"
    HUMAN_APPROVAL = "human_approval"
    ABANDON_IRRECOVERABLE = "abandon_irrecoverable"


class RecoveryExecutionStatus:
    """Status of recovery action execution."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED_BY_POLICY = "blocked_by_policy"
    SKIPPED = "skipped"


class RecoveryOutcome:
    """Outcome of executed recovery action."""
    SUCCESS = "success"
    FAILURE = "failure"
    PENDING_MANUAL_REVIEW = "pending_manual_review"
    NO_OUTCOME = "no_outcome"
    POLICY_BLOCKED = "policy_blocked"


class RecoveryAction(Base, UUIDMixin, TimestampMixin):
    """
    Records recovery actions taken on failed payments.
    
    Captures the complete decision pipeline:
    - ML prediction results
    - Agent decision making
    - Policy enforcement
    - Execution details
    - Final outcomes
    """
    __tablename__ = "recovery_actions"

    # Core References
    payment_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("payments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    customer_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("customers.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Decision Information
    action_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )
    recovery_probability: Mapped[Optional[float]] = mapped_column(
        Numeric(5, 4),
        nullable=True
    )
    confidence: Mapped[Optional[float]] = mapped_column(
        Numeric(5, 4),
        nullable=True
    )
    
    # Policy Information
    policy_verdict: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    violated_rules: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"),
        nullable=True
    )
    
    # Execution Information
    execution_status: Mapped[str] = mapped_column(
        String(50),
        default="pending",
        nullable=False,
        index=True,
    )
    execution_mode: Mapped[str] = mapped_column(
        String(50),
        default="simulation",
        nullable=False
    )
    outcome: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True
    )
    
    # Financial Information
    amount: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 2),
        nullable=True
    )
    expected_recoverable_revenue: Mapped[Optional[float]] = mapped_column(
        Numeric(14, 2),
        nullable=True
    )
    
    # Timing Information
    recommended_delay_seconds: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True
    )
    executed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )
    
    # Context and Reasoning
    reason: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    reasoning_steps: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"),
        nullable=True
    )
    
    # Version Information
    ml_model_version: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )
    agent_version: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )
    policy_version: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True
    )
    
    # Error Information
    error_detail: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True
    )
    
    # Additional Metadata
    metadata_fields: Mapped[Dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"),
        nullable=False,
        server_default="{}"
    )

    # Relationships
    payment: Mapped["Payment"] = relationship("Payment", backref="recovery_actions")
    customer: Mapped[Optional["Customer"]] = relationship("Customer", backref="recovery_actions")

    __table_args__ = (
        Index("ix_recovery_actions_payment_status", "payment_id", "execution_status"),
        Index("ix_recovery_actions_action_type_status", "action_type", "execution_status"),
        Index("ix_recovery_actions_created_at", "created_at"),
    )