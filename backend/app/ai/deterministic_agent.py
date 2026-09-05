from typing import Dict, List
from app.ai.contracts import AgenticEngineContract, AgentInputState, AgentDecision, RecoveryActionType
from app.ml.contracts import MLFeatureVector, MLPredictionResult
from app.ml.deterministic_v1_model import DeterministicV1Model
from app.policies.contracts import PolicyEvaluationRequest, PolicyVerdict
from app.policies.safety_policy_enforcer import SafetyPolicyEnforcerV1


class DeterministicV1Agent(AgenticEngineContract):
    """
    Deterministic V1 implementation of AgenticEngineContract.
    
    Uses rule-based decision tree with recovery probability from DeterministicV1Model:
    - High probability + low retry_count + recoverable failure → RETRY
    - High probability + high retry_count + customer contact → SMS/WhatsApp
    - Low probability + high retry_count → NO_ACTION
    - System-wide failures → GATEWAY_FAILOVER
    - High amount + high probability → HUMAN_APPROVAL
    """
    
    def __init__(self):
        self.probability_model = DeterministicV1Model()
        self.policy_enforcer = SafetyPolicyEnforcerV1()
    
    async def evaluate_recovery(self, state: AgentInputState) -> AgentDecision:
        """
        Execute decision tree to select optimal recovery action.
        
        Decision Tree:
        1. Calculate recovery probability using ML model
        2. Apply decision rules based on probability, failure_code, retry_count, amount
        3. SAFETY POLICY CHECK - Never bypass policy
        4. Generate reasoning steps for explainability
        5. Return decision with confidence
        """
        # Step 1: Calculate recovery probability
        features = self._state_to_features(state)
        prediction = self.probability_model.predict_recovery_probability(features)
        
        # Step 2: Apply decision tree
        action, reasoning_steps, confidence = self._apply_decision_tree(
            state, prediction
        )
        
        # Step 3: SAFETY POLICY CHECK - Agent must NEVER bypass policy
        policy_request = self._state_to_policy_request(state, action, confidence)
        policy_result = await self.policy_enforcer.evaluate_action(policy_request)
        
        # Adjust action based on policy verdict
        if policy_result.verdict == PolicyVerdict.BLOCK:
            # Policy blocks the action completely
            reasoning_steps.append("POLICY ENFORCEMENT: Action blocked by safety policy")
            reasoning_steps.append(f"Violated rules: {', '.join(policy_result.violated_rules)}")
            reasoning_steps.append(f"Policy reason: {policy_result.reason}")
            action = RecoveryActionType.ABANDON_IRRECOVERABLE
            confidence = 0.0  # No confidence when blocked by policy
        elif policy_result.verdict == PolicyVerdict.REQUIRE_HUMAN_APPROVAL:
            # Policy requires human approval
            reasoning_steps.append("POLICY ENFORCEMENT: Human approval required by safety policy")
            reasoning_steps.append(f"Violated rules: {', '.join(policy_result.violated_rules)}")
            reasoning_steps.append(f"Policy reason: {policy_result.reason}")
            action = RecoveryActionType.HUMAN_APPROVAL
            confidence = confidence * 0.5  # Reduce confidence when overridden by policy
        else:
            # Policy allows the action
            reasoning_steps.append("POLICY ENFORCEMENT: Action approved by safety policy")
        
        # Step 4: Build decision result
        return AgentDecision(
            payment_id=state.payment_id,
            selected_action=action,
            reasoning_steps=reasoning_steps,
            explanation=self._generate_explanation(action, prediction, state, policy_result),
            confidence=confidence,
            expected_recoverable_revenue=state.amount * prediction.recovery_probability if action != RecoveryActionType.ABANDON_IRRECOVERABLE else None,
            recommended_delay_seconds=self._calculate_delay(action, state),
            model_version="deterministic-v1-agent",
            metadata={
                "recovery_probability": prediction.recovery_probability,
                "model_confidence": prediction.confidence,
                "ml_model_version": prediction.model_version,
                "policy_verdict": policy_result.verdict.value,
                "policy_version": policy_result.policy_version,
                "policy_violated_rules": policy_result.violated_rules,
                "policy_reason": policy_result.reason,
            }
        )
    
    def _state_to_policy_request(self, state: AgentInputState, action: RecoveryActionType, confidence: float) -> PolicyEvaluationRequest:
        """Convert AgentInputState to PolicyEvaluationRequest."""
        return PolicyEvaluationRequest(
            merchant_id=str(state.merchant_id),
            payment_id=str(state.payment_id),
            proposed_action=action,
            amount=state.amount,
            currency=state.currency,
            retry_count=state.retry_count,
            agent_confidence=confidence,
            # These would be populated from merchant/customer data in production
            last_retry_timestamp=None,  # Would need payment event history
            retry_cooldown_seconds=300,  # Default 5 minutes
            high_value_threshold=10000.0,  # Default threshold
        )
    
    def _state_to_features(self, state: AgentInputState) -> MLFeatureVector:
        """Convert AgentInputState to MLFeatureVector."""
        return MLFeatureVector(
            payment_amount=state.amount,
            currency=state.currency,
            payment_method=state.payment_method or "",
            failure_code=state.failure_code or "",
            customer_lifetime_success_rate=state.historical_recovery_rate or 0.0,
            customer_total_transactions=0,  # Would need customer data
            attempt_hour_of_day=0,  # Would need timestamp
            attempt_day_of_week=0,  # Would need timestamp
            retry_count=state.retry_count,
        )
    
    def _apply_decision_tree(self, state: AgentInputState, prediction: MLPredictionResult) -> tuple[RecoveryActionType, List[str], float]:
        """
        Apply decision tree logic to select action.
        
        Returns (action, reasoning_steps, confidence)
        """
        reasoning_steps = []
        probability = prediction.recovery_probability
        confidence = prediction.confidence
        
        # Rule 1: System-wide failures → Gateway Failover
        if self._is_system_wide_failure(state.failure_code):
            reasoning_steps.append("Detected system-wide failure (network/processor error)")
            reasoning_steps.append(f"Recovery probability: {probability:.2f}")
            reasoning_steps.append("Action: Switch to backup gateway")
            return RecoveryActionType.GATEWAY_FAILOVER, reasoning_steps, confidence * 0.8
        
        # Rule 2: High probability + low retry_count → Smart Auto Retry
        if probability > 0.7 and state.retry_count < 2:
            reasoning_steps.append(f"High recovery probability: {probability:.2f}")
            reasoning_steps.append(f"Low retry count: {state.retry_count}")
            reasoning_steps.append("Failure code indicates recoverable issue")
            reasoning_steps.append("Action: Smart auto-retry with exponential backoff")
            return RecoveryActionType.SMART_AUTO_RETRY, reasoning_steps, confidence
        
        # Rule 3: High probability + high retry_count + customer contact → Communication
        if probability > 0.6 and state.retry_count >= 2:
            reasoning_steps.append(f"Moderate-high recovery probability: {probability:.2f}")
            reasoning_steps.append(f"High retry count: {state.retry_count}")
            reasoning_steps.append("Customer contact available for intervention")
            
            # Prefer WhatsApp over SMS if amount is significant
            if state.amount > 1000:
                reasoning_steps.append(f"Significant amount: {state.amount}")
                reasoning_steps.append("Action: WhatsApp notification for higher engagement")
                return RecoveryActionType.COMMUNICATION_WHATSAPP, reasoning_steps, confidence * 0.9
            else:
                reasoning_steps.append(f"Moderate amount: {state.amount}")
                reasoning_steps.append("Action: SMS notification for quick intervention")
                return RecoveryActionType.COMMUNICATION_SMS, reasoning_steps, confidence * 0.85
        
        # Rule 4: High amount + high probability → Human Approval
        if state.amount > 10000 and probability > 0.5:
            reasoning_steps.append(f"High-value transaction: {state.amount}")
            reasoning_steps.append(f"Recovery probability: {probability:.2f}")
            reasoning_steps.append("Manual review required for large amounts")
            reasoning_steps.append("Action: Human approval for decision")
            return RecoveryActionType.HUMAN_APPROVAL, reasoning_steps, confidence * 0.7
        
        # Rule 5: Low probability + high retry_count → No Action
        if probability < 0.3 and state.retry_count >= 3:
            reasoning_steps.append(f"Low recovery probability: {probability:.2f}")
            reasoning_steps.append(f"High retry count: {state.retry_count}")
            reasoning_steps.append("Failure code indicates structural issue")
            reasoning_steps.append("Action: Abandon as irrecoverable")
            return RecoveryActionType.ABANDON_IRRECOVERABLE, reasoning_steps, confidence * 0.6
        
        # Rule 6: Moderate probability + low retry_count → Retry
        if 0.3 <= probability <= 0.7 and state.retry_count < 2:
            reasoning_steps.append(f"Moderate recovery probability: {probability:.2f}")
            reasoning_steps.append(f"Low retry count: {state.retry_count}")
            reasoning_steps.append("Attempt recovery with monitoring")
            reasoning_steps.append("Action: Smart auto-retry with increased monitoring")
            return RecoveryActionType.SMART_AUTO_RETRY, reasoning_steps, confidence * 0.75
        
        # Default: Human Approval for uncertain cases
        reasoning_steps.append(f"Uncertain recovery scenario (probability: {probability:.2f})")
        reasoning_steps.append("Request human review for decision")
        reasoning_steps.append("Action: Human approval for safety")
        return RecoveryActionType.HUMAN_APPROVAL, reasoning_steps, confidence * 0.5
    
    def _is_system_wide_failure(self, failure_code: str) -> bool:
        """Check if failure code indicates system-wide issue."""
        if not failure_code:
            return False
        
        system_wide_codes = ['NETWORK_ERROR', 'PROCESSOR_ERROR', 'TIMEOUT', 'UNAVAILABLE']
        return any(code in failure_code.upper() for code in system_wide_codes)
    
    def _generate_explanation(self, action: RecoveryActionType, prediction: MLPredictionResult, state: AgentInputState, policy_result=None) -> str:
        """Generate human-readable explanation."""
        prob_pct = prediction.recovery_probability * 100
        
        explanation = f"Based on {prediction.model_version}, the recovery probability is {prob_pct:.1f}%"
        
        # Add policy enforcement information if available
        if policy_result and policy_result.verdict != PolicyVerdict.ALLOW:
            explanation += f". {policy_result.reason}"
        
        if action == RecoveryActionType.SMART_AUTO_RETRY:
            explanation += f". The system will attempt an automatic retry with {state.retry_count + 1} attempt(s)."
        elif action == RecoveryActionType.COMMUNICATION_SMS:
            explanation += f". SMS notification will be sent to the customer to resolve the issue."
        elif action == RecoveryActionType.COMMUNICATION_WHATSAPP:
            explanation += f". WhatsApp notification will be sent for higher engagement with the {state.amount} {state.currency} transaction."
        elif action == RecoveryActionType.GATEWAY_FAILOVER:
            explanation += f". Switching to backup gateway due to system-wide failure ({state.failure_code})."
        elif action == RecoveryActionType.HUMAN_APPROVAL:
            explanation += f". Manual review required for the {state.amount} {state.currency} transaction."
        elif action == RecoveryActionType.ABANDON_IRRECOVERABLE:
            explanation += f". Transaction marked as irrecoverable after {state.retry_count} failed attempts."
        
        return explanation
    
    def _calculate_delay(self, action: RecoveryActionType, state: AgentInputState) -> int:
        """Calculate recommended delay before action execution."""
        # Exponential backoff for retries
        if action == RecoveryActionType.SMART_AUTO_RETRY:
            return min(3600, 30 * (2 ** state.retry_count))  # 30s, 60s, 120s, 240s, etc.
        
        # Immediate for communication
        if action in [RecoveryActionType.COMMUNICATION_SMS, RecoveryActionType.COMMUNICATION_WHATSAPP]:
            return 0
        
        # Longer delay for human approval
        if action == RecoveryActionType.HUMAN_APPROVAL:
            return 300  # 5 minutes
        
        # No delay for other actions
        return 0