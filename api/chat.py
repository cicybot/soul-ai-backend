from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_async_session
from schemas.chat import ChatRequest, ChatResponse, UpsellResponse
from services.user_service import UserSoulRelationService, SoulService
from services.chat_service import ChatHistoryService
from services.ai_service import AIPromptService
import httpx
import os

router = APIRouter(prefix="/api/v1", tags=["chat"])


# Mock AI service - in production, replace with actual OpenAI API
class MockAIService:
    @staticmethod
    async def generate_response(prompt: str) -> str:
        """Mock AI response generation - replace with actual AI service"""
        # Simple mock responses based on prompt content
        if "天气" in prompt:
            return (
                '(开心地看着窗外) "今天天气真的很棒呢！阳光明媚的，让人心情都变好了" ☀️'
            )
        elif "喜欢" in prompt:
            return '(害羞地低下头，脸颊微红) "那个...我也很喜欢和你聊天呢" 💕'
        elif "吃饭" in prompt or "饿" in prompt:
            return (
                '(摸了摸肚子，有点不好意思) "确实有点饿了呢，要不要一起去吃点什么？" 🍜'
            )
        else:
            responses = [
                '(温柔地微笑着) "嗯嗯，我理解你的意思呢" 😊',
                '(眼睛闪闪发光) "真的吗？太有趣了！" ✨',
                '(思考着点点头) "让我想想...这个想法很棒呢" 🤔',
                '(开心地转了个圈) "和你聊天总是这么开心！" 🎉',
            ]
            import random

            return random.choice(responses)


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest, session: AsyncSession = Depends(get_async_session)
):
    """
    Chat endpoint with permission check and AI response
    """
    try:
        # Initialize services
        relation_service = UserSoulRelationService(session)
        soul_service = SoulService(session)
        chat_service = ChatHistoryService()
        ai_prompt_service = AIPromptService()

        # Check if user can chat with this soul
        can_chat, relation = await relation_service.can_chat(
            request.user_id, request.soul_id
        )

        if not can_chat:
            # Return upsell response - use ChatResponse with upsell=true
            return ChatResponse(
                reply="", mood="", stats={"intimacy": 0, "possession": 0.0}, upsell=True
            )

        # Get soul information
        soul = await soul_service.get_soul_by_id(request.soul_id)
        if not soul:
            raise HTTPException(status_code=404, detail="Soul not found")

        # Add user message to history
        await chat_service.add_user_message(
            request.user_id, request.soul_id, request.message
        )

        # Build AI prompt
        prompt = await ai_prompt_service.build_prompt(
            request.user_id,
            request.soul_id,
            soul.system_prompt or "你是一个友善的AI助手",
            request.message,
        )

        # Generate AI response
        ai_service = MockAIService()
        ai_reply = await ai_service.generate_response(prompt)

        # Validate bracket format
        if not ai_prompt_service.validate_bracket_format(ai_reply):
            # Fallback response if format is invalid
            ai_reply = '(微笑着) "嗯，我理解你说的话呢" 😊'

        # Extract mood from reply
        mood = ai_prompt_service.extract_mood_from_reply(ai_reply)

        # Add assistant reply to history
        await chat_service.add_assistant_message(
            request.user_id, request.soul_id, ai_reply
        )

        # Update stats after successful chat
        updated_relation = await relation_service.update_after_chat(
            request.user_id, request.soul_id
        )

        # Build response
        stats = {
            "intimacy": updated_relation.intimacy,
            "possession": float(updated_relation.possession),
        }

        return ChatResponse(reply=ai_reply, mood=mood, stats=stats, upsell=False)

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat service error: {str(e)}")


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "chat"}
