from typing import Dict
from app.ml.contracts import RecoveryProbabilityModel, MLFeatureVector, MLPredictionResult


class DeterministicV1Model(RecoveryProbabilityModel):
    """
    Deterministic V1 heuristic implementation of RecoveryProbabilityModel.
    
    Uses rule-based logic to calculate recovery probability based on:
    - Failure code analysis
    - Payment amount ranges
    - Retry count penalties
    - Customer historical success rate
    - Payment method characteristics
    - Temporal patterns (hour of day, day of week)
    
    This is NOT a trained ML model - it's a deterministic heuristic
    that will be replaced by XGBoost in future iterations.
    """
    
    # Known recoverable failure codes (based on payment gateway knowledge)
    RECOVERABLE_FAILURE_CODES = {
        'TIMEDOUT', 'INSUFFICIENT_FUNDS', 'CARD_DECLINED', 
        'BANK_DECLINED', 'NETWORK_ERROR', 'PROCESSOR_ERROR',
        'AUTHENTICATION_FAILED', '3D_SECURE_FAILED', 'CVV_FAILED'
    }
    
    # Less recoverable failure codes
    LESS_RECOVERABLE_FAILURE_CODES = {
        'FRAUD_SUSPECTED', 'BLACKLISTED', 'CARD_EXPIRED', 
        'INVALID_CARD', 'ACCOUNT_CLOSED', 'DO_NOT_HONOR'
    }
    
    # Payment method recovery characteristics
    PAYMENT_METHOD_RECOVERY_RATES = {
        'card': 0.7,        # Cards often have temporary issues
        'upi': 0.8,         # UPI usually has good recovery
        'netbanking': 0.6,  # Netbanking varies by bank
        'wallet': 0.5,       # Wallets can be tricky
        'emi': 0.4,          # EMI issues are more structural
        None: 0.5            # Unknown method
    }
    
    def predict_recovery_probability(self, features: MLFeatureVector) -> MLPredictionResult:
        """
        Calculate recovery probability using deterministic V1 heuristic.
        
        Algorithm:
        1. Base probability from failure code analysis
        2. Adjust based on retry count (exponential decay)
        3. Adjust based on payment amount (mid-range is better)
        4. Adjust based on customer historical success rate
        5. Adjust based on payment method characteristics
        6. Adjust based on temporal patterns
        7. Final clamp to [0.0, 1.0] range
        """
        # Step 1: Base probability from failure code
        base_probability = self._get_failure_code_probability(features.failure_code)
        
        # Step 2: Retry count penalty (exponential decay)
        retry_penalty = self._calculate_retry_penalty(features.retry_count)
        probability = base_probability * retry_penalty
        
        # Step 3: Payment amount adjustment (mid-range is better)
        amount_adjustment = self._calculate_amount_adjustment(features.payment_amount)
        probability *= amount_adjustment
        
        # Step 4: Customer historical success rate
        if features.customer_lifetime_success_rate > 0:
            probability *= (0.5 + features.customer_lifetime_success_rate)
        
        # Step 5: Payment method adjustment
        method_rate = self.PAYMENT_METHOD_RECOVERY_RATES.get(features.payment_method, 0.5)
        probability *= (method_rate / 0.5)
        
        # Step 6: Temporal pattern adjustment
        temporal_adjustment = self._calculate_temporal_adjustment(
            features.attempt_hour_of_day,
            features.attempt_day_of_week
        )
        probability *= temporal_adjustment
        
        # Final clamp to [0.0, 1.0]
        probability = max(0.0, min(1.0, probability))
        
        # Calculate confidence based on data quality
        confidence = self._calculate_confidence(features)
        
        # Generate feature importances for explainability
        feature_importances = self._calculate_feature_importances(features)
        
        return MLPredictionResult(
            recovery_probability=probability,
            confidence=confidence,
            model_version="deterministic-v1-heuristic",
            feature_importances=feature_importances
        )
    
    def _get_failure_code_probability(self, failure_code: str) -> float:
        """Get base recovery probability based on failure code."""
        if not failure_code:
            return 0.5  # Unknown failure code = moderate probability
        
        failure_code_upper = failure_code.upper()
        
        if failure_code_upper in self.RECOVERABLE_FAILURE_CODES:
            return 0.8  # High recovery probability
        elif failure_code_upper in self.LESS_RECOVERABLE_FAILURE_CODES:
            return 0.2  # Low recovery probability
        else:
            return 0.5  # Unknown failure code = moderate probability
    
    def _calculate_retry_penalty(self, retry_count: int) -> float:
        """Calculate exponential penalty for retry count."""
        # Each retry reduces probability exponentially
        # retry_count 0 = 1.0, 1 = 0.7, 2 = 0.49, 3 = 0.34, etc.
        return max(0.1, 0.7 ** retry_count)
    
    def _calculate_amount_adjustment(self, amount: float) -> float:
        """Calculate adjustment factor based on payment amount."""
        # Mid-range amounts (100-1000) have better recovery rates
        # Very small amounts (<100) and very large amounts (>10000) have lower recovery rates
        if amount < 100:
            return 0.8  # Small amounts are easier to recover
        elif 100 <= amount <= 1000:
            return 1.0  # Mid-range is optimal
        elif 1000 < amount <= 10000:
            return 0.7  # Large amounts are harder
        else:
            return 0.5  # Very large amounts are hardest
    
    def _calculate_temporal_adjustment(self, hour: int, day: int) -> float:
        """Calculate adjustment based on temporal patterns."""
        # Business hours (9-18) have better recovery rates
        # Weekdays are better than weekends
        hour_factor = 1.0
        if 9 <= hour <= 18:
            hour_factor = 1.2  # Business hours boost
        else:
            hour_factor = 0.8  # Non-business hours penalty
        
        day_factor = 1.0
        if day in [5, 6]:  # Saturday, Sunday
            day_factor = 0.8  # Weekend penalty
        else:
            day_factor = 1.0  # Weekday normal
        
        return hour_factor * day_factor
    
    def _calculate_confidence(self, features: MLFeatureVector) -> float:
        """Calculate confidence based on data quality and completeness."""
        confidence = 0.5  # Base confidence
        
        # Higher confidence with customer history
        if features.customer_total_transactions > 0:
            confidence += 0.2
        
        # Higher confidence with known failure code
        if features.failure_code:
            confidence += 0.2
        
        # Higher confidence with known payment method
        if features.payment_method:
            confidence += 0.1
        
        return min(1.0, confidence)
    
    def _calculate_feature_importances(self, features: MLFeatureVector) -> Dict[str, float]:
        """Calculate feature importances for explainability."""
        return {
            "failure_code": 0.35,
            "retry_count": 0.25,
            "payment_amount": 0.15,
            "customer_lifetime_success_rate": 0.15,
            "payment_method": 0.10,
        }