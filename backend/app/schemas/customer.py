import uuid
from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class CustomerBase(BaseModel):
    external_customer_id: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    risk_score: Optional[float] = None
    metadata_fields: Dict[str, Any] = Field(default_factory=dict)


class CustomerCreate(CustomerBase):
    merchant_id: uuid.UUID


class CustomerRead(CustomerBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    merchant_id: uuid.UUID
    total_payments_count: int
    failed_payments_count: int
    recovered_payments_count: int
    created_at: datetime
    updated_at: datetime
