from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from app.ai.contracts import RecoveryActionType


class PolicyVerdict(str, Enum):
    ALLOW = "allow"
    BLOCK = "block"
    REQUIRE_HUMAN_APPROVAL = "require_human_approval"


class PolicyEvaluationRequest(BaseModel):
    """
    Contract for safety policy evaluation before executing recovery actions.
    """
    merchant_id: str
    payment_id: str
    proposed_action: RecoveryActionType
    amount: float
    currency: str = "INR"
    retry_count: int
    merchant_max_retries: int = 3
    merchant_max_discount_pct: float = 0.0
    customer_opted_out_sms: bool = False
    customer_opted_out_whatsapp: bool = False
    last_retry_timestamp: Optional[float] = None  # Unix timestamp for cooldown
    retry_cooldown_seconds: int = 300  # Default 5 minutes cooldown
    agent_confidence: float = 1.0  # Confidence from agent decision (0.0-1.0)
    high_value_threshold: float = 10000.0  # High-value payment threshold


class PolicyEvaluationResult(BaseModel):
    """
    Contract: Proposed Action -> Policy Evaluation -> ALLOW / BLOCK / REQUIRE_HUMAN_APPROVAL
    """
    verdict: PolicyVerdict
    violated_rules: List[str] = Field(default_factory=list)
    reason: str = Field(description="Deterministic explanation of policy decision")
    applied_constraints: Dict[str, Any] = Field(default_factory=dict)
    policy_version: str = "safety-policy-v1"


class SafetyPolicyEnforcer(ABC):
    """
    Abstract interface for merchant-defined safety policy evaluation.
    """

    @abstractmethod
    async def evaluate_action(
        self,
        request: PolicyEvaluationRequest,
    ) -> PolicyEvaluationResult:
        """
        Evaluates the proposed recovery action against merchant safety rules and rate limits.
        """
        pass
