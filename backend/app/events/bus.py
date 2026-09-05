import json
from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List, Optional
import redis.asyncio as aioredis
from app.core.logging import get_logger

logger = get_logger(__name__)


class EventBusContract(ABC):
    @abstractmethod
    async def publish(self, channel: str, message: Dict[str, Any]) -> None:
        pass

    @abstractmethod
    async def subscribe(self, channel: str, callback: Callable[[Dict[str, Any]], Any]) -> None:
        pass


class RedisEventBus(EventBusContract):
    """
    Lightweight Redis Pub/Sub and event queue abstraction.
    """

    def __init__(self, redis_client: Optional[aioredis.Redis] = None) -> None:
        self.redis = redis_client

    async def publish(self, channel: str, message: Dict[str, Any]) -> None:
        if not self.redis:
            logger.debug(f"[InMemory/NoOp Bus] Published to {channel}: {message.get('event_type')}")
            return
        try:
            payload_str = json.dumps(message, default=str)
            await self.redis.publish(channel, payload_str)
        except Exception as e:
            logger.error(f"Failed to publish event to Redis channel {channel}: {str(e)}")

    async def subscribe(self, channel: str, callback: Callable[[Dict[str, Any]], Any]) -> None:
        if not self.redis:
            logger.debug(f"[InMemory/NoOp Bus] Subscription registered for channel {channel}")
            return
        # Future worker subscription listener
        pass
