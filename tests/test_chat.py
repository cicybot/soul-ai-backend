import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from database import Base
from models import User, Soul, UserSoulRelation
from services.user_service import UserSoulRelationService, UserService
from services.chat_service import ChatHistoryService
from services.ai_service import AIPromptService
from schemas.chat import ChatRequest

# Test database configuration
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test_chat.db"


@pytest.fixture(scope="session")
async def test_engine():
    """Create test database engine"""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)

    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    # Cleanup
    await engine.dispose()


@pytest.fixture
async def test_db_session(test_engine):
    """Create test database session"""
    async_session_maker = async_sessionmaker(test_engine, expire_on_commit=False)

    async with async_session_maker() as session:
        yield session

        # Clean up data after each test
        async with session.begin():
            for table in reversed(Base.metadata.sorted_tables):
                await session.execute(table.delete())
        await session.commit()


@pytest.fixture
async def sample_data(test_db_session):
    """Create sample user, soul, and relation data"""
    # Create user
    user = User(username="testuser", is_subscribed=False)
    test_db_session.add(user)
    await test_db_session.commit()
    await test_db_session.refresh(user)

    # Create soul
    soul = Soul(
        name="Test Soul",
        system_prompt="你是一个友善的AI助手",
        tags=["friendly", "cute"],
    )
    test_db_session.add(soul)
    await test_db_session.commit()
    await test_db_session.refresh(soul)

    # Create relation
    relation = UserSoulRelation(
        user_id=user.id, soul_id=soul.id, intimacy=10, possession=0.1, trial_count=1
    )
    test_db_session.add(relation)
    await test_db_session.commit()
    await test_db_session.refresh(relation)

    return {"user": user, "soul": soul, "relation": relation}


@pytest.mark.asyncio
async def test_can_chat_with_subscription(test_db_session, sample_data):
    """Test that subscribed users can always chat"""
    # Create subscribed user
    user_service = UserService(test_db_session)
    relation_service = UserSoulRelationService(test_db_session)

    # Update user to subscribed
    user = sample_data["user"]
    user.is_subscribed = True
    await test_db_session.commit()

    # Test can chat
    can_chat, relation = await relation_service.can_chat(
        user.id, sample_data["soul"].id
    )
    assert can_chat is True
    assert relation.trial_count == 1  # Should remain unchanged


@pytest.mark.asyncio
async def test_can_chat_with_trial_limit(test_db_session, sample_data):
    """Test trial limit for non-subscribed users"""
    relation_service = UserSoulRelationService(test_db_session)

    user = sample_data["user"]
    soul = sample_data["soul"]

    # Update trial count to 2 (limit)
    relation = sample_data["relation"]
    relation.trial_count = 2
    await test_db_session.commit()

    # Test cannot chat
    can_chat, relation = await relation_service.can_chat(user.id, soul.id)
    assert can_chat is False
    assert relation.trial_count == 2


@pytest.mark.asyncio
async def test_can_chat_below_trial_limit(test_db_session, sample_data):
    """Test that users below trial limit can chat"""
    relation_service = UserSoulRelationService(test_db_session)

    user = sample_data["user"]
    soul = sample_data["soul"]

    # Test can chat (trial_count = 1 < 2)
    can_chat, relation = await relation_service.can_chat(user.id, soul.id)
    assert can_chat is True
    assert relation.trial_count == 1


@pytest.mark.asyncio
async def test_update_after_chat(test_db_session, sample_data):
    """Test stats update after successful chat"""
    relation_service = UserSoulRelationService(test_db_session)

    user = sample_data["user"]
    soul = sample_data["soul"]

    # Initial stats
    initial_intimacy = sample_data["relation"].intimacy
    initial_trial_count = sample_data["relation"].trial_count

    # Update after chat
    updated_relation = await relation_service.update_after_chat(user.id, soul.id)

    # Check updates
    assert updated_relation.intimacy == initial_intimacy + 1
    assert updated_relation.trial_count == initial_trial_count + 1
    assert updated_relation.possession == min(1.0, updated_relation.intimacy / 100.0)


@pytest.mark.asyncio
async def test_chat_history_service():
    """Test Redis chat history service"""
    chat_service = ChatHistoryService()

    user_id = 1
    soul_id = 1

    # Clear any existing history
    await chat_service.clear_history(user_id, soul_id)

    # Add messages
    await chat_service.add_user_message(user_id, soul_id, "Hello")
    await chat_service.add_assistant_message(user_id, soul_id, '(微笑) "Hi there!" 😊')

    # Get history
    history = await chat_service.get_history(user_id, soul_id)

    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[0]["content"] == "Hello"
    assert history[1]["role"] == "assistant"
    assert "(微笑)" in history[1]["content"]


@pytest.mark.asyncio
async def test_ai_prompt_service():
    """Test AI prompt building and mood extraction"""
    ai_service = AIPromptService()

    # Test mood extraction
    reply_shy = '(害羞地低下头) "那个...你好" 😊'
    mood_shy = ai_service.extract_mood_from_reply(reply_shy)
    assert mood_shy == "shy"

    reply_happy = '(开心地笑着) "太好了！" ✨'
    mood_happy = ai_service.extract_mood_from_reply(reply_happy)
    assert mood_happy == "happy"

    # Test bracket format validation
    valid_format = '(动作) "对话" 😊'
    assert ai_service.validate_bracket_format(valid_format) is True

    invalid_format1 = '动作 "对话" 😊'  # Missing parentheses
    assert ai_service.validate_bracket_format(invalid_format1) is False

    invalid_format2 = "(动作) 对话 😊"  # Missing quotes
    assert ai_service.validate_bracket_format(invalid_format2) is False


@pytest.mark.asyncio
async def test_chat_request_schema():
    """Test chat request schema validation"""
    # Valid request
    valid_request = ChatRequest(user_id=1, soul_id=1, message="Hello")
    assert valid_request.user_id == 1
    assert valid_request.soul_id == 1
    assert valid_request.message == "Hello"


# Integration test for the full chat flow
@pytest.mark.asyncio
async def test_chat_flow_integration(test_db_session, sample_data):
    """Test complete chat flow integration"""
    from api.chat import chat
    from fastapi.testclient import TestClient
    from main import app

    client = TestClient(app)

    user = sample_data["user"]
    soul = sample_data["soul"]

    # Test chat request
    chat_request = {"user_id": user.id, "soul_id": soul.id, "message": "你好"}

    response = client.post("/api/v1/chat", json=chat_request)

    assert response.status_code == 200
    data = response.json()

    assert "reply" in data
    assert "mood" in data
    assert "stats" in data
    assert "upsell" in data
    assert data["upsell"] is False

    # Check bracket format in reply
    reply = data["reply"]
    assert reply.startswith("(")
    assert '"' in reply
    assert any(emoji in reply for emoji in ["😊", "✨", "🤔", "💕"])
