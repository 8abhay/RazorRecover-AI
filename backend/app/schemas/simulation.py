import uuid
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class SimulationBatchRequest(BaseModel):
    merchant_id: Optional[uuid.UUID] = Field(
        default=None,
        description="Target merchant ID. If omitted, uses or creates a deterministic demo merchant."
    )
    count: int = Field(
        default=100,
        ge=10,
        le=200,
        description="Number of synthetic failed payment records to simulate (recommended: 100–200)"
    )
    seed: int = Field(
        default=42,
        description="Deterministic random seed for reproducible synthetic generation"
    )


class ActionBreakdownItem(BaseModel):
    count: int
    total_revenue: float
    recovered_revenue: float
    successful_recoveries: int
    recovery_rate: float


class FailureCodeBreakdownItem(BaseModel):
    count: int
    total_revenue: float
    recovered_revenue: float
    successful_recoveries: int
    recovery_rate: float


class SimulationBatchResponse(BaseModel):
    """
    Structured outcome of the batch recovery simulation.
    Clearly marked as SYNTHETIC_SIMULATION.
    """
    # Simulation Identity & Mode Flags
    simulation: bool = Field(
        default=True,
        description="Identifies that results are derived from synthetic simulation"
    )
    mode: str = Field(
        default="SYNTHETIC_SIMULATION",
        description="Simulation execution mode"
    )
    seed: int = Field(
        ...,
        description="Random seed used for deterministic data generation"
    )
    batch_id: str = Field(
        ...,
        description="Unique execution identifier for this simulation batch"
    )
    total_records: int = Field(
        ...,
        description="Total synthetic failed-payment records evaluated"
    )

    # Core Measured Revenue Recovery Metrics
    total_failed_revenue: float = Field(
        ...,
        description="Sum of all failed transaction amounts evaluated"
    )
    revenue_at_risk: float = Field(
        ...,
        description="Total failed revenue exposed to churn risk"
    )
    recovered_revenue: float = Field(
        ...,
        description="Sum of transaction revenue successfully recovered via executed actions"
    )
    unrecovered_revenue: float = Field(
        ...,
        description="Remaining failed revenue unrecovered (at risk or abandoned)"
    )
    recovery_rate: float = Field(
        ...,
        description="Ratio of recovered revenue to total failed revenue (0.0000 - 1.0000)"
    )
    recovery_rate_percentage: float = Field(
        ...,
        description="Percentage of revenue recovered (0.00% - 100.00%)"
    )

    # Governance & Policy Verdicts
    successful_recoveries: int = Field(
        ...,
        description="Count of payments successfully recovered"
    )
    blocked_actions: int = Field(
        ...,
        description="Count of agent actions blocked by merchant safety policies"
    )
    human_approvals: int = Field(
        ...,
        description="Count of actions routed to manual human approval"
    )

    # Dimensional Breakdowns
    breakdown_by_action: Dict[str, Any] = Field(
        ...,
        description="Performance metrics broken down by recovery action type"
    )
    breakdown_by_failure_code: Dict[str, Any] = Field(
        ...,
        description="Performance metrics broken down by payment gateway failure code"
    )
    breakdown: Dict[str, Any] = Field(
        ...,
        description="Consolidated nested breakdown object supporting by_action and by_failure_code"
    )

    model_config = {
        "populate_by_name": True,
        "extra": "allow"
    }
