import time
from typing import List, Dict, Any
from app.policies.contracts import SafetyPolicyEnforcer, PolicyEvaluationRequest, PolicyEvaluationResult, PolicyVerdict
from app.ai.contracts import RecoveryActionType


class SafetyPolicyEnforcerV1(SafetyPolicyEnforcer):
    """
    Concrete implementation of SafetyPolicyEnforcer with comprehensive safety rules.
    
    Safety Rules:
    1. Max retry limit: Prevents excessive retry attempts
    2. Retry cooldown: Enforces minimum time between retries
    3. SMS/WhatsApp opt-out protection: Respects customer communication preferences
    4. Discount/waiver cap: Limits financial concessions
    5. High-value payment → REQUIRE_HUMAN_APPROVAL: Manual review for large amounts
    6. Low-confidence → HUMAN_APPROVAL/BLOCK: Safety for uncertain decisions
    """
    
    def __init__(self):
        self.policy_version = "safety-policy-v1"
    
    async def evaluate_action(
        self,
        request: PolicyEvaluationRequest,
    ) -> PolicyEvaluationResult:
        """
        Evaluates the proposed recovery action against merchant safety rules.
        
        The agent must NEVER bypass policy - this is the final gatekeeper.
        Returns deterministic verdict with violated rules and explanation.
        """
        violated_rules: List[str] = []
        reasons: List[str] = []
        applied_constraints: Dict[str, Any] = {}
        
        # Rule 1: Max retry limit
        if not self._check_max_retry_limit(request, violated_rules, reasons, applied_constraints):
            return PolicyEvaluationResult(
                verdict=PolicyVerdict.BLOCK,
                violated_rules=violated_rules,
                reason=". ".join(reasons),
                applied_constraints=applied_constraints,
                policy_version=self.policy_version
            )
        
        # Rule 2: Retry cooldown
        if not self._check_retry_cooldown(request, violated_rules, reasons, applied_constraints):
            return PolicyEvaluationResult(
                verdict=PolicyVerdict.BLOCK,
                violated_rules=violated_rules,
                reason=". ".join(reasons),
                applied_constraints=applied_constraints,
                policy_version=self.policy_version
            )
        
        # Rule 3: SMS/WhatsApp opt-out protection
        if not self._check_communication_opt_out(request, violated_rules, reasons, applied_constraints):
            return PolicyEvaluationResult(
                verdict=PolicyVerdict.BLOCK,
                violated_rules=violated_rules,
                reason=". ".join(reasons),
                applied_constraints=applied_constraints,
                policy_version=self.policy_version
            )
        
        # Rule 4: Discount/waiver cap (if supported in action)
        if not self._check_discount_cap(request, violated_rules, reasons, applied_constraints):
            return PolicyEvaluationResult(
                verdict=PolicyVerdict.BLOCK,
                violated_rules=violated_rules,
                reason=". ".join(reasons),
                applied_constraints=applied_constraints,
                policy_version=self.policy_version
            )
        
        # Rule 5: High-value payment → REQUIRE_HUMAN_APPROVAL
        if not self._check_high_value_requirement(request, violated_rules, reasons, applied_constraints):
            return PolicyEvaluationResult(
                verdict=PolicyVerdict.REQUIRE_HUMAN_APPROVAL,
                violated_rules=violated_rules,
                reason=". ".join(reasons),
                applied_constraints=applied_constraints,
                policy_version=self.policy_version
            )
        
        # Rule 6: Low-confidence → HUMAN_APPROVAL/BLOCK
        confidence_result = self._check_confidence_threshold(request, violated_rules, reasons, applied_constraints)
        if confidence_result == "BLOCK":
            return PolicyEvaluationResult(
                verdict=PolicyVerdict.BLOCK,
                violated_rules=violated_rules,
                reason=". ".join(reasons),
                applied_constraints=applied_constraints,
                policy_version=self.policy_version
            )
        elif confidence_result == "REQUIRE_HUMAN_APPROVAL":
            return PolicyEvaluationResult(
                verdict=PolicyVerdict.REQUIRE_HUMAN_APPROVAL,
                violated_rules=violated_rules,
                reason=". ".join(reasons),
                applied_constraints=applied_constraints,
                policy_version=self.policy_version
            )
        
        # All rules passed - action is allowed
        return PolicyEvaluationResult(
            verdict=PolicyVerdict.ALLOW,
            violated_rules=[],
            reason="All safety rules passed. Action is allowed.",
            applied_constraints=applied_constraints,
            policy_version=self.policy_version
        )
    
    def _check_max_retry_limit(
        self,
        request: PolicyEvaluationRequest,
        violated_rules: List[str],
        reasons: List[str],
        applied_constraints: Dict[str, Any]
    ) -> bool:
        """
        Rule 1: Max retry limit - prevents excessive retry attempts.
        
        If retry_count >= merchant_max_retries, block retry actions.
        """
        if request.retry_count >= request.merchant_max_retries:
            # Only block retry-related actions, not communication or human approval
            retry_actions = [
                RecoveryActionType.SMART_AUTO_RETRY,
                RecoveryActionType.GATEWAY_FAILOVER,
                RecoveryActionType.ROUTING_SWITCH
            ]
            
            if request.proposed_action in retry_actions:
                violated_rules.append("MAX_RETRY_LIMIT")
                reasons.append(
                    f"Retry count ({request.retry_count}) exceeds merchant max retries ({request.merchant_max_retries}). "
                    f"Retry actions blocked after reaching limit."
                )
                applied_constraints["max_retries"] = request.merchant_max_retries
                return False
        
        return True
    
    def _check_retry_cooldown(
        self,
        request: PolicyEvaluationRequest,
        violated_rules: List[str],
        reasons: List[str],
        applied_constraints: Dict[str, Any]
    ) -> bool:
        """
        Rule 2: Retry cooldown - enforces minimum time between retries.
        
        If last retry was within cooldown period, block retry actions.
        """
        if request.last_retry_timestamp is not None:
            current_time = time.time()
            time_since_last_retry = current_time - request.last_retry_timestamp
            
            if time_since_last_retry < request.retry_cooldown_seconds:
                # Only block retry-related actions
                retry_actions = [
                    RecoveryActionType.SMART_AUTO_RETRY,
                    RecoveryActionType.GATEWAY_FAILOVER,
                    RecoveryActionType.ROUTING_SWITCH
                ]
                
                if request.proposed_action in retry_actions:
                    violated_rules.append("RETRY_COOLDOWN")
                    reasons.append(
                        f"Retry cooldown period not met. Last retry was {time_since_last_retry:.0f}s ago, "
                        f"but minimum cooldown is {request.retry_cooldown_seconds}s."
                    )
                    applied_constraints["retry_cooldown_seconds"] = request.retry_cooldown_seconds
                    applied_constraints["time_since_last_retry"] = time_since_last_retry
                    return False
        
        return True
    
    def _check_communication_opt_out(
        self,
        request: PolicyEvaluationRequest,
        violated_rules: List[str],
        reasons: List[str],
        applied_constraints: Dict[str, Any]
    ) -> bool:
        """
        Rule 3: SMS/WhatsApp opt-out protection - respects customer preferences.
        
        Block communication actions if customer has opted out.
        """
        communication_actions = [
            RecoveryActionType.COMMUNICATION_SMS,
            RecoveryActionType.COMMUNICATION_WHATSAPP,
            RecoveryActionType.COMMUNICATION_EMAIL
        ]
        
        if request.proposed_action in communication_actions:
            if request.proposed_action == RecoveryActionType.COMMUNICATION_SMS and request.customer_opted_out_sms:
                violated_rules.append("SMS_OPT_OUT")
                reasons.append("Customer has opted out of SMS communications. SMS action blocked.")
                applied_constraints["sms_opt_out"] = True
                return False
            
            if request.proposed_action == RecoveryActionType.COMMUNICATION_WHATSAPP and request.customer_opted_out_whatsapp:
                violated_rules.append("WHATSAPP_OPT_OUT")
                reasons.append("Customer has opted out of WhatsApp communications. WhatsApp action blocked.")
                applied_constraints["whatsapp_opt_out"] = True
                return False
        
        return True
    
    def _check_discount_cap(
        self,
        request: PolicyEvaluationRequest,
        violated_rules: List[str],
        reasons: List[str],
        applied_constraints: Dict[str, Any]
    ) -> bool:
        """
        Rule 4: Discount/waiver cap - limits financial concessions.
        
        This rule checks if any discount in the applied constraints exceeds merchant limit.
        Currently a placeholder as discount logic may be implemented in action execution.
        """
        # Check if discount constraint is being applied
        if "discount_percentage" in applied_constraints:
            discount_pct = applied_constraints["discount_percentage"]
            if discount_pct > request.merchant_max_discount_pct:
                violated_rules.append("DISCOUNT_CAP_EXCEEDED")
                reasons.append(
                    f"Discount percentage ({discount_pct}%) exceeds merchant max discount ({request.merchant_max_discount_pct}%). "
                    f"Action blocked."
                )
                return False
        
        return True
    
    def _check_high_value_requirement(
        self,
        request: PolicyEvaluationRequest,
        violated_rules: List[str],
        reasons: List[str],
        applied_constraints: Dict[str, Any]
    ) -> bool:
        """
        Rule 5: High-value payment → REQUIRE_HUMAN_APPROVAL.
        
        Automatically require human approval for high-value transactions.
        """
        if request.amount >= request.high_value_threshold:
            # Always require human approval for high-value, regardless of action
            # Unless the action is already human approval
            if request.proposed_action != RecoveryActionType.HUMAN_APPROVAL:
                violated_rules.append("HIGH_VALUE_REQUIRES_APPROVAL")
                reasons.append(
                    f"High-value transaction ({request.amount} {request.currency if hasattr(request, 'currency') else ''}) "
                    f"exceeds threshold ({request.high_value_threshold}). "
                    f"Manual human approval required for safety."
                )
                applied_constraints["high_value_threshold"] = request.high_value_threshold
                applied_constraints["transaction_amount"] = request.amount
                return False  # False = requires human approval
        
        return True
    
    def _check_confidence_threshold(
        self,
        request: PolicyEvaluationRequest,
        violated_rules: List[str],
        reasons: List[str],
        applied_constraints: Dict[str, Any]
    ) -> str:
        """
        Rule 6: Low-confidence → HUMAN_APPROVAL/BLOCK.
        
        Require human approval for low-confidence agent decisions.
        Very low confidence (<0.3) may block the action entirely.
        
        Returns: "ALLOW", "BLOCK", or "REQUIRE_HUMAN_APPROVAL"
        """
        LOW_CONFIDENCE_THRESHOLD = 0.5
        VERY_LOW_CONFIDENCE_THRESHOLD = 0.3
        
        if request.agent_confidence < LOW_CONFIDENCE_THRESHOLD:
            if request.agent_confidence < VERY_LOW_CONFIDENCE_THRESHOLD:
                # Very low confidence - block the action
                if request.proposed_action != RecoveryActionType.HUMAN_APPROVAL:
                    violated_rules.append("VERY_LOW_CONFIDENCE")
                    reasons.append(
                        f"Agent confidence ({request.agent_confidence:.2f}) is below safety threshold ({VERY_LOW_CONFIDENCE_THRESHOLD}). "
                        f"Action blocked due to high uncertainty."
                    )
                    applied_constraints["confidence_threshold"] = VERY_LOW_CONFIDENCE_THRESHOLD
                    applied_constraints["agent_confidence"] = request.agent_confidence
                    return "BLOCK"
            else:
                # Low confidence - require human approval
                if request.proposed_action != RecoveryActionType.HUMAN_APPROVAL:
                    violated_rules.append("LOW_CONFIDENCE")
                    reasons.append(
                        f"Agent confidence ({request.agent_confidence:.2f}) is below preferred threshold ({LOW_CONFIDENCE_THRESHOLD}). "
                        f"Human approval required for safety."
                    )
                    applied_constraints["confidence_threshold"] = LOW_CONFIDENCE_THRESHOLD
                    applied_constraints["agent_confidence"] = request.agent_confidence
                    return "REQUIRE_HUMAN_APPROVAL"
        
        return "ALLOW"