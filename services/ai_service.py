import random
from typing import List, Dict
from services.chat_service import ChatHistoryService


class AIPromptService:
    def __init__(self):
        self.chat_service = ChatHistoryService()

    async def build_prompt(
        self, user_id: int, soul_id: int, system_prompt: str, user_message: str
    ) -> str:
        """Build AI prompt with system prompt, history, and format instructions"""

        # Get chat history
        history = await self.chat_service.get_history(user_id, soul_id)

        # Build conversation context
        conversation_context = ""
        if history:
            conversation_context = "\n\n对话历史:\n"
            for msg in history[-5:]:  # Include last 5 messages for context
                role = "用户" if msg["role"] == "user" else "你"
                conversation_context += f"{role}: {msg['content']}\n"

        # Format instructions for bracket literature
        format_instructions = """
重要回复格式要求：
你必须使用"括号文学"格式回复，具体结构：
(动作/心理描写) + 台词内容 + Emoji表情

示例格式：
(害羞地低下头，手指轻轻绕着头发) "那个...今天天气真好呢" 😊
(惊讶地睁大眼睛，嘴角微微上扬) "真的吗？太好了！" ✨
(思考着，眼神有些迷茫) "让我想想...应该是这样的吧" 🤔

每次回复都必须包含：
1. 括号内的动作或心理描写
2. 引号内的对话内容  
3. 结尾的Emoji表情
"""

        # Complete prompt
        full_prompt = f"""{system_prompt}

{format_instructions}

{conversation_context}

当前用户消息: {user_message}

请严格按照括号文学格式回复："""

        return full_prompt

    def extract_mood_from_reply(self, reply: str) -> str:
        """Extract mood from AI reply based on content analysis"""
        reply_lower = reply.lower()

        # Mood keywords mapping
        mood_keywords = {
            "shy": ["害羞", "脸红", "低下头", "不好意思", "紧张"],
            "happy": ["开心", "高兴", "兴奋", "笑", "愉快"],
            "sad": ["难过", "伤心", "失落", "哭", "沮丧"],
            "angry": ["生气", "愤怒", "不爽", "恼火", "讨厌"],
            "surprised": ["惊讶", "震惊", "意外", "不敢相信", "哇"],
            "thinking": ["思考", "想想", "考虑", "琢磨", "犹豫"],
            "loving": ["喜欢", "爱", "心动", "温柔", "甜蜜"],
            "confused": ["困惑", "迷茫", "不懂", "奇怪", "搞不清"],
            "calm": ["平静", "淡定", "从容", "安静", "冷静"],
        }

        # Check for mood keywords
        for mood, keywords in mood_keywords.items():
            if any(keyword in reply_lower for keyword in keywords):
                return mood

        # Default mood based on emoji
        if "😊" in reply or "😄" in reply or "🙂" in reply:
            return "happy"
        elif "😢" in reply or "😭" in reply or "💔" in reply:
            return "sad"
        elif "😡" in reply or "😠" in reply or "👿" in reply:
            return "angry"
        elif "😮" in reply or "😲" in reply or "🤯" in reply:
            return "surprised"
        elif "🤔" in reply or "💭" in reply or "🧐" in reply:
            return "thinking"
        elif "❤️" in reply or "💕" in reply or "💖" in reply:
            return "loving"
        elif "😕" in reply or "😟" in reply or "🤷" in reply:
            return "confused"
        else:
            return "calm"  # Default mood

    def validate_bracket_format(self, reply: str) -> bool:
        """Validate if reply follows bracket literature format"""
        # Check if reply starts with '(' and contains ')'
        if not reply.startswith("(") or ")" not in reply:
            return False

        # Check if contains quotes
        if '"' not in reply or '"' not in reply[reply.find(")") :]:
            return False

        # Check if contains emoji (simple check for common emoji patterns)
        emoji_patterns = [
            "😀",
            "😁",
            "😂",
            "🤣",
            "😃",
            "😄",
            "😅",
            "😆",
            "😉",
            "😊",
            "😋",
            "😎",
            "😍",
            "😘",
            "😗",
            "😙",
            "😚",
            "🙂",
            "🤗",
            "🤩",
            "🤔",
            "🤨",
            "😐",
            "😑",
            "😶",
            "🙄",
            "😏",
            "😣",
            "😥",
            "😮",
            "🤐",
            "😯",
            "😪",
            "😫",
            "😴",
            "😌",
            "😛",
            "😜",
            "😝",
            "🤤",
            "😒",
            "😓",
            "😔",
            "😕",
            "🙃",
            "🤑",
            "😲",
            "☹️",
            "🙁",
            "😖",
            "😞",
            "😟",
            "😤",
            "😢",
            "😭",
            "😦",
            "😧",
            "😨",
            "😩",
            "🤯",
            "😬",
            "😰",
            "😱",
            "🥵",
            "🥶",
            "😳",
            "🤪",
            "😵",
            "🥴",
            "😠",
            "😡",
            "🤬",
            "😷",
            "🤒",
            "🤕",
            "🤢",
            "🤮",
            "🤧",
            "😇",
            "🤠",
            "🥳",
            "🥺",
            "🤻",
            "🤫",
            "🤭",
            "🧐",
            "🤓",
        ]

        has_emoji = any(emoji in reply for emoji in emoji_patterns)

        return has_emoji
