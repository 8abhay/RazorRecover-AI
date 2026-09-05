import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.payment import PaymentStatus


class PaymentBase(BaseModel):
    amount: Decimal = Field(gt=0, description="Payment amount in decimal form")
    currency: str = Field(default="INR", min_length=3, max_length=10)
    payment_method: Optional[str] = None
    razorpay_payment_id: Optional[str] = None
    razorpay_order_id: Optional[str] = None
    status: PaymentStatus = PaymentStatus.PENDING
    failure_code: Optional[str] = None
    failure_reason: Optional[str] = None
    metadata_fields: Dict[str, Any] = Field(default_factory=dict)


class PaymentCreate(PaymentBase):
    merchant_id: uuid.UUID
    customer_id: Optional[uuid.UUID] = None


class PaymentUpdate(BaseModel):
    status: Optional[PaymentStatus] = None
    failure_code: Optional[str] = None
    failure_reason: Optional[str] = None
    retry_count: Optional[int] = None
    metadata_fields: Optional[Dict[str, Any]] = None


class PaymentRead(PaymentBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    merchant_id: uuid.UUID
    customer_id: Optional[uuid.UUID] = None
    retry_count: int
    created_at: datetime
    updated_at: datetime


class PaymentFilterParams(BaseModel):
    merchant_id: Optional[uuid.UUID] = None
    status: Optional[PaymentStatus] = None
    payment_method: Optional[str] = None
    failure_code: Optional[str] = None
    page: int = Field(ge=1, default=1)
    page_size: int = Field(ge=1, le=100, default=20)
