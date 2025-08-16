"""
Redis client for session state and caching.

This module provides a unified Redis client for managing session state,
conversation context, and caching across all tiers.
"""

import json
import logging
from typing import Optional, Any, Dict, List
import redis.asyncio as redis
from ..config import config

logger = logging.getLogger(__name__)


class RedisClient:
    """Redis client for session state and caching."""
    
    def __init__(self, url: Optional[str] = None):
        """Initialize Redis client."""
        self.url = url or config.REDIS_URL
        self.client: Optional[redis.Redis] = None
        self._connected = False
    
    async def connect(self) -> None:
        """Connect to Redis."""
        try:
            self.client = redis.from_url(
                self.url,
                decode_responses=True,
                password=config.REDIS_PASSWORD
            )
            await self.client.ping()
            self._connected = True
            logger.info("Connected to Redis")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise
    
    async def disconnect(self) -> None:
        """Disconnect from Redis."""
        if self.client:
            await self.client.close()
            self._connected = False
            logger.info("Disconnected from Redis")
    
    async def is_connected(self) -> bool:
        """Check if connected to Redis."""
        if not self.client or not self._connected:
            return False
        try:
            await self.client.ping()
            return True
        except Exception:
            self._connected = False
            return False
    
    # =============================================================================
    # SESSION MANAGEMENT
    # =============================================================================
    
    async def set_session(self, session_id: str, data: Dict[str, Any], ttl: int = 3600) -> bool:
        """Set session data with TTL."""
        if not await self.is_connected():
            return False
        
        try:
            key = f"session:{session_id}"
            await self.client.setex(key, ttl, json.dumps(data))
            logger.debug(f"Set session {session_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to set session {session_id}: {e}")
            return False
    
    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session data."""
        if not await self.is_connected():
            return None
        
        try:
            key = f"session:{session_id}"
            data = await self.client.get(key)
            if data:
                return json.loads(data)
            return None
        except Exception as e:
            logger.error(f"Failed to get session {session_id}: {e}")
            return None
    
    async def delete_session(self, session_id: str) -> bool:
        """Delete session data."""
        if not await self.is_connected():
            return False
        
        try:
            key = f"session:{session_id}"
            await self.client.delete(key)
            logger.debug(f"Deleted session {session_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete session {session_id}: {e}")
            return False
    
    # =============================================================================
    # CONVERSATION CONTEXT
    # =============================================================================
    
    async def set_conversation_context(self, conversation_id: str, context: Dict[str, Any]) -> bool:
        """Set conversation context."""
        if not await self.is_connected():
            return False
        
        try:
            key = f"conversation:{conversation_id}:context"
            await self.client.set(key, json.dumps(context))
            logger.debug(f"Set conversation context {conversation_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to set conversation context {conversation_id}: {e}")
            return False
    
    async def get_conversation_context(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Get conversation context."""
        if not await self.is_connected():
            return None
        
        try:
            key = f"conversation:{conversation_id}:context"
            data = await self.client.get(key)
            if data:
                return json.loads(data)
            return None
        except Exception as e:
            logger.error(f"Failed to get conversation context {conversation_id}: {e}")
            return None
    
    async def append_conversation_message(self, conversation_id: str, message: Dict[str, Any]) -> bool:
        """Append a message to conversation history."""
        if not await self.is_connected():
            return False
        
        try:
            key = f"conversation:{conversation_id}:messages"
            await self.client.lpush(key, json.dumps(message))
            # Keep only last 50 messages
            await self.client.ltrim(key, 0, 49)
            logger.debug(f"Appended message to conversation {conversation_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to append message to conversation {conversation_id}: {e}")
            return False
    
    async def get_conversation_messages(self, conversation_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent conversation messages."""
        if not await self.is_connected():
            return []
        
        try:
            key = f"conversation:{conversation_id}:messages"
            messages = await self.client.lrange(key, 0, limit - 1)
            return [json.loads(msg) for msg in messages]
        except Exception as e:
            logger.error(f"Failed to get conversation messages {conversation_id}: {e}")
            return []
    
    # =============================================================================
    # CACHING
    # =============================================================================
    
    async def set_cache(self, key: str, value: Any, ttl: int = 300) -> bool:
        """Set cache value with TTL."""
        if not await self.is_connected():
            return False
        
        try:
            await self.client.setex(key, ttl, json.dumps(value))
            return True
        except Exception as e:
            logger.error(f"Failed to set cache {key}: {e}")
            return False
    
    async def get_cache(self, key: str) -> Optional[Any]:
        """Get cache value."""
        if not await self.is_connected():
            return None
        
        try:
            data = await self.client.get(key)
            if data:
                return json.loads(data)
            return None
        except Exception as e:
            logger.error(f"Failed to get cache {key}: {e}")
            return None
    
    async def delete_cache(self, key: str) -> bool:
        """Delete cache value."""
        if not await self.is_connected():
            return False
        
        try:
            await self.client.delete(key)
            return True
        except Exception as e:
            logger.error(f"Failed to delete cache {key}: {e}")
            return False


# Global Redis client instance
redis_client = RedisClient()





