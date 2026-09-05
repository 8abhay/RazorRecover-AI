import uuid
from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict, Field
from app.models.payment_event import EventProcessingStatus


class PaymentEventBase(BaseModel):
    event_id: str = Field(min_length=1, max_length=100)
    event_type: str = Field(min_length=1, max_length=100)
    external_payment_id: Optional[str] = None
    idempotency_key: str = Field(min_length=1, max_length=255)
    payload: Dict[str, Any] = Field(default_factory=dict)


class PaymentEventCreate(PaymentEventBase):
    merchant_id: Optional[uuid.UUID] = None
    payment_id: Optional[uuid.UUID] = None


class PaymentEventRead(PaymentEventBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    merchant_id: Optional[uuid.UUID] = None
    payment_id: Optional[uuid.UUID] = None
    processing_status: EventProcessingStatus
    error_detail: Optional[str] = None
    received_at: datetime
    processed_at: Optional[datetime] = None
    created_at: datetime


class EventIngestResponse(BaseModel):
    event_id: str
    idempotency_key: str
    status: EventProcessingStatus
    message: str
    received_at: datetime
