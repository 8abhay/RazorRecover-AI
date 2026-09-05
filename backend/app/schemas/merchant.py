import uuid
from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict, Field


class MerchantBase(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    slug: str = Field(min_length=2, max_length=100)
    is_active: bool = True
    config: Dict[str, Any] = Field(default_factory=dict)


class MerchantCreate(MerchantBase):
    api_key: Optional[str] = None
    webhook_secret: Optional[str] = None


class MerchantUpdate(BaseModel):
    name: Optional[str] = None
    is_active: Optional[bool] = None
    config: Optional[Dict[str, Any]] = None


class MerchantRead(MerchantBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
