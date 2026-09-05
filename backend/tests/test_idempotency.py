import uuid
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_idempotent_event_ingestion(client: AsyncClient):
    idempotency_key = f"idemp_{uuid.uuid4()}"
    event_payload = {
        "event_id": f"evt_{uuid.uuid4()}",
        "event_type": "payment.failed",
        "external_payment_id": "pay_test123456",
        "idempotency_key": idempotency_key,
        "payload": {
            "entity": "payment",
            "amount": 250000,
            "currency": "INR",
            "error_code": "BAD_REQUEST_PAYMENT_DECLINED",
            "error_description": "Card issued by bank declined transaction",
        },
    }

    # 1. First event submission -> Should succeed with status 'received'
    first_response = await client.post("/api/v1/events/ingest", json=event_payload)
    assert first_response.status_code == 200
    first_data = first_response.json()
    assert first_data["success"] is True
    assert first_data["data"]["status"] == "received"
    assert first_data["data"]["idempotency_key"] == idempotency_key

    # 2. Duplicate submission with identical idempotency_key -> Must detect duplicate and skip
    dup_response = await client.post("/api/v1/events/ingest", json=event_payload)
    assert dup_response.status_code == 200
    dup_data = dup_response.json()
    assert dup_data["success"] is True
    assert dup_data["data"]["status"] == "duplicate_skipped"
    assert "previously recorded" in dup_data["data"]["message"] or "skipped" in dup_data["data"]["message"]

    # 3. List events to confirm only 1 event was stored
    list_response = await client.get("/api/v1/events")
    assert list_response.status_code == 200
    list_data = list_response.json()
    assert list_data["pagination"]["total_count"] == 1
    assert list_data["items"][0]["idempotency_key"] == idempotency_key
