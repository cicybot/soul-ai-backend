# 测试目录结构
tests/
├── unit/                    # 单元测试
│   ├── test_models.py
│   ├── test_services.py
│   └── test_redis_client.py
├── e2e/                     # 端到端测试
│   ├── test_api_endpoints.py
│   └── test_user_flow.py
├── conftest.py             # pytest 配置和 fixtures
└── test_db.py              # 测试数据库配置

# conftest.py 示例
import pytest
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from database import Base

# 测试数据库配置
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

@pytest.fixture(scope="session")
def event_loop():
    """创建事件循环用于异步测试"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture(scope="session")
async def test_engine():
    """创建测试数据库引擎"""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    
    # 创建所有表
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield engine
    
    # 清理
    await engine.dispose()

@pytest.fixture
async def test_db_session(test_engine):
    """创建测试数据库会话"""
    async_session_maker = async_sessionmaker(test_engine, expire_on_commit=False)
    
    async with async_session_maker() as session:
        yield session
        
        # 清理数据（保留表结构）
        async with session.begin():
            for table in reversed(Base.metadata.sorted_tables):
                await session.execute(table.delete())
        await session.commit()

# E2E 测试配置
@pytest.fixture
def api_base_url():
    return "http://localhost:8103"

# 单元测试示例 tests/unit/test_models.py
import pytest
from models import User, Soul, UserSoulRelation

@pytest.mark.asyncio
async def test_create_user(test_db_session):
    """测试用户创建"""
    user = User(username="testuser", is_subscribed=True)
    test_db_session.add(user)
    await test_db_session.commit()
    await test_db_session.refresh(user)
    
    assert user.id is not None
    assert user.username == "testuser"
    assert user.is_subscribed is True

@pytest.mark.asyncio
async def test_user_soul_relation(test_db_session):
    """测试用户-灵魂关系"""
    # 创建用户
    user = User(username="testuser")
    test_db_session.add(user)
    await test_db_session.commit()
    await test_db_session.refresh(user)
    
    # 创建灵魂
    soul = Soul(name="Test Soul", system_prompt="Hello")
    test_db_session.add(soul)
    await test_db_session.commit()
    await test_db_session.refresh(soul)
    
    # 创建关系
    relation = UserSoulRelation(
        user_id=user.id, 
        soul_id=soul.id, 
        intimacy=50, 
        possession=0.8
    )
    test_db_session.add(relation)
    await test_db_session.commit()
    await test_db_session.refresh(relation)
    
    assert relation.intimacy == 50
    assert relation.possession == 0.8

# E2E 测试示例 tests/e2e/test_api_endpoints.py
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_health_check(api_base_url):
    """测试健康检查端点"""
    async with AsyncClient() as client:
        response = await client.get(f"{api_base_url}/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "soul-ai-backend"

@pytest.mark.asyncio
async def test_root_endpoint(api_base_url):
    """测试根端点"""
    async with AsyncClient() as client:
        response = await client.get(f"{api_base_url}/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert data["status"] == "healthy"