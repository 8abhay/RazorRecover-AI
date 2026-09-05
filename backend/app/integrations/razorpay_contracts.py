import hashlib
import hmac
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from pydantic import BaseModel


class RazorpayWebhookEvent(BaseModel):
    event_id: str
    event: str  # e.g. payment.failed, payment.captured, order.paid
    account_id: Optional[str] = None
    contains: list[str] = []
    payload: Dict[str, Any]
    created_at: int


class RazorpayGatewayContract(ABC):
    """
    Contract interface for Razorpay API client integration.
    """

    @abstractmethod
    async def fetch_payment(self, razorpay_payment_id: str) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def retry_payment_mandate(
        self,
        payment_id: str,
        amount: int,
        currency: str = "INR",
    ) -> Dict[str, Any]:
        pass

    @abstractmethod
    async def create_payment_link(
        self,
        amount: int,
        currency: str,
        description: str,
        customer_contact: Optional[str] = None,
        customer_email: Optional[str] = None,
    ) -> Dict[str, Any]:
        pass


def verify_razorpay_webhook_signature(
    webhook_body: bytes,
    signature: str,
    secret: str,
) -> bool:
    """
    Verifies HMAC SHA-256 signature for Razorpay webhooks.
    """
    expected_signature = hmac.new(
        key=secret.encode("utf-8"),
        msg=webhook_body,
        digestmod=hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected_signature, signature)
