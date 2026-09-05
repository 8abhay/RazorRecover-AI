import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.audit_log import AuditLog
from app.models.customer import Customer
from app.models.payment import Payment, PaymentStatus
from app.models.payment_event import PaymentEvent
from app.models.recovery_action import RecoveryAction


@pytest.mark.asyncio
class TestSimulationBatchEndpoint:
    """Test suite for Step 4 — Measured Revenue Recovery (POST /simulate/batch)."""

    async def test_simulate_batch_success(self, client: AsyncClient):
        """Test that POST /simulate/batch executes full pipeline and returns all required metrics."""
        response = await client.post(
            "/simulate/batch",
            json={"count": 100, "seed": 42},
        )
        assert response.status_code == 200
        data = response.json()

        # Check top-level required fields
        required_fields = [
            "total_failed_revenue",
            "revenue_at_risk",
            "recovered_revenue",
            "recovery_rate",
            "successful_recoveries",
            "blocked_actions",
            "human_approvals",
            "breakdown by action",
            "breakdown by failure_code",
            "breakdown_by_action",
            "breakdown_by_failure_code",
            "breakdown",
            "simulation",
            "mode",
            "total_records",
        ]
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"

        # Verify simulation markings
        assert data["simulation"] is True
        assert data["mode"] == "SYNTHETIC_SIMULATION"
        assert data["total_records"] == 100

        # Verify mathematical consistency
        assert data["total_failed_revenue"] > 0
        assert data["revenue_at_risk"] == data["total_failed_revenue"]
        assert 0 <= data["recovered_revenue"] <= data["total_failed_revenue"]
        expected_rate = round(data["recovered_revenue"] / data["total_failed_revenue"], 4)
        assert data["recovery_rate"] == expected_rate

        # Verify action counts and governance metrics
        assert data["successful_recoveries"] > 0
        assert data["blocked_actions"] >= 0
        assert data["human_approvals"] >= 0

        # Verify breakdown by action
        action_breakdown = data["breakdown_by_action"]
        assert isinstance(action_breakdown, dict)
        assert len(action_breakdown) > 0

        total_action_count = sum(item["count"] for item in action_breakdown.values())
        assert total_action_count == 100

        total_action_revenue = sum(item["total_revenue"] for item in action_breakdown.values())
        assert round(total_action_revenue, 2) == data["total_failed_revenue"]

        # Verify breakdown by failure code
        fc_breakdown = data["breakdown_by_failure_code"]
        assert isinstance(fc_breakdown, dict)
        assert len(fc_breakdown) > 0

        total_fc_count = sum(item["count"] for item in fc_breakdown.values())
        assert total_fc_count == 100

        # Verify space-aliased breakdowns are also identical
        assert data["breakdown by action"] == data["breakdown_by_action"]
        assert data["breakdown by failure_code"] == data["breakdown_by_failure_code"]

        # Verify nested breakdown object
        assert "by_action" in data["breakdown"]
        assert "by_failure_code" in data["breakdown"]

    async def test_simulate_batch_api_v1_route(self, client: AsyncClient):
        """Test that POST /api/v1/simulate/batch also responds with the same structure."""
        response = await client.post(
            "/api/v1/simulate/batch",
            json={"count": 100, "seed": 42},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["simulation"] is True
        assert data["mode"] == "SYNTHETIC_SIMULATION"
        assert data["total_records"] == 100
        assert "recovered_revenue" in data

    async def test_deterministic_reproducibility(self, client: AsyncClient):
        """Test that two runs with the same seed yield identical recovery totals."""
        res1 = await client.post(
            "/simulate/batch",
            json={"count": 100, "seed": 42},
        )
        res2 = await client.post(
            "/simulate/batch",
            json={"count": 100, "seed": 42},
        )
        assert res1.status_code == 200
        assert res2.status_code == 200

        d1 = res1.json()
        d2 = res2.json()

        assert d1["total_failed_revenue"] == d2["total_failed_revenue"]
        assert d1["recovered_revenue"] == d2["recovered_revenue"]
        assert d1["recovery_rate"] == d2["recovery_rate"]
        assert d1["successful_recoveries"] == d2["successful_recoveries"]
        assert d1["blocked_actions"] == d2["blocked_actions"]
        assert d1["human_approvals"] == d2["human_approvals"]
        assert d1["breakdown_by_action"] == d2["breakdown_by_action"]
        assert d1["breakdown_by_failure_code"] == d2["breakdown_by_failure_code"]

    async def test_custom_record_count(self, client: AsyncClient):
        """Test simulating 150 records (within 100-200 bounds)."""
        response = await client.post(
            "/simulate/batch",
            json={"count": 150, "seed": 99},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total_records"] == 150
        assert data["total_failed_revenue"] > 0
        assert data["successful_recoveries"] > 0

    async def test_empty_payload_uses_defaults(self, client: AsyncClient):
        """Test that omitting payload defaults cleanly to 100 records and seed 42."""
        response = await client.post("/simulate/batch")
        assert response.status_code == 200
        data = response.json()
        assert data["total_records"] == 100
        assert data["seed"] == 42
        assert data["simulation"] is True

    async def test_full_pipeline_persistence(
        self, client: AsyncClient, db_session: AsyncSession
    ):
        """Verify that every record ran through the Step 3 pipeline and persisted events, actions, and audit logs."""
        response = await client.post(
            "/simulate/batch",
            json={"count": 100, "seed": 77},
        )
        assert response.status_code == 200
        data = response.json()
        batch_id = data["batch_id"]

        # 1. Verify PaymentEvent records were created
        events_stmt = select(PaymentEvent).where(
            PaymentEvent.idempotency_key.like(f"sim_event_{batch_id}_%")
        )
        events = (await db_session.execute(events_stmt)).scalars().all()
        assert len(events) == 100
        for evt in events:
            assert evt.event_type == "payment.failed"

        # 2. Verify RecoveryAction records were created through orchestrator
        actions_stmt = select(RecoveryAction).join(
            Payment, RecoveryAction.payment_id == Payment.id
        ).where(
            Payment.razorpay_order_id.isnot(None)
        )
        actions = (await db_session.execute(actions_stmt)).scalars().all()
        assert len(actions) >= 100
        sample_action = actions[0]
        assert sample_action.ml_model_version is not None
        assert sample_action.agent_version is not None
        assert sample_action.policy_verdict in ["allow", "block", "require_human_approval"]
        assert sample_action.execution_mode == "simulation"

        # 3. Verify AuditLog entries were generated for every step
        audits_stmt = select(AuditLog)
        audits = (await db_session.execute(audits_stmt)).scalars().all()
        assert len(audits) > 0
        audit_actions = {a.action for a in audits}
        assert "PAYMENT_EVENT_INGESTED" in audit_actions
        assert "RECOVERY_DECISION_GENERATED" in audit_actions
        assert "SAFETY_POLICY_ENFORCED" in audit_actions
        assert "RECOVERY_ACTION_EXECUTED" in audit_actions
