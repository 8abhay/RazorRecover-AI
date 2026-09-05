import hashlib
import json
from typing import Any, Dict, Optional


def generate_event_idempotency_key(
    event_id: str,
    event_type: str,
    payload: Optional[Dict[str, Any]] = None,
) -> str:
    """
    Generates a deterministic idempotency key for event deduplication.
    Combines event_id + event_type + optional payload hash.
    """
    base_str = f"{event_id}:{event_type}"
    if payload:
        # Sort keys to ensure stable serialized string
        serialized = json.dumps(payload, sort_keys=True, default=str)
        payload_hash = hashlib.sha256(serialized.encode("utf-8")).hexdigest()[:16]
        return f"{base_str}:{payload_hash}"
    return base_str
