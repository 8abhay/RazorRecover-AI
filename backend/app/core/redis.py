from typing import Optional
import redis.asyncio as aioredis
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class RedisManager:
    """
    Manages the lifecycle and connection pool for Redis.
    """

    def __init__(self) -> None:
        self._pool: Optional[aioredis.ConnectionPool] = None
        self._client: Optional[aioredis.Redis] = None

    async def connect(self) -> None:
        if not self._client:
            try:
                self._pool = aioredis.ConnectionPool.from_url(
                    settings.REDIS_URL,
                    max_connections=settings.REDIS_MAX_CONNECTIONS,
                    decode_responses=True,
                )
                self._client = aioredis.Redis(connection_pool=self._pool)
                await self._client.ping()
                logger.info("Successfully established connection to Redis")
            except Exception as e:
                logger.warning(f"Initial Redis connection attempt failed: {str(e)}")

    async def disconnect(self) -> None:
        if self._client:
            await self._client.close()
            self._client = None
        if self._pool:
            await self._pool.disconnect()
            self._pool = None
        logger.info("Redis connection pool closed")

    def get_client(self) -> Optional[aioredis.Redis]:
        return self._client

    async def check_health(self) -> bool:
        try:
            if not self._client:
                # Try transient connection
                temp_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
                pong = await temp_client.ping()
                await temp_client.close()
                return pong is True or pong == "PONG"
            pong = await self._client.ping()
            return pong is True or pong == "PONG"
        except Exception as e:
            logger.warning(f"Redis health check ping failed: {str(e)}")
            return False


redis_manager = RedisManager()


async def get_redis_client() -> Optional[aioredis.Redis]:
    """
    FastAPI dependency to retrieve the active Redis client.
    """
    return redis_manager.get_client()
