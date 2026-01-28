import redis.asyncio as redis
import os
from dotenv import load_dotenv

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://:pwd123456@localhost:6379")

redis_client = redis.from_url(REDIS_URL, decode_responses=True)


async def get_redis_client():
    return redis_client


async def cache_chat_context(user_id: int, soul_id: int, context: str):
    key = f"chat:{user_id}:{soul_id}"
    await redis_client.set(key, context, ex=3600)  # Cache for 1 hour


async def get_cached_chat_context(user_id: int, soul_id: int):
    key = f"chat:{user_id}:{soul_id}"
    return await redis_client.get(key)


async def clear_chat_cache(user_id: int, soul_id: int):
    key = f"chat:{user_id}:{soul_id}"
    await redis_client.delete(key)
