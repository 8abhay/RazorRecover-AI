import uuid
from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class RecoveryActionType(str, Enum):
    SMART_AUTO_RETRY = "smart_auto_retry"
    COMMUNICATION_WHATSAPP = "communication_whatsapp"
    COMMUNICATION_SMS = "communication_sms"
    COMMUNICATION_EMAIL = "communication_email"
    GATEWAY_FAILOVER = "gateway_failover"
    ROUTING_SWITCH = "routing_switch"
    HUMAN_APPROVAL = "human_approval"
    ABANDON_IRRECOVERABLE = "abandon_irrecoverable"


class AgentInputState(BaseModel):
    """
    Typed input state passed to LangGraph agent decision engine.
    """
    payment_id: uuid.UUID
    merchant_id: uuid.UUID
    customer_id: Optional[uuid.UUID] = None
    amount: float
    currency: str
    payment_method: Optional[str] = None
    failure_code: Optional[str] = None
    failure_reason: Optional[str] = None
    historical_recovery_rate: Optional[float] = None
    retry_count: int = 0
    raw_event_payload: Dict[str, Any] = Field(default_factory=dict)


class AgentDecision(BaseModel):
    """
    Output contract of the Agentic AI Decision Engine:
    Input State -> Reasoning/Decision -> Selected Action + Explanation + Confidence
    """
    decision_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    payment_id: uuid.UUID
    selected_action: RecoveryActionType
    reasoning_steps: List[str] = Field(
        default_factory=list,
        description="Structured chain-of-thought rationale for explainability",
    )
    explanation: str = Field(
        description="Human-readable business explanation of why this action was selected",
    )
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="Agent confidence in selected recovery action",
    )
    expected_recoverable_revenue: Optional[float] = None
    recommended_delay_seconds: int = 0
    model_version: str = "agent-core-v1-contract"
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AgenticEngineContract(ABC):
    """
    Abstract interface for future LangGraph agent implementation.
    """

    @abstractmethod
    async def evaluate_recovery(self, state: AgentInputState) -> AgentDecision:
        """
        Executes reasoning graph and selects optimal recovery action.
        """
        pass
