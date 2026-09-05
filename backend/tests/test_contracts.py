import uuid
from app.ai.contracts import AgentDecision, AgentInputState, RecoveryActionType
from app.integrations.razorpay_contracts import verify_razorpay_webhook_signature
from app.ml.contracts import MLFeatureVector, MLPredictionResult
from app.policies.contracts import PolicyEvaluationRequest, PolicyEvaluationResult, PolicyVerdict


def test_ai_agent_contracts():
    input_state = AgentInputState(
        payment_id=uuid.uuid4(),
        merchant_id=uuid.uuid4(),
        amount=1499.00,
        currency="INR",
        payment_method="upi",
        failure_code="PAYMENT_TIMED_OUT",
        retry_count=1,
    )
    assert input_state.amount == 1499.00
    assert input_state.currency == "INR"

    decision = AgentDecision(
        payment_id=input_state.payment_id,
        selected_action=RecoveryActionType.COMMUNICATION_WHATSAPP,
        reasoning_steps=["Customer UPI timed out", "High historical response on WhatsApp"],
        explanation="Customer dropped off on bank PSP. Sending interactive payment link via WhatsApp.",
        confidence=0.88,
        expected_recoverable_revenue=1319.12,
        model_version="agent-core-v1-contract",
    )
    assert decision.selected_action == RecoveryActionType.COMMUNICATION_WHATSAPP
    assert decision.confidence == 0.88


def test_ml_prediction_contracts():
    features = MLFeatureVector(
        payment_amount=5000.00,
        currency="INR",
        payment_method="card",
        failure_code="INSUFFICIENT_FUNDS",
        customer_lifetime_success_rate=0.92,
        customer_total_transactions=15,
        attempt_hour_of_day=14,
        attempt_day_of_week=2,
        retry_count=0,
    )
    assert features.payment_amount == 5000.00

    prediction = MLPredictionResult(
        recovery_probability=0.74,
        confidence=0.91,
        model_version="xgb-recovery-v1-contract",
        feature_importances={"customer_lifetime_success_rate": 0.42, "failure_code": 0.28},
    )
    assert prediction.recovery_probability == 0.74
    assert prediction.confidence == 0.91


def test_policy_contracts():
    req = PolicyEvaluationRequest(
        merchant_id="m_123",
        payment_id="pay_456",
        proposed_action=RecoveryActionType.SMART_AUTO_RETRY,
        amount=2500.00,
        retry_count=1,
        merchant_max_retries=3,
    )
    assert req.proposed_action == RecoveryActionType.SMART_AUTO_RETRY

    res = PolicyEvaluationResult(
        verdict=PolicyVerdict.ALLOW,
        reason="Retry count 1 is within merchant configured maximum limit (3).",
    )
    assert res.verdict == PolicyVerdict.ALLOW


def test_razorpay_signature_verification():
    secret = "secret_webhook_key_123"
    body = b'{"event":"payment.failed","payload":{"payment":{"id":"pay_123"}}}'
    
    import hashlib
    import hmac
    valid_sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    
    assert verify_razorpay_webhook_signature(body, valid_sig, secret) is True
    assert verify_razorpay_webhook_signature(body, "invalid_signature", secret) is False
