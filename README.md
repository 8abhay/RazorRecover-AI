# RazorRecover AI

<div align="center">

![RazorRecover AI](https://img.shields.io/badge/RazorRecover-AI-blue?style=for-the-badge)
![Version](https://img.shields.io/badge/version-0.1.0-green?style=for-the-badge)
![Python](https://img.shields.io/badge/python-3.11+-blue?style=for-the-badge&logo=python)
![React](https://img.shields.io/badge/react-19.0-cyan?style=for-the-badge&logo=react)
![FastAPI](https://img.shields.io/badge/fastapi-0.141+-teal?style=for-the-badge&logo=fastapi)
![License](https://img.shields.io/badge/license-MIT-orange?style=for-the-badge)

**Autonomous, Explainable, and Risk-Aware Revenue Recovery Platform for High-Volume Merchants**

[Features](#-key-features) • [Architecture](#-architecture) • [Quick Start](#-quick-start) • [Documentation](#-documentation) • [Contributing](#-contributing)

</div>

---

## 📋 Overview

RazorRecover AI is an enterprise-grade autonomous revenue recovery platform designed for high-volume merchants processing digital payments (UPI, Credit/Debit Cards, NetBanking, e-Mandates). When payment transactions fail, merchants face steep churn and lost revenue. RazorRecover AI ingests real-time payment failure events, analyzes customer and failure telemetry, evaluates recovery probability via Machine Learning models, and uses an Agentic AI decision engine to execute safe, policy-governed recovery actions.

### 🎯 Problem Solved

- **Payment Failure Recovery**: Automatically recover failed payments through intelligent retry strategies
- **Revenue Loss Prevention**: Reduce churn and revenue loss from failed transactions
- **Risk-Aware Decision Making**: AI-powered decisions with explainable reasoning and safety policy enforcement
- **Real-Time Processing**: High-throughput webhook ingestion with sub-second response times
- **Audit Trail**: Complete append-only audit logging for compliance and debugging

### 🚀 Key Features

- **Modular Monolith Architecture**: Clean separation of concerns with clear module boundaries
- **Two-Stage Idempotency**: Redis atomic locks + PostgreSQL unique constraints for webhook deduplication
- **ML Prediction Contracts**: XGBoost/scikit-learn interfaces for recovery probability prediction
- **Agentic AI Engine**: LangGraph-based decision engine with chain-of-thought reasoning
- **Safety Policy Enforcement**: Merchant-configurable rules (ALLOW/BLOCK/REQUIRE_HUMAN_APPROVAL)
- **Append-Only Audit Trail**: Tamper-evident logging for all events, decisions, and outcomes
- **Real-Time Dashboard**: React 19 + Vite frontend with real-time telemetry
- **Deterministic Simulation**: What-if strategy simulator for testing recovery scenarios
- **Multi-Provider LLM Support**: Gemini, OpenAI, or Anthropic integration
- **Razorpay Integration**: Ready for Razorpay webhook ingestion and payment link generation

---

## 🏗️ Architecture

### System Overview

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

### Backend Modules

```
backend/
├── app/
│   ├── ai/                    # Agentic AI decision engine contracts
│   │   ├── contracts.py       # AgentDecision, RecoveryActionType interfaces
│   │   └── deterministic_agent.py
│   ├── api/                   # REST API endpoints
│   │   └── v1/
│   │       ├── endpoints/     # API route handlers
│   │       └── router.py      # API router configuration
│   ├── core/                  # Core infrastructure
│   │   ├── config.py         # Pydantic settings
│   │   ├── database.py       # SQLAlchemy async session
│   │   ├── redis.py          # Redis connection manager
│   │   ├── security.py       # JWT authentication
│   │   └── middleware.py     # Request logging & correlation ID
│   ├── events/               # Event bus & handlers
│   │   ├── bus.py            # Redis pub/sub event bus
│   │   └── handlers.py       # Event handlers
│   ├── integrations/          # External service integrations
│   │   └── razorpay_contracts.py
│   ├── ml/                   # Machine learning contracts
│   │   ├── contracts.py      # MLFeatureVector, MLPredictionResult
│   │   └── deterministic_v1_model.py
│   ├── models/               # SQLAlchemy ORM models
│   │   ├── merchant.py
│   │   ├── customer.py
│   │   ├── payment.py
│   │   ├── payment_event.py
│   │   ├── recovery_action.py
│   │   ├── audit_log.py
│   │   └── user.py
│   ├── policies/             # Safety policy enforcement
│   │   ├── contracts.py      # PolicyEvaluationRequest, PolicyEvaluationResult
│   │   └── safety_policy_enforcer.py
│   ├── repositories/         # Data access layer
│   │   ├── merchant_repo.py
│   │   ├── payment_repo.py
│   │   ├── event_repo.py
│   │   └── audit_repo.py
│   ├── schemas/              # Pydantic request/response schemas
│   ├── services/             # Business logic layer
│   │   ├── simulation_service.py
│   │   ├── payment_service.py
│   │   └── recovery_service.py
│   └── utils/                # Utility functions
└── main.py                   # FastAPI application entry point
```

### Frontend Structure

```
frontend/
├── src/
│   ├── components/
│   │   ├── common/           # Reusable UI components
│   │   │   ├── Button.tsx
│   │   │   ├── Card.tsx
│   │   │   ├── Badge.tsx
│   │   │   ├── Table.tsx
│   │   │   └── LoadingSpinner.tsx
│   │   └── layout/           # Layout components
│   │       ├── AppLayout.tsx
│   │       ├── Sidebar.tsx
│   │       └── TopNav.tsx
│   ├── pages/                # Page components
│   │   ├── DashboardPage.tsx
│   │   ├── SimulationPage.tsx
│   │   ├── RecoveryPage.tsx
│   │   ├── TransactionsPage.tsx
│   │   ├── AIDecisionsPage.tsx
│   │   ├── AnalyticsPage.tsx
│   │   ├── AuditPage.tsx
│   │   └── SettingsPage.tsx
│   ├── services/             # API client services
│   │   ├── api.ts            # Axios configuration
│   │   ├── simulationApi.ts
│   │   ├── paymentsApi.ts
│   │   └── auditApi.ts
│   ├── types/                # TypeScript type definitions
│   │   ├── payment.ts
│   │   ├── simulation.ts
│   │   └── audit.ts
│   └── App.tsx               # Root component with routing
└── package.json
```

---

## 🚀 Quick Start

### Prerequisites

- **Docker Desktop** (recommended) or:
  - Python 3.11+
  - Node.js 20+
  - PostgreSQL 16+
  - Redis 7+

### Option 1: Docker Compose (Recommended)

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/razorrecover-ai.git
   cd razorrecover-ai
   ```

2. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Start all services**
   ```bash
   docker compose up -d --build
   ```

4. **Run database migrations**
   ```bash
   docker compose exec backend alembic upgrade head
   ```

5. **Access the application**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs (development only)

### Option 2: Manual Setup

#### Backend Setup

1. **Create virtual environment**
   ```bash
   cd backend
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment**
   ```bash
   cp ../.env.example .env
   # Edit .env with your configuration
   ```

4. **Run database migrations**
   ```bash
   alembic upgrade head
   ```

5. **Start the backend server**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

#### Frontend Setup

1. **Install dependencies**
   ```bash
   cd frontend
   npm install
   ```

2. **Configure environment**
   ```bash
   cp ../.env.example .env
   # Edit VITE_API_BASE_URL if needed
   ```

3. **Start the development server**
   ```bash
   npm run dev
   ```

4. **Access the application**
   - Frontend: http://localhost:5173

---

## 📚 Documentation

### API Endpoints

#### Health & Status
- `GET /` - Root endpoint with service info
- `GET /healthz` - Basic health check
- `GET /api/v1/health` - Detailed health status
- `GET /api/v1/health/liveness` - Liveness probe

#### Simulation
- `POST /api/v1/simulate/batch` - Run deterministic batch simulation
- `POST /api/v1/simulate/batch` - Alias endpoint

#### Payments
- `GET /api/v1/payments` - List payments with filters
- `GET /api/v1/payments/{id}` - Get payment details
- `POST /api/v1/payments` - Create payment record

#### Events
- `POST /api/v1/events/webhook` - Ingest Razorpay webhook events

#### Audit
- `GET /api/v1/audit/logs` - Query audit logs
- `GET /api/v1/audit/logs/{id}` - Get specific audit log

### Database Schema

#### Core Entities

- **merchants**: Merchant accounts with API keys and webhook secrets
- **users**: Merchant users with authentication
- **customers**: Customer profiles with risk scores
- **payments**: Payment transactions with status tracking
- **payment_events**: Webhook events with idempotency keys
- **recovery_actions**: Recovery action attempts and results
- **audit_logs**: Append-only audit trail

#### Key Features

- **UUID Primary Keys**: All entities use UUIDs for distributed system compatibility
- **UTC Timestamps**: All timestamps in UTC with created_at/updated_at mixins
- **JSONB Metadata**: Extensible metadata fields for flexible data storage
- **Unique Constraints**: Idempotency keys and merchant slugs
- **Indexes**: Optimized query performance on frequently accessed fields

### Configuration

#### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `ENVIRONMENT` | Environment (development/testing/staging/production) | `development` |
| `DEBUG` | Enable debug mode | `true` |
| `DATABASE_URL` | PostgreSQL async connection string | `postgresql+asyncpg://...` |
| `SYNC_DATABASE_URL` | PostgreSQL sync connection string (Alembic) | `postgresql://...` |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379/0` |
| `SECRET_KEY` | Cryptographic signing key | `dev_secret_key...` |
| `RAZORPAY_KEY_ID` | Razorpay API key ID | `rzp_test_dev_placeholder` |
| `RAZORPAY_KEY_SECRET` | Razorpay API key secret | `dev_placeholder_secret` |
| `LLM_PROVIDER` | LLM provider (gemini/openai/anthropic) | `gemini` |
| `LLM_API_KEY` | LLM provider API key | `dev_llm_api_key` |

#### Production Configuration

For production deployment, ensure:

- Set `ENVIRONMENT=production`
- Set `DEBUG=false`
- Use strong `SECRET_KEY` (minimum 32 characters)
- Use real Razorpay credentials
- Use real LLM API key
- Configure production database credentials
- Update `ALLOWED_ORIGINS` to production frontend domain
- Enable database SSL/TLS
- Use Redis AUTH if password protected

---

## 🧪 Testing

### Backend Tests

```bash
cd backend
pytest tests/ -v
```

### Frontend Tests

```bash
cd frontend
npm test
```

### Type Checking

```bash
cd frontend
npm run typecheck
```

---

## 🔒 Security

### Security Features

- **API Key Authentication**: HMAC-SHA256 hashed API keys
- **Webhook Signature Verification**: Razorpay webhook signature validation
- **JWT Authentication**: Secure token-based authentication
- **CORS Configuration**: Configurable allowed origins
- **Secret Validation**: Production secret validation
- **SQL Injection Prevention**: SQLAlchemy ORM with parameterized queries
- **XSS Prevention**: React's built-in XSS protection
- **CSRF Protection**: SameSite cookie attributes

### Best Practices

- Never commit `.env` file to version control
- Use different secrets for each environment
- Rotate secrets regularly
- Enable database SSL/TLS in production
- Use Redis AUTH in production
- Keep dependencies updated
- Review security logs regularly

---

## 📊 Monitoring & Observability

### Health Checks

- **Liveness Probe**: `/api/v1/health/liveness`
- **Readiness Probe**: `/api/v1/health`
- **Database Health**: PostgreSQL connection status
- **Redis Health**: Health check with latency metrics

### Logging

- **Structured Logging**: JSON-formatted logs with correlation IDs
- **Log Levels**: DEBUG, INFO, WARNING, ERROR, CRITICAL
- **Request Logging**: All HTTP requests logged with timing
- **Error Tracking**: Detailed error logging with stack traces

### Metrics

- **Database Latency**: Query execution time
- **Redis Latency**: Cache operation timing
- **API Response Time**: Endpoint performance metrics
- **Error Rates**: Failed request tracking

---

## 🤝 Contributing

We welcome contributions! Please follow these guidelines:

1. **Fork the repository**
2. **Create a feature branch** (`git checkout -b feature/amazing-feature`)
3. **Commit your changes** (`git commit -m 'Add amazing feature'`)
4. **Push to the branch** (`git push origin feature/amazing-feature`)
5. **Open a Pull Request**

### Development Guidelines

- Follow PEP 8 for Python code
- Follow React best practices for frontend
- Write tests for new features
- Update documentation for API changes
- Use meaningful commit messages
- Ensure all tests pass before submitting PR

### Code Style

- **Python**: Black formatter, flake8 linter
- **TypeScript**: ESLint, Prettier
- **Commit Messages**: Conventional Commits format

---

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- **FastAPI** - Modern, fast web framework for building APIs
- **React** - JavaScript library for building user interfaces
- **SQLAlchemy** - SQL toolkit and ORM
- **Redis** - In-memory data structure store
- **Razorpay** - Payment gateway integration
- **LangGraph** - Framework for building stateful, multi-actor applications

---

## 📞 Support

- **Documentation**: [ARCHITECTURE.md](ARCHITECTURE.md)
- **Issues**: [GitHub Issues](https://github.com/yourusername/razorrecover-ai/issues)
- **Discussions**: [GitHub Discussions](https://github.com/yourusername/razorrecover-ai/discussions)

---

## 🗺️ Roadmap

### Phase 1: Foundation (Current)
- ✅ Modular monolith architecture
- ✅ Database schema with migrations
- ✅ Webhook ingestion with idempotency
- ✅ ML and AI contract boundaries
- ✅ Safety policy enforcement
- ✅ Audit logging
- ✅ Basic dashboard

### Phase 2: Integration
- ⏳ Razorpay webhook integration
- ⏳ Payment link generation
- ⏳ SMS/WhatsApp communication
- ⏳ Email notifications
- ⏳ Real payment retry execution

### Phase 3: Intelligence
- ⏳ XGBoost model training
- ⏳ LangGraph agent implementation
- ⏳ Feature engineering pipeline
- ⏳ Model monitoring and retraining
- ⏳ A/B testing framework

### Phase 4: Scale
- ⏳ Microservices migration
- ⏳ Kubernetes deployment
- ⏳ Multi-tenant support
- ⏳ Advanced analytics
- ⏳ ML model serving infrastructure

---

<div align="center">

**Built with ❤️ by the RazorRecover AI Team**

[⬆ Back to Top](#razorrecover-ai)

</div>
