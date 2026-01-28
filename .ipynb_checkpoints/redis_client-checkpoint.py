import os
import json
import redis.asyncio as redis
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv

load_dotenv()

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD", None)


class RedisClient:
    def __init__(self):
        self.redis = None

    async def connect(self):
        self.redis = redis.from_url(
            REDIS_URL, password=REDIS_PASSWORD, encoding="utf-8", decode_responses=True
        )
        await self.redis.ping()

    async def close(self):
        if self.redis:
            await self.redis.close()

    async def cache_chat_context(
        self, user_id: int, soul_id: int, context: List[Dict[str, Any]], ttl: int = 3600
    ):
        key = f"chat_context:{user_id}:{soul_id}"
        await self.redis.setex(key, ttl, json.dumps(context))

    async def get_chat_context(
        self, user_id: int, soul_id: int
    ) -> Optional[List[Dict[str, Any]]]:
        key = f"chat_context:{user_id}:{soul_id}"
        context = await self.redis.get(key)
        if context:
            return json.loads(context)
        return None

    async def clear_chat_context(self, user_id: int, soul_id: int):
        key = f"chat_context:{user_id}:{soul_id}"
        await self.redis.delete(key)

    async def cache_user_session(
        self, user_id: int, session_data: Dict[str, Any], ttl: int = 7200
    ):
        key = f"user_session:{user_id}"
        await self.redis.setex(key, ttl, json.dumps(session_data))

    async def get_user_session(self, user_id: int) -> Optional[Dict[str, Any]]:
        key = f"user_session:{user_id}"
        session = await self.redis.get(key)
        if session:
            return json.loads(session)
        return None

    async def invalidate_user_session(self, user_id: int):
        key = f"user_session:{user_id}"
        await self.redis.delete(key)


redis_client = RedisClient()
