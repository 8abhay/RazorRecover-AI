import math
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from app.api.deps import get_event_service
from app.models.payment_event import EventProcessingStatus
from app.schemas.common import APIResponse, PaginatedResponse, PaginationMeta
from app.schemas.payment_event import (
    EventIngestResponse,
    PaymentEventCreate,
    PaymentEventRead,
)
from app.services.event_service import EventService

router = APIRouter(prefix="/events", tags=["Payment Events & Webhook Ingestion"])


@router.post(
    "/ingest",
    response_model=APIResponse[EventIngestResponse],
    status_code=status.HTTP_200_OK,
    summary="Ingest Payment Event (Idempotent)",
    description="Ingests a payment event/webhook payload. Duplicate requests sharing the same idempotency_key are detected and safely skipped without duplicate processing.",
)
async def ingest_event(
    event_data: PaymentEventCreate,
    service: EventService = Depends(get_event_service),
) -> APIResponse[EventIngestResponse]:
    result = await service.ingest_event(event_data)
    return APIResponse(
        success=True,
        message=result.message,
        data=result,
    )


@router.get(
    "",
    response_model=PaginatedResponse[PaymentEventRead],
    summary="List Payment Events",
)
async def list_events(
    merchant_id: Optional[uuid.UUID] = Query(None, description="Filter by Merchant ID"),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    processing_status: Optional[EventProcessingStatus] = Query(None, description="Filter by status"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    service: EventService = Depends(get_event_service),
) -> PaginatedResponse[PaymentEventRead]:
    skip = (page - 1) * page_size
    items, total_count = await service.list_events(
        merchant_id=merchant_id,
        event_type=event_type,
        processing_status=processing_status,
        skip=skip,
        limit=page_size,
    )
    
    total_pages = math.ceil(total_count / page_size) if total_count > 0 else 0

    return PaginatedResponse(
        items=[PaymentEventRead.model_validate(item) for item in items],
        pagination=PaginationMeta(
            page=page,
            page_size=page_size,
            total_count=total_count,
            total_pages=total_pages,
        ),
    )
