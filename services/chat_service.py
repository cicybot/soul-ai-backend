import json
import redis.asyncio as redis
from typing import List, Optional
from redis_client import get_redis_client


class ChatHistoryService:
    def __init__(self):
        self.redis_client = None

    async def _get_client(self):
        if not self.redis_client:
            self.redis_client = await get_redis_client()
        return self.redis_client

    async def add_message(self, user_id: int, soul_id: int, role: str, content: str):
        """Add a message to chat history"""
        client = await self._get_client()
        key = f"chat:{user_id}:{soul_id}"

        message = {
            "role": role,  # "user" or "assistant"
            "content": content,
        }

        # Add message to list (RPUSH to add to end)
        await client.rpush(key, json.dumps(message))

        # Keep only last 10 messages
        await client.ltrim(key, -10, -1)

        # Set expiration (1 hour)
        await client.expire(key, 3600)

    async def get_history(self, user_id: int, soul_id: int) -> List[dict]:
        """Get last 10 messages from chat history"""
        client = await self._get_client()
        key = f"chat:{user_id}:{soul_id}"

        messages = await client.lrange(key, 0, -1)

        history = []
        for msg in messages:
            try:
                history.append(json.loads(msg))
            except json.JSONDecodeError:
                continue

        return history

    async def clear_history(self, user_id: int, soul_id: int):
        """Clear chat history"""
        client = await self._get_client()
        key = f"chat:{user_id}:{soul_id}"
        await client.delete(key)

    async def add_user_message(self, user_id: int, soul_id: int, message: str):
        """Add user message to history"""
        await self.add_message(user_id, soul_id, "user", message)

    async def add_assistant_message(self, user_id: int, soul_id: int, reply: str):
        """Add assistant reply to history"""
        await self.add_message(user_id, soul_id, "assistant", reply)
