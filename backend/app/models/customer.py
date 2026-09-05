import uuid
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Dict, List, Optional
from sqlalchemy import Float, ForeignKey, Integer, Numeric, String, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import JSON
from app.core.database import Base
from app.models.base import TimestampMixin, UUIDMixin

if TYPE_CHECKING:
    from app.models.merchant import Merchant
    from app.models.payment import Payment


class Customer(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "customers"

    merchant_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("merchants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    external_customer_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    phone: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    # Statistical features for future ML feature engineering
    risk_score: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 4), nullable=True)
    total_payments_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failed_payments_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    recovered_payments_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    # Dynamic attributes
    metadata_fields: Mapped[Dict[str, Any]] = mapped_column(
        JSON().with_variant(JSONB, "postgresql"),
        default=dict,
        nullable=False,
    )

    # Relationships
    merchant: Mapped["Merchant"] = relationship("Merchant", back_populates="customers")
    payments: Mapped[List["Payment"]] = relationship("Payment", back_populates="customer")
