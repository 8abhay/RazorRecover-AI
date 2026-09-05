import uuid
from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict, Field


class AuditLogBase(BaseModel):
    actor_type: str = Field(min_length=1, max_length=50)
    actor_id: Optional[str] = None
    action: str = Field(min_length=1, max_length=100)
    entity_type: str = Field(min_length=1, max_length=100)
    entity_id: Optional[str] = None
    model_version: Optional[str] = None
    decision_metadata: Dict[str, Any] = Field(default_factory=dict)


class AuditLogCreate(AuditLogBase):
    merchant_id: Optional[uuid.UUID] = None


class AuditLogRead(AuditLogBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    merchant_id: Optional[uuid.UUID] = None
    created_at: datetime
