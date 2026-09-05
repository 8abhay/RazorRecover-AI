import math
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from app.api.deps import get_payment_service
from app.models.payment import PaymentStatus
from app.schemas.common import APIResponse, PaginatedResponse, PaginationMeta
from app.schemas.payment import (
    PaymentCreate,
    PaymentFilterParams,
    PaymentRead,
    PaymentUpdate,
)
from app.services.payment_service import PaymentService

router = APIRouter(prefix="/payments", tags=["Payments & Recovery State"])


@router.get(
    "",
    response_model=PaginatedResponse[PaymentRead],
    summary="Query Payments",
)
async def list_payments(
    merchant_id: Optional[uuid.UUID] = Query(None),
    status_filter: Optional[PaymentStatus] = Query(None, alias="status"),
    payment_method: Optional[str] = Query(None),
    failure_code: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    service: PaymentService = Depends(get_payment_service),
) -> PaginatedResponse[PaymentRead]:
    filters = PaymentFilterParams(
        merchant_id=merchant_id,
        status=status_filter,
        payment_method=payment_method,
        failure_code=failure_code,
        page=page,
        page_size=page_size,
    )
    items, total_count = await service.list_payments(filters)
    total_pages = math.ceil(total_count / page_size) if total_count > 0 else 0

    return PaginatedResponse(
        items=[PaymentRead.model_validate(item) for item in items],
        pagination=PaginationMeta(
            page=page,
            page_size=page_size,
            total_count=total_count,
            total_pages=total_pages,
        ),
    )


@router.get(
    "/{payment_id}",
    response_model=APIResponse[PaymentRead],
    summary="Get Payment By ID",
)
async def get_payment(
    payment_id: uuid.UUID,
    service: PaymentService = Depends(get_payment_service),
) -> APIResponse[PaymentRead]:
    payment = await service.get_payment_by_id(payment_id)
    return APIResponse(
        success=True,
        data=PaymentRead.model_validate(payment),
    )


@router.post(
    "",
    response_model=APIResponse[PaymentRead],
    status_code=status.HTTP_201_CREATED,
    summary="Register Payment Record",
)
async def create_payment(
    data: PaymentCreate,
    service: PaymentService = Depends(get_payment_service),
) -> APIResponse[PaymentRead]:
    created = await service.create_payment(data)
    return APIResponse(
        success=True,
        message="Payment created successfully",
        data=PaymentRead.model_validate(created),
    )
