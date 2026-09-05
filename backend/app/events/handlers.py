import uuid
from typing import Any, Callable, Dict, List
from app.core.logging import get_logger

logger = get_logger(__name__)

EventHandler = Callable[[Dict[str, Any]], Any]


class EventHandlerRegistry:
    """
    Registry for event-driven processors.
    """

    def __init__(self) -> None:
        self._handlers: Dict[str, List[EventHandler]] = {}

    def register(self, event_type: str, handler: EventHandler) -> None:
        if event_type not in self._handlers:
            self._handlers[event_type] = []
        self._handlers[event_type].append(handler)
        logger.info(f"Registered event handler for {event_type}")

    def get_handlers(self, event_type: str) -> List[EventHandler]:
        return self._handlers.get(event_type, [])


event_registry = EventHandlerRegistry()


async def handle_payment_failed_event(event_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handler for payment.failed events.
    
    This handler triggers the complete recovery pipeline when a payment fails.
    """
    from app.services.recovery_orchestrator import RecoveryOrchestrator
    from app.core.database import async_session_factory
    
    payment_id = event_data.get("payment_id")
    event_id = event_data.get("event_id")
    
    logger.info(f"Processing payment.failed event for payment {payment_id}")
    
    try:
        async with async_session_factory() as session:
            orchestrator = RecoveryOrchestrator(session)
            result = await orchestrator.process_failed_payment(
                payment_id=uuid.UUID(payment_id) if payment_id else None,
                event_id=event_id,
                execution_mode="simulation"  # Default to simulation mode
            )
            
            logger.info(f"Recovery pipeline completed for payment {payment_id}: {result.get('outcome')}")
            return result
            
    except Exception as e:
        logger.error(f"Failed to process payment.failed event for payment {payment_id}: {str(e)}")
        return {
            "success": False,
            "error": str(e),
            "payment_id": str(payment_id)
        }


# Register the payment.failed handler
event_registry.register("payment.failed", handle_payment_failed_event)
