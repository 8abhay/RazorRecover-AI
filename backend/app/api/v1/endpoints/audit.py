import math
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query
from app.api.deps import get_audit_service
from app.schemas.audit_log import AuditLogRead
from app.schemas.common import PaginatedResponse, PaginationMeta
from app.services.audit_service import AuditService

router = APIRouter(prefix="/audit", tags=["Compliance & Audit Trail"])


@router.get(
    "/logs",
    response_model=PaginatedResponse[AuditLogRead],
    summary="Query Immutable Audit Trail",
)
async def list_audit_logs(
    merchant_id: Optional[uuid.UUID] = Query(None),
    actor_type: Optional[str] = Query(None),
    action: Optional[str] = Query(None),
    entity_type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    service: AuditService = Depends(get_audit_service),
) -> PaginatedResponse[AuditLogRead]:
    skip = (page - 1) * page_size
    items, total_count = await service.list_audit_logs(
        merchant_id=merchant_id,
        actor_type=actor_type,
        action=action,
        entity_type=entity_type,
        skip=skip,
        limit=page_size,
    )
    total_pages = math.ceil(total_count / page_size) if total_count > 0 else 0

    return PaginatedResponse(
        items=[AuditLogRead.model_validate(item) for item in items],
        pagination=PaginationMeta(
            page=page,
            page_size=page_size,
            total_count=total_count,
            total_pages=total_pages,
        ),
    )
