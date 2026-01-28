from pydantic import BaseModel
from typing import Optional


class ChatRequest(BaseModel):
    user_id: int
    soul_id: int
    message: str


class ChatStats(BaseModel):
    intimacy: int
    possession: float


class ChatResponse(BaseModel):
    reply: str
    mood: str
    stats: ChatStats
    upsell: bool = False


class UpsellResponse(BaseModel):
    upsell: bool = True
