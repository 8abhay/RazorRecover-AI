import uuid
from decimal import Decimal
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone
from app.models.payment import Payment, PaymentStatus
from app.models.merchant import Merchant
from app.models.customer import Customer


class SeedDataGenerator:
    """
    Generator for synthetic failed payment seed data.
    
    Creates deterministic synthetic data with varied:
    - Amounts (different ranges)
    - Failure codes (various types)
    - Payment methods (card, upi, netbanking, wallet, emi)
    - Retry counts (0-5)
    - Customer history (success rates, transaction counts)
    """
    
    # Deterministic failure codes with varying recoverability
    FAILURE_CODES = [
        "TIMEDOUT",           # High recoverability
        "INSUFFICIENT_FUNDS", # High recoverability
        "CARD_DECLINED",      # High recoverability
        "BANK_DECLINED",      # Medium recoverability
        "NETWORK_ERROR",      # High recoverability (system-wide)
        "PROCESSOR_ERROR",    # High recoverability (system-wide)
        "AUTHENTICATION_FAILED", # Medium recoverability
        "3D_SECURE_FAILED",   # Medium recoverability
        "CVV_FAILED",         # Medium recoverability
        "FRAUD_SUSPECTED",    # Low recoverability
        "BLACKLISTED",        # Low recoverability
        "CARD_EXPIRED",       # Low recoverability
        "INVALID_CARD",       # Low recoverability
        "ACCOUNT_CLOSED",     # Low recoverability
        "DO_NOT_HONOR",       # Low recoverability
    ]
    
    PAYMENT_METHODS = ["card", "upi", "netbanking", "wallet", "emi"]
    
    # Amount ranges for different scenarios
    AMOUNT_RANGES = [
        (50, 100),      # Small payments
        (100, 500),     # Medium-small payments
        (500, 1000),    # Medium payments
        (1000, 5000),   # Medium-large payments
        (5000, 10000),  # Large payments
        (10000, 50000), # Very large payments
    ]
    
    def __init__(self, seed: int = 42):
        """
        Initialize with deterministic seed.
        
        Args:
            seed: Seed value for deterministic generation
        """
        self.seed = seed
        self.counter = 0
    
    def generate_merchant(self, merchant_id: uuid.UUID, name: str, slug: str) -> Merchant:
        """Generate a merchant."""
        return Merchant(
            id=merchant_id,
            name=name,
            slug=slug,
            api_key_hash=f"hash_{slug}",
            webhook_secret_hash=f"webhook_{slug}",
            is_active=True,
            config={"max_retries": 3, "high_value_threshold": 10000.0}
        )
    
    def generate_customer(
        self,
        customer_id: uuid.UUID,
        merchant_id: uuid.UUID,
        success_rate: float,
        total_transactions: int
    ) -> Customer:
        """Generate a customer with historical data."""
        # Calculate derived metrics
        failed_count = int(total_transactions * (1.0 - success_rate))
        recovered_count = int(failed_count * success_rate)
        
        return Customer(
            id=customer_id,
            merchant_id=merchant_id,
            external_customer_id=f"cust_{customer_id.hex[:8]}",
            email=f"customer{self.counter}@example.com",
            phone=f"+91{9876543210 + self.counter % 1000000000}",
            risk_score=Decimal(str(1.0 - success_rate)),
            total_payments_count=total_transactions,
            failed_payments_count=failed_count,
            recovered_payments_count=recovered_count,
            metadata_fields={}
        )
    
    def generate_failed_payment(
        self,
        payment_id: uuid.UUID,
        merchant_id: uuid.UUID,
        customer_id: uuid.UUID,
        index: int
    ) -> Payment:
        """
        Generate a failed payment with deterministic characteristics.
        
        Uses index to ensure deterministic generation across runs.
        """
        self.counter = index
        
        # Deterministic selection based on index
        failure_code = self.FAILURE_CODES[index % len(self.FAILURE_CODES)]
        payment_method = self.PAYMENT_METHODS[index % len(self.PAYMENT_METHODS)]
        amount_range = self.AMOUNT_RANGES[index % len(self.AMOUNT_RANGES)]
        
        # Calculate amount within range
        amount = Decimal(str(amount_range[0] + (index % (amount_range[1] - amount_range[0]))))
        
        # Retry count varies by index (0-5)
        retry_count = index % 6
        
        payment = Payment(
            id=payment_id,
            merchant_id=merchant_id,
            customer_id=customer_id,
            amount=amount,
            currency="INR",
            payment_method=payment_method,
            status=PaymentStatus.FAILED,
            failure_code=failure_code,
            failure_reason=f"Payment failed due to {failure_code.lower()}",
            retry_count=retry_count,
            razorpay_payment_id=f"pay_{payment_id.hex[:12]}",
            razorpay_order_id=f"order_{payment_id.hex[:12]}",
            metadata_fields={
                "simulated": True,
                "seed_index": index,
                "generator_version": "v1"
            }
        )
        
        return payment
    
    def generate_batch(
        self,
        merchant_id: uuid.UUID,
        count: int = 100,
        batch_id: Optional[uuid.UUID] = None,
    ) -> List[Dict[str, Any]]:
        """
        Generate a batch of synthetic failed payments.
        
        Args:
            merchant_id: ID of the merchant
            count: Number of payments to generate (default 100)
            batch_id: Optional UUID namespace for deterministic IDs
        
        Returns:
            List of dictionaries containing payment and customer data
        """
        batch_data = []
        effective_batch_id = batch_id or uuid.uuid4()
        
        for i in range(count):
            payment_id = uuid.uuid5(effective_batch_id, f"payment-{i}")
            customer_id = uuid.uuid5(effective_batch_id, f"customer-{i}")
            
            # Generate customer with varying success rates
            # Use different patterns for different scenarios
            if i < 30:
                # High success rate customers (good recovery prospects)
                success_rate = 0.7 + (i % 10) * 0.03  # 0.7-0.97
                total_transactions = 10 + i
            elif i < 60:
                # Medium success rate customers
                success_rate = 0.4 + (i % 10) * 0.05  # 0.4-0.85
                total_transactions = 5 + i
            else:
                # Low success rate customers (poor recovery prospects)
                success_rate = 0.1 + (i % 10) * 0.04  # 0.1-0.46
                total_transactions = 2 + i
            
            customer = self.generate_customer(
                customer_id, merchant_id, success_rate, total_transactions
            )
            
            payment = self.generate_failed_payment(
                payment_id, merchant_id, customer_id, i
            )
            
            batch_data.append({
                "payment": payment,
                "customer": customer,
                "success_rate": success_rate,
                "total_transactions": total_transactions
            })
        
        return batch_data
    
    def get_statistics(self, batch_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Calculate statistics for the generated batch.
        
        Returns:
            Dictionary with batch statistics
        """
        total_revenue = sum(float(item["payment"].amount) for item in batch_data)
        
        failure_code_counts = {}
        payment_method_counts = {}
        retry_count_distribution = [0] * 6  # 0-5 retries
        
        for item in batch_data:
            payment = item["payment"]
            
            # Count failure codes
            fc = payment.failure_code
            failure_code_counts[fc] = failure_code_counts.get(fc, 0) + 1
            
            # Count payment methods
            pm = payment.payment_method
            payment_method_counts[pm] = payment_method_counts.get(pm, 0) + 1
            
            # Count retry distribution
            retry_count_distribution[payment.retry_count] += 1
        
        return {
            "total_payments": len(batch_data),
            "total_failed_revenue": total_revenue,
            "failure_code_distribution": failure_code_counts,
            "payment_method_distribution": payment_method_counts,
            "retry_count_distribution": retry_count_distribution,
            "customer_success_rate_range": [
                min(item["success_rate"] for item in batch_data),
                max(item["success_rate"] for item in batch_data)
            ],
            "avg_customer_success_rate": sum(item["success_rate"] for item in batch_data) / len(batch_data)
        }