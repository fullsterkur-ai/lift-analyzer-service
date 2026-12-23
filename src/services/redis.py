import redis.asyncio as redis

from src.core.config import config
from src.core.logger import logger


class RedisClient(redis.Redis):
  def __init__(self, url: str):
    pool = redis.ConnectionPool.from_url(url, decode_responses=True)
    super().__init__(connection_pool=pool)

  async def connect(self):
    await self.ping()
    logger.info("Connected to redis")

  async def disconnect(self):
    await self.aclose(close_connection_pool=True)
    logger.info("Closed redis connection")


redis_client = RedisClient(config.redis.url)
