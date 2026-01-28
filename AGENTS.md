# AGENTS.md - Agent Development Guidelines

This file contains guidelines and commands for agentic coding agents working in this repository.

## Build & Test Commands

### Environment Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Start development server with hot reload
./start.sh 8103 true

# Start production server
./start.sh 8103 false

# Start with robust auto-repair script
./start_robust.sh 8103
```

### Testing
```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_users.py

# Run single test function
pytest tests/test_users.py::test_create_user -v

# Run tests with coverage
pytest --cov=app --cov-report=html

# Run tests in watch mode
pytest -f

# Run tests with test database
TEST_DATABASE_URL="sqlite+aiosqlite:///./test.db" pytest

# Run E2E tests against localhost:8103
pytest tests/e2e/ --base-url=http://localhost:8103
```
```

### Code Quality
```bash
# Format code
black .

# Lint code
flake8 .

# Type checking
mypy .

# Run all quality checks together
black . && flake8 . && mypy .
```

### Pre-push Hook Commands
```bash
# Install pre-push hook for automated testing
# The hook is located at .git/hooks/pre-push and automatically:
# 1. Runs unit tests (pytest tests/unit/ -v)
# 2. Checks if server is running on port 8103
# 3. Runs E2E tests (pytest tests/e2e/ --base-url=http://localhost:8103 -v)
# 4. Blocks push if any tests fail

# Manual testing commands
pytest tests/unit/ -v
pytest tests/e2e/ --base-url=http://localhost:8103 -v
```

## Code Style Guidelines

### Import Organization
- Standard library imports first
- Third-party imports second
- Local application imports last
- Use absolute imports for local modules
- Group related imports together

```python
# Standard library
import os
from typing import Optional, List

# Third-party
from fastapi import FastAPI, HTTPException
from sqlalchemy import Column, Integer

# Local imports
from database import Base
from models import User
```

### Type Hints
- All functions must have type hints
- Use Optional for nullable values
- Use List, Dict for collections
- Return types must be explicit

```python
async def create_user(
    username: str, 
    is_subscribed: bool = False
) -> User:
    pass

def get_user_by_id(user_id: int) -> Optional[User]:
    pass
```

### Naming Conventions
- **Variables**: snake_case
- **Functions**: snake_case
- **Classes**: PascalCase
- **Constants**: UPPER_SNAKE_CASE
- **Private methods**: prefix with underscore

```python
class UserService:
    MAX_RETRIES = 3
    
    def __init__(self, db_session: AsyncSession):
        self.db = db_session
    
    async def _validate_user(self, user_data: dict) -> bool:
        pass
    
    async def create_user(self, username: str) -> User:
        pass
```

### Error Handling
- Use specific HTTP status codes
- Create custom exceptions for business logic
- Always include meaningful error messages
- Use try-except blocks for external dependencies

```python
from fastapi import HTTPException

class UserNotFoundError(Exception):
    pass

async def get_user(user_id: int) -> User:
    try:
        user = await user_service.get_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=404, 
                detail=f"User {user_id} not found"
            )
        return user
    except DatabaseError as e:
        raise HTTPException(
            status_code=500, 
            detail="Database operation failed"
        )
```

### Async/Await Patterns
- All database operations must be async
- Use async_session_maker for database sessions
- Always await async functions
- Use proper context managers

```python
from database import get_async_session

async def create_user(user_data: dict) -> User:
    async for session in get_async_session():
        try:
            user = User(**user_data)
            session.add(user)
            await session.commit()
            await session.refresh(user)
            return user
        except Exception as e:
            await session.rollback()
            raise
```

### API Design
- Use Pydantic models for request/response
- Include proper status codes
- Document endpoints with descriptions
- Use dependency injection for services

```python
from pydantic import BaseModel

class UserCreate(BaseModel):
    username: str
    is_subscribed: bool = False

class UserResponse(BaseModel):
    id: int
    username: str
    is_subscribed: bool
    
    class Config:
        from_attributes = True

@app.post("/users", response_model=UserResponse)
async def create_user(user_data: UserCreate) -> UserResponse:
    pass
```

### Database Patterns
- Use SQLAlchemy ORM models
- Define relationships explicitly
- Use proper foreign key constraints
- Include indexes for frequently queried fields

```python
class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    
    soul_relations = relationship("UserSoulRelation", back_populates="user")
```

### Redis Integration
- Use async Redis client
- Implement proper cache keys
- Set expiration times for cached data
- Handle Redis connection errors gracefully

```python
from redis_client import cache_chat_context, get_cached_chat_context

async def get_chat_history(user_id: int, soul_id: int) -> Optional[str]:
    # Try cache first
    cached = await get_cached_chat_context(user_id, soul_id)
    if cached:
        return cached
    
    # Fetch from database
    history = await db.get_chat_history(user_id, soul_id)
    
    # Cache for future requests
    await cache_chat_context(user_id, soul_id, history)
    return history
```

### File Structure
```
app/
├── main.py              # FastAPI application entry point
├── database.py          # Database configuration
├── models.py            # SQLAlchemy ORM models
├── redis_client.py      # Redis client and utilities
├── schemas/             # Pydantic models
├── services/            # Business logic
├── api/                 # API route handlers
└── tests/               # Test files
```

### Testing Guidelines
- Write unit tests for all business logic
- Use pytest fixtures for test setup
- Mock external dependencies
- Test both success and failure cases
- Maintain >80% code coverage

```python
import pytest
from unittest.mock import AsyncMock

@pytest.fixture
async def mock_db_session():
    session = AsyncMock()
    yield session

@pytest.mark.asyncio
async def test_create_user_success(mock_db_session):
    user_service = UserService(mock_db_session)
    user = await user_service.create_user("testuser")
    assert user.username == "testuser"
```

## Development Workflow

1. Create feature branch from main
2. Write tests first (TDD approach)
3. Implement functionality
4. Run code quality checks
5. Ensure all tests pass
6. Submit pull request for review

## Pre-push Hook Implementation

To ensure code quality before pushing to remote repository, create a git pre-push hook:

```bash
#!/bin/sh
# .git/hooks/pre-push

echo "🔍 Running pre-push checks..."

# Run unit tests
echo "📋 Running unit tests..."
if ! pytest tests/unit/ -v; then
    echo "❌ Unit tests failed. Push aborted."
    exit 1
fi

# Check if server is running on port 8103
if ! lsof -i:8103 >/dev/null 2>&1; then
    echo "❌ Server not running on port 8103. Please start the server first."
    exit 1
fi

# Run E2E tests
echo "🌐 Running E2E tests..."
if ! pytest tests/e2e/ --base-url=http://localhost:8103 -v; then
    echo "❌ E2E tests failed. Push aborted."
    exit 1
fi

echo "✅ All tests passed. Proceeding with push."
exit 0
```

### Test Database Configuration

For E2E tests, use a separate test database:

```python
# In test configuration
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

# Override database URL in tests
@pytest.fixture
async def test_db():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async_session_maker = async_sessionmaker(engine, expire_on_commit=False)
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield async_session_maker
    
    await engine.dispose()
```

## Security Guidelines

- Never commit secrets or API keys
- Use environment variables for configuration
- Validate all input data
- Implement proper authentication/authorization
- Use parameterized queries to prevent SQL injection
- Always use test databases for automated testing
- Never test against production databases