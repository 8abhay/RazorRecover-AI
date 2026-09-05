# RazorRecover AI — Enterprise Architecture & System Design

## 1. Executive Overview

**RazorRecover AI** is an enterprise-grade autonomous, explainable, and risk-aware revenue recovery platform designed for high-volume merchants. When digital payment transactions fail (e.g., across UPI, Credit/Debit Cards, NetBanking, e-Mandates), merchants face steep churn and lost revenue. RazorRecover AI ingests real-time payment failure events, analyzes customer and failure telemetry, evaluates recovery probability via Machine Learning models, and uses an Agentic AI decision engine to execute safe, policy-governed recovery actions.

This document outlines the foundation architecture, modular monolith topology, database schemas, future AI/ML contracts, and idempotency guarantees.

```
+-------------------------------------------------------------------------------+
|                       React 19 + Vite + Tailwind CSS                          |
|                       Enterprise Recovery Dashboard                           |
+---------------------------------------+---------------------------------------+
                                        | (HTTPS / REST)
                                        v
+-------------------------------------------------------------------------------+
|                      FastAPI Modular Monolith Core                            |
|  +-----------------+  +-------------------+  +-----------------------------+  |
|  | Event Ingestion |  | Payments Service  |  | Append-Only Audit Ledger    |  |
|  +--------+--------+  +---------+---------+  +--------------+--------------+  |
|           |                     |                           |                 |
|           v                     v                           v                 |
|  +-------------------------------------------------------------------------+  |
|  |           Contract Layer (Typed Protocols & Interface Boundaries)       |  |
|  |  [ML Predictor] <-> [LangGraph Agent] <-> [Safety Policy Enforcer]      |  |
|  +-------------------------------------------------------------------------+  |
+-------------------+-----------------------------------+-----------------------+
                    |                                   |
                    v                                   v
+---------------------------------------+   +-----------------------------------+
|          PostgreSQL 16 Engine         |   |         Redis 7 In-Memory         |
| - Relational entities (UUID, Timestamps)| | - Idempotency Concurrency Locks   |
| - JSONB Extensible Payloads           |   | - Pub/Sub Event Bus Channel       |
| - Unique Idempotency Indexes          |   | - Distributed Cache               |
+---------------------------------------+   +-----------------------------------+
```

---

## 2. Architectural Decisions & Scope Boundary

### 2.1 Modular Monolith vs. Distributed Microservices
- **Decision**: RazorRecover AI is architected as a clean **Modular Monolith** for the MVP (target delivery: August 26, 2026).
- **Rationale**: Avoids unnecessary operational complexity (distributed transactions, Kafka clusters, network latency, Kubernetes orchestration overhead) while maintaining strict physical and logical directory boundaries (`app/models/`, `app/repositories/`, `app/services/`, `app/ai/`, `app/ml/`, `app/policies/`, `app/integrations/`).
- **Future Migration Path**: Because each module communicates solely via typed schemas, service contracts, and repository abstractions, any module (such as the Agentic Engine or ML Prediction Worker) can be detached into an independent microservice or serverless worker without rewriting the core business domain.

### 2.2 Async Python & FastAPI
- **Engine**: Python 3.11 with FastAPI and Pydantic V2.
- **I/O Strategy**: Asynchronous database access with SQLAlchemy 2.0 and `asyncpg` enables high-throughput concurrent webhook ingestion while keeping latency low.

---

## 3. Database Schema & Relational Design

The database schema is organized around core fintech domain entities with strict UUID primary keys, UTC timestamp mixins, JSONB metadata, and indexes for performant querying:

```mermaid
erDiagram
    MERCHANTS ||--o{ USERS : "has"
    MERCHANTS ||--o{ CUSTOMERS : "owns"
    MERCHANTS ||--o{ PAYMENTS : "processes"
    MERCHANTS ||--o{ PAYMENT_EVENTS : "ingests"
    MERCHANTS ||--o{ AUDIT_LOGS : "records"
    CUSTOMERS ||--o{ PAYMENTS : "makes"
    PAYMENTS ||--o{ PAYMENT_EVENTS : "triggers"

    MERCHANTS {
        uuid id PK
        string name
        string slug UK
        string api_key_hash
        string webhook_secret_hash
        boolean is_active
        jsonb config
        datetime created_at
        datetime updated_at
    }

    USERS {
        uuid id PK
        uuid merchant_id FK
        string email UK
        string hashed_password
        string full_name
        string role "admin|operator|viewer"
        boolean is_active
        datetime created_at
        datetime updated_at
    }

    CUSTOMERS {
        uuid id PK
        uuid merchant_id FK
        string external_customer_id
        string email
        string phone
        float risk_score
        int total_payments_count
        int failed_payments_count
        int recovered_payments_count
        jsonb metadata_fields
        datetime created_at
        datetime updated_at
    }

    PAYMENTS {
        uuid id PK
        uuid merchant_id FK
        uuid customer_id FK
        string razorpay_payment_id
        string razorpay_order_id
        numeric amount
        string currency
        string payment_method
        string status "pending|failed|recovered|..."
        string failure_code
        text failure_reason
        int retry_count
        jsonb metadata_fields
        datetime created_at
        datetime updated_at
    }

    PAYMENT_EVENTS {
        uuid id PK
        string event_id
        string event_type
        uuid merchant_id FK
        uuid payment_id FK
        string external_payment_id
        string idempotency_key UK
        jsonb payload
        string processing_status "received|processed|duplicate_skipped|..."
        text error_detail
        datetime received_at
        datetime processed_at
        datetime created_at
        datetime updated_at
    }

    AUDIT_LOGS {
        uuid id PK
        uuid merchant_id FK
        string actor_type "SYSTEM|USER|AGENT|WEBHOOK"
        string actor_id
        string action
        string entity_type
        string entity_id
        string model_version
        jsonb decision_metadata
        datetime created_at
    }
```

---

## 4. Multi-Layered Idempotency & Webhook Deduplication

Payment gateways (like Razorpay) can deliver the same webhook multiple times due to network retries, timeouts, or duplicate delivery. RazorRecover AI prevents duplicate side-effects using a two-stage idempotency engine:

1. **Stage 1 (Redis Fast Lock)**:
   - When an event arrives, an atomic `SET idempotency:event:{key} 1 NX EX 60` operation is attempted in Redis.
   - If the lock exists, the event is immediately flagged as `DUPLICATE_SKIPPED` without hitting write-heavy DB locks.

2. **Stage 2 (PostgreSQL Unique Constraint)**:
   - `payment_events.idempotency_key` has a strict database-level unique index.
   - If an event is re-submitted after cache expiration, the repository retrieves the existing record and safely returns `status="duplicate_skipped"` with the original `received_at` timestamp.

---

## 5. Future AI & ML Integration Contracts

To avoid fake AI implementations while guaranteeing immediate future pluggability, core AI/ML interfaces are established as typed contracts:

### 5.1 Machine Learning Predictor Contract (`app/ml/contracts.py`)
```python
class RecoveryProbabilityModel(ABC):
    @abstractmethod
    def predict_recovery_probability(self, features: MLFeatureVector) -> MLPredictionResult:
        """
        Input: Standardized Feature Vector (Amount, Method, Failure Code, Customer History)
        Output: Probability (0.0-1.0) + Confidence (0.0-1.0) + Model Version + Feature Importances
        """
```

### 5.2 Agentic Decision Engine Contract (`app/ai/contracts.py`)
```python
class AgenticEngineContract(ABC):
    @abstractmethod
    async def evaluate_recovery(self, state: AgentInputState) -> AgentDecision:
        """
        Input State: Payment Telemetry + Customer Context
        Output: Selected Action + Chain-of-Thought Rationale + Confidence + Scheduled Delay
        """
```

### 5.3 Merchant Safety Policy Enforcer Contract (`app/policies/contracts.py`)
```python
class SafetyPolicyEnforcer(ABC):
    @abstractmethod
    async def evaluate_action(self, request: PolicyEvaluationRequest) -> PolicyEvaluationResult:
        """
        Input: Proposed Recovery Action
        Output: Verdict (ALLOW / BLOCK / REQUIRE_HUMAN_APPROVAL) + Rule Violations
        """
```

---

## 6. Razorpay Gateway Integration Architecture

In the upcoming integration phase, the Razorpay adapter will connect via `app/integrations/razorpay_contracts.py`:
- **Webhook Ingestion**: Authenticated via HMAC-SHA256 signature verification (`X-Razorpay-Signature`).
- **Gateway Failover / Payment Links**: Dispatches payment recovery links through Razorpay Payment Links API or smart retry triggers for auto-debit mandates.

---

## 7. Auditability, Compliance & Security

- **Append-Only Immutability**: `audit_logs` records all state transitions, webhook ingestions, and AI decisions with zero update operations.
- **Privacy Preservation**: In compliance with security rules, audit logs avoid recording redundant personal identifiers or IP addresses.
- **Credential Protection**: API keys and webhook secrets are stored exclusively as salted HMAC-SHA256 hashes.
