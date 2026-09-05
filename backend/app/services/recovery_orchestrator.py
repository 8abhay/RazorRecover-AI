import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.logging import get_logger
from app.core.exceptions import NotFoundException, RecoverableException
from app.models.payment import Payment, PaymentStatus
from app.models.customer import Customer
from app.models.recovery_action import (
    RecoveryAction, RecoveryActionType, RecoveryExecutionStatus, 
    RecoveryOutcome
)
from app.ai.contracts import AgentInputState, AgentDecision, RecoveryActionType as AgentActionType
from app.ai.deterministic_agent import DeterministicV1Agent
from app.policies.contracts import PolicyEvaluationRequest, PolicyVerdict
from app.policies.safety_policy_enforcer import SafetyPolicyEnforcerV1
from app.repositories.payment_repo import PaymentRepository
from app.repositories.event_repo import PaymentEventRepository
from app.services.audit_service import AuditService
from app.services.base import BaseService
from app.services.recovery_executor import get_executor

logger = get_logger(__name__)


class RecoveryOrchestrator(BaseService):
    """
    Orchestrates the complete recovery decision pipeline for failed payments.
    
    Pipeline:
    1. Load payment and customer context
    2. Calculate recovery probability (ML predictor)
    3. Generate agent decision
    4. Enforce safety policy
    5. Execute allowed action
    6. Record recovery action
    7. Audit everything
    8. Return structured result
    """
    
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)
        self.payment_repo = PaymentRepository(session)
        self.event_repo = PaymentEventRepository(session)
        self.audit_service = AuditService(session)
        self.agent = DeterministicV1Agent()
        self.policy_enforcer = SafetyPolicyEnforcerV1()
    
    async def process_failed_payment(
        self,
        payment_id: uuid.UUID,
        event_id: Optional[str] = None,
        execution_mode: str = "simulation"
    ) -> Dict[str, Any]:
        """
        Process a failed payment through the complete recovery pipeline.
        
        Args:
            payment_id: ID of the failed payment
            event_id: Optional event ID that triggered this processing
            execution_mode: "simulation" or "production"
        
        Returns:
            Structured result containing recovery action and outcome
        """
        try:
            # Step 1: Load payment context
            payment = await self._load_payment(payment_id)
            customer = await self._load_customer(payment.customer_id)
            
            # Step 2: Calculate recovery probability
            ml_result = await self._calculate_recovery_probability(payment, customer)
            
            # Step 3: Generate agent decision
            agent_decision = await self._generate_agent_decision(payment, customer, ml_result)
            
            # Step 4: Enforce safety policy
            policy_result = await self._enforce_safety_policy(payment, agent_decision)
            
            # Step 5: Execute allowed action
            execution_result = await self._execute_recovery_action(
                payment, agent_decision, policy_result, execution_mode
            )
            
            # Step 6: Record recovery action
            recovery_action = await self._record_recovery_action(
                payment, customer, agent_decision, policy_result, 
                execution_result, ml_result, execution_mode
            )
            
            # Step 7: Audit everything
            await self._audit_recovery_pipeline(
                payment, event_id, agent_decision, policy_result, 
                execution_result, recovery_action
            )
            
            # Step 8: Return structured result
            return self._build_result(
                payment, recovery_action, agent_decision, policy_result, execution_result
            )
            
        except Exception as e:
            logger.error(f"Recovery pipeline failed for payment {payment_id}: {str(e)}")
            await self._audit_pipeline_failure(payment_id, event_id, str(e))
            raise RecoverableException(f"Recovery pipeline failed: {str(e)}")
    
    async def _load_payment(self, payment_id: uuid.UUID) -> Payment:
        """Load payment and validate it's failed."""
        payment = await self.payment_repo.get_by_id(payment_id)
        if not payment:
            raise NotFoundException(f"Payment {payment_id} not found")
        
        if payment.status != PaymentStatus.FAILED:
            logger.warning(f"Payment {payment_id} is not in FAILED status (current: {payment.status})")
        
        return payment
    
    async def _load_customer(self, customer_id: Optional[uuid.UUID]) -> Optional[Customer]:
        """Load customer context if available."""
        if not customer_id:
            return None
        return await self.session.get(Customer, customer_id)
    
    async def _calculate_recovery_probability(
        self, 
        payment: Payment, 
        customer: Optional[Customer]
    ) -> Dict[str, Any]:
        """Calculate recovery probability using ML predictor."""
        try:
            # Use the agent's internal probability model
            features = self._build_ml_features(payment, customer)
            prediction = self.agent.probability_model.predict_recovery_probability(features)
            
            return {
                "recovery_probability": float(prediction.recovery_probability),
                "confidence": float(prediction.confidence),
                "model_version": prediction.model_version,
                "feature_importances": prediction.feature_importances
            }
        except Exception as e:
            logger.error(f"ML prediction failed: {str(e)}")
            # Fail safely with conservative default
            return {
                "recovery_probability": 0.5,
                "confidence": 0.0,
                "model_version": "fallback",
                "feature_importances": {},
                "error": str(e)
            }
    
    def _build_ml_features(
        self, 
        payment: Payment, 
        customer: Optional[Customer]
    ) -> Any:
        """Build ML feature vector from payment and customer data."""
        from app.ml.contracts import MLFeatureVector
        
        # Calculate customer success rate if customer data available
        success_rate = 0.0
        total_transactions = 0
        if customer:
            total = customer.total_payments_count
            if total > 0:
                success_rate = (customer.recovered_payments_count / total)
            total_transactions = total
        
        return MLFeatureVector(
            payment_amount=float(payment.amount),
            currency=payment.currency,
            payment_method=payment.payment_method or "",
            failure_code=payment.failure_code or "",
            customer_lifetime_success_rate=success_rate,
            customer_total_transactions=total_transactions,
            attempt_hour_of_day=0,  # Would need timestamp from event
            attempt_day_of_week=0,   # Would need timestamp from event
            retry_count=payment.retry_count,
        )
    
    async def _generate_agent_decision(
        self,
        payment: Payment,
        customer: Optional[Customer],
        ml_result: Dict[str, Any]
    ) -> AgentDecision:
        """Generate agent decision using the AI engine."""
        try:
            agent_state = AgentInputState(
                payment_id=payment.id,
                merchant_id=payment.merchant_id,
                customer_id=payment.customer_id,
                amount=float(payment.amount),
                currency=payment.currency,
                payment_method=payment.payment_method,
                failure_code=payment.failure_code,
                failure_reason=payment.failure_reason,
                retry_count=payment.retry_count,
                historical_recovery_rate=ml_result.get("recovery_probability", 0.5),
                raw_event_payload={}
            )
            
            decision = await self.agent.evaluate_recovery(agent_state)
            return decision
            
        except Exception as e:
            logger.error(f"Agent decision failed: {str(e)}")
            # Fail safely with conservative decision
            return AgentDecision(
                payment_id=payment.id,
                selected_action=AgentActionType.HUMAN_APPROVAL,
                reasoning_steps=["Agent decision failed", f"Error: {str(e)}"],
                explanation="Agent decision failed, defaulting to human approval for safety",
                confidence=0.0,
                expected_recoverable_revenue=None,
                recommended_delay_seconds=0,
                model_version="fallback",
                metadata={"error": str(e)}
            )
    
    async def _enforce_safety_policy(
        self,
        payment: Payment,
        agent_decision: AgentDecision
    ) -> Dict[str, Any]:
        """Enforce safety policy on the agent decision."""
        try:
            # The agent already enforces policy internally, but we verify here
            # for additional safety and audit trail
            policy_request = PolicyEvaluationRequest(
                merchant_id=str(payment.merchant_id),
                payment_id=str(payment.id),
                proposed_action=agent_decision.selected_action,
                amount=float(payment.amount),
                currency=payment.currency,
                retry_count=payment.retry_count,
                agent_confidence=agent_decision.confidence,
                # These would come from merchant/customer data
                last_retry_timestamp=None,
                retry_cooldown_seconds=300,
                high_value_threshold=10000.0
            )
            
            policy_result = await self.policy_enforcer.evaluate_action(policy_request)
            
            return {
                "verdict": policy_result.verdict.value,
                "violated_rules": policy_result.violated_rules,
                "reason": policy_result.reason,
                "policy_version": policy_result.policy_version,
                "applied_constraints": policy_result.applied_constraints
            }
            
        except Exception as e:
            logger.error(f"Policy enforcement failed: {str(e)}")
            # Fail safely with block verdict
            return {
                "verdict": PolicyVerdict.BLOCK.value,
                "violated_rules": ["POLICY_ENFORCEMENT_FAILED"],
                "reason": f"Policy enforcement failed: {str(e)}",
                "policy_version": "fallback",
                "applied_constraints": {},
                "error": str(e)
            }
    
    async def _execute_recovery_action(
        self,
        payment: Payment,
        agent_decision: AgentDecision,
        policy_result: Dict[str, Any],
        execution_mode: str
    ) -> Dict[str, Any]:
        """Execute the recovery action if allowed by policy."""
        policy_verdict = policy_result.get("verdict")
        
        if policy_verdict == PolicyVerdict.BLOCK.value:
            return {
                "executed": False,
                "outcome": RecoveryOutcome.POLICY_BLOCKED,
                "error": f"Action blocked by policy: {policy_result.get('reason')}"
            }
        
        if policy_verdict == PolicyVerdict.REQUIRE_HUMAN_APPROVAL.value:
            # Human approval actions don't execute automatically
            if agent_decision.selected_action == AgentActionType.HUMAN_APPROVAL:
                return {
                    "executed": False,
                    "outcome": RecoveryOutcome.PENDING_MANUAL_REVIEW,
                    "message": "Action requires human review"
                }
            else:
                # Policy forced human approval
                return {
                    "executed": False,
                    "outcome": RecoveryOutcome.POLICY_BLOCKED,
                    "error": f"Policy requires human approval: {policy_result.get('reason')}"
                }
        
        # Use the executor to perform the action
        executor = get_executor(execution_mode)
        
        context = {
            "payment_id": str(payment.id),
            "amount": float(payment.amount),
            "currency": payment.currency,
            "merchant_id": str(payment.merchant_id),
            "customer_id": str(payment.customer_id) if payment.customer_id else None,
            "failure_code": payment.failure_code,
            "retry_count": payment.retry_count
        }
        
        return await executor.execute(
            agent_decision.selected_action,
            payment.id,
            context
        )
    
    async def _record_recovery_action(
        self,
        payment: Payment,
        customer: Optional[Customer],
        agent_decision: AgentDecision,
        policy_result: Dict[str, Any],
        execution_result: Dict[str, Any],
        ml_result: Dict[str, Any],
        execution_mode: str
    ) -> RecoveryAction:
        """Record the recovery action in the database."""
        
        # Map agent action type to model action type
        action_type = agent_decision.selected_action.value
        
        # Determine execution status
        if execution_result.get("executed"):
            execution_status = RecoveryExecutionStatus.COMPLETED
        elif execution_result.get("outcome") == RecoveryOutcome.POLICY_BLOCKED:
            execution_status = RecoveryExecutionStatus.BLOCKED_BY_POLICY
        else:
            execution_status = RecoveryExecutionStatus.PENDING
        
        # Determine outcome
        outcome = execution_result.get("outcome")
        if isinstance(outcome, str):
            outcome_value = outcome
        else:
            outcome_value = outcome.value if outcome else None
        
        recovery_action = RecoveryAction(
            payment_id=payment.id,
            customer_id=payment.customer_id,
            action_type=action_type,
            recovery_probability=ml_result.get("recovery_probability"),
            confidence=agent_decision.confidence,
            policy_verdict=policy_result.get("verdict"),
            violated_rules=policy_result.get("violated_rules"),
            execution_status=execution_status,
            execution_mode=execution_mode,
            outcome=outcome_value,
            amount=float(payment.amount),
            expected_recoverable_revenue=agent_decision.expected_recoverable_revenue,
            recommended_delay_seconds=agent_decision.recommended_delay_seconds,
            executed_at=datetime.now(timezone.utc) if execution_result.get("executed") else None,
            reason=agent_decision.explanation,
            reasoning_steps={"steps": agent_decision.reasoning_steps},
            ml_model_version=ml_result.get("model_version"),
            agent_version=agent_decision.model_version,
            policy_version=policy_result.get("policy_version"),
            error_detail=execution_result.get("error"),
            metadata_fields={
                "feature_importances": ml_result.get("feature_importances", {}),
                "agent_metadata": agent_decision.metadata,
                "policy_constraints": policy_result.get("applied_constraints", {})
            }
        )
        
        self.session.add(recovery_action)
        if outcome_value == RecoveryOutcome.SUCCESS:
            payment.status = PaymentStatus.RECOVERED
        elif outcome_value == RecoveryOutcome.NO_OUTCOME and action_type == RecoveryActionType.ABANDON_IRRECOVERABLE:
            payment.status = PaymentStatus.ABANDONED

        await self.session.flush()
        await self.session.refresh(recovery_action)
        return recovery_action
    
    async def _audit_recovery_pipeline(
        self,
        payment: Payment,
        event_id: Optional[str],
        agent_decision: AgentDecision,
        policy_result: Dict[str, Any],
        execution_result: Dict[str, Any],
        recovery_action: RecoveryAction
    ) -> None:
        """Audit the complete recovery pipeline."""
        
        # Audit the recovery decision
        await self.audit_service.log_action(
            action="RECOVERY_DECISION_GENERATED",
            actor_type="AI_AGENT",
            entity_type="Payment",
            merchant_id=payment.merchant_id,
            entity_id=str(payment.id),
            model_version=agent_decision.model_version,
            decision_metadata={
                "event_id": str(event_id) if event_id else None,
                "recovery_action_id": str(recovery_action.id),
                "selected_action": agent_decision.selected_action.value,
                "recovery_probability": float(recovery_action.recovery_probability) if recovery_action.recovery_probability else None,
                "confidence": float(recovery_action.confidence) if recovery_action.confidence else None,
                "policy_verdict": policy_result.get("verdict"),
                "execution_status": recovery_action.execution_status,
                "outcome": recovery_action.outcome,
                "execution_mode": recovery_action.execution_mode
            }
        )
        
        # Audit the policy enforcement
        await self.audit_service.log_action(
            action="SAFETY_POLICY_ENFORCED",
            actor_type="SAFETY_POLICY",
            entity_type="RecoveryAction",
            merchant_id=payment.merchant_id,
            entity_id=str(recovery_action.id),
            model_version=policy_result.get("policy_version"),
            decision_metadata={
                "verdict": policy_result.get("verdict"),
                "violated_rules": policy_result.get("violated_rules"),
                "reason": policy_result.get("reason")
            }
        )
        
        # Audit the execution
        outcome_value = execution_result.get("outcome")
        if hasattr(outcome_value, 'value'):
            outcome_str = outcome_value.value
        else:
            outcome_str = str(outcome_value) if outcome_value else None
            
        await self.audit_service.log_action(
            action="RECOVERY_ACTION_EXECUTED",
            actor_type="EXECUTOR",
            entity_type="RecoveryAction",
            merchant_id=payment.merchant_id,
            entity_id=str(recovery_action.id),
            decision_metadata={
                "executed": execution_result.get("executed"),
                "outcome": outcome_str,
                "error": execution_result.get("error")
            }
        )
    
    async def _audit_pipeline_failure(
        self,
        payment_id: uuid.UUID,
        event_id: Optional[str],
        error_message: str
    ) -> None:
        """Audit pipeline failure."""
        await self.audit_service.log_action(
            action="RECOVERY_PIPELINE_FAILED",
            actor_type="SYSTEM",
            entity_type="Payment",
            entity_id=str(payment_id),
            decision_metadata={
                "event_id": event_id,
                "error": error_message
            }
        )
    
    def _build_result(
        self,
        payment: Payment,
        recovery_action: RecoveryAction,
        agent_decision: AgentDecision,
        policy_result: Dict[str, Any],
        execution_result: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Build structured result from the pipeline execution."""
        return {
            "payment_id": str(payment.id),
            "recovery_action_id": str(recovery_action.id),
            "selected_action": recovery_action.action_type,
            "recovery_probability": float(recovery_action.recovery_probability) if recovery_action.recovery_probability else None,
            "confidence": float(recovery_action.confidence) if recovery_action.confidence else None,
            "policy_verdict": recovery_action.policy_verdict,
            "execution_status": recovery_action.execution_status,
            "outcome": recovery_action.outcome,
            "execution_mode": recovery_action.execution_mode,
            "reason": recovery_action.reason,
            "agent_version": recovery_action.agent_version,
            "policy_version": recovery_action.policy_version,
            "ml_model_version": recovery_action.ml_model_version,
            "executed": execution_result.get("executed"),
            "expected_recoverable_revenue": float(recovery_action.expected_recoverable_revenue) if recovery_action.expected_recoverable_revenue else None,
            "recommended_delay_seconds": recovery_action.recommended_delay_seconds
        }