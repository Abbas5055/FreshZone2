from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import redis
import json
from datetime import datetime, timedelta
from typing import Optional, Any
from .config import settings

# PostgreSQL setup
engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Redis setup
redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class RedisService:
    """Redis service for caching and session management"""

    def __init__(self):
        self.client = redis_client

    async def set_json(self, key: str, value: Any, expire: Optional[int] = None):
        """Set JSON value in Redis"""
        json_value = json.dumps(value, default=str)
        return self.client.set(key, json_value, ex=expire)

    async def get_json(self, key: str) -> Optional[Any]:
        """Get JSON value from Redis"""
        value = self.client.get(key)
        if value:
            return json.loads(value)
        return None

    async def delete(self, key: str):
        """Delete key from Redis"""
        return self.client.delete(key)

    async def set_cart(self, user_id: str, cart_data: dict):
        """Set user cart in Redis"""
        key = f"cart:{user_id}"
        return await self.set_json(key, cart_data, expire=86400)  # 24 hours

    async def get_cart(self, user_id: str) -> Optional[dict]:
        """Get user cart from Redis"""
        key = f"cart:{user_id}"
        return await self.get_json(key)

    async def set_session(self, session_token: str, user_data: dict):
        """Set user session in Redis"""
        key = f"session:{session_token}"
        expire = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        return await self.set_json(key, user_data, expire=expire)

    async def get_session(self, session_token: str) -> Optional[dict]:
        """Get user session from Redis"""
        key = f"session:{session_token}"
        return await self.get_json(key)

    async def invalidate_session(self, session_token: str):
        """Invalidate user session"""
        key = f"session:{session_token}"
        return await self.delete(key)

redis_service = RedisService()