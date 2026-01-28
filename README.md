# Soul AI Backend

FastAPI backend for Soul AI chat application with SQLite database and Redis caching.

## Features

- Async FastAPI application
- SQLite database with SQLAlchemy ORM
- Redis for chat context caching
- User and Soul management system
- Intimacy and possession tracking

## Installation

```bash
pip install -r requirements.txt
```

## Environment Variables

Create `.env` file:
```
DATABASE_URL=sqlite+aiosqlite:///./soul_ai.db
REDIS_URL=redis://localhost:6379
REDIS_PASSWORD=your_redis_password
```

## Models

### User
- id: Integer (Primary Key)
- username: String (Unique)
- is_subscribed: Boolean (Default: False)

### Soul
- id: Integer (Primary Key)
- name: String
- avatar_url: String (Optional)
- system_prompt: String
- tags: JSON (Optional)

### UserSoulRelation
- id: Integer (Primary Key)
- user_id: Foreign Key to users
- soul_id: Foreign Key to souls
- intimacy: Integer (Default: 0)
- possession: Float (Default: 0.0)
- trial_count: Integer (Default: 0)