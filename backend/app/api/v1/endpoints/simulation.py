from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, status
from app.api.deps import get_simulation_service
from app.schemas.simulation import SimulationBatchRequest
from app.services.simulation_service import SimulationService

router = APIRouter(tags=["Simulation & Revenue Recovery"])


@router.post(
    "/simulate/batch",
    status_code=status.HTTP_200_OK,
    summary="Run Deterministic Batch Recovery Simulation",
    description="Executes a deterministic synthetic batch of failed payments through the end-to-end Step 3 pipeline (payment.failed -> ML -> Agent -> Policy -> Executor -> Outcome -> Audit) and returns measured revenue recovery totals.",
)
async def simulate_batch(
    request_data: Optional[SimulationBatchRequest] = None,
    service: SimulationService = Depends(get_simulation_service),
) -> Dict[str, Any]:
    params = request_data or SimulationBatchRequest()
    result = await service.run_batch_simulation(params)

    # Enrich with success flag and nested data container for universal client compatibility
    envelope = dict(result)
    envelope["success"] = True
    envelope["data"] = dict(result)
    return envelope


@router.post(
    "/batch",
    status_code=status.HTTP_200_OK,
    summary="Run Deterministic Batch Recovery Simulation (Alias)",
    description="Alias route when router is mounted with /simulate prefix.",
)
async def simulate_batch_alias(
    request_data: Optional[SimulationBatchRequest] = None,
    service: SimulationService = Depends(get_simulation_service),
) -> Dict[str, Any]:
    return await simulate_batch(request_data, service)
