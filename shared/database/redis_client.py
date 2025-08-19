"""
Redis client for session state and caching.

This module provides a unified Redis client for managing session state,
conversation context, and caching across all tiers with proper connection pooling.
"""

import json
import logging
import asyncio
from typing import Optional, Any, Dict, List
import redis.asyncio as redis
from redis.asyncio import ConnectionPool
from ..config import config

logger = logging.getLogger(__name__)


class RedisClient:
    """Redis client for session state and caching with connection pooling."""
    
    def __init__(self, host: Optional[str] = None, port: Optional[int] = None, password: Optional[str] = None, db: Optional[int] = None, max_connections: int = 20):
        """Initialize Redis client with connection pooling."""
        self.host = host or config.REDIS_HOST
        self.port = port or config.REDIS_PORT
        self.password = password or config.REDIS_PASSWORD
        self.db = db or config.REDIS_DB
        self.max_connections = max_connections
        self.pool: Optional[ConnectionPool] = None
        self.client: Optional[redis.Redis] = None
        self._connected = False
        self._lock = asyncio.Lock()
    
    async def connect(self) -> None:
        """Connect to Redis with connection pooling."""
        async with self._lock:
            if self._connected:
                return
                
            try:
                # Create connection pool
                self.pool = ConnectionPool(
                    host=self.host,
                    port=self.port,
                    password=self.password,
                    db=self.db,
                    max_connections=self.max_connections,
                    decode_responses=True,
                    retry_on_timeout=True,
                    socket_keepalive=True,
                    socket_keepalive_options={},
                    health_check_interval=30
                )
                
                # Create client with pool
                self.client = redis.Redis(connection_pool=self.pool)
                
                # Test connection
                await self.client.ping()
                self._connected = True
                logger.info(f"Connected to Redis with connection pool (max_connections={self.max_connections})")
                
            except Exception as e:
                logger.error(f"Failed to connect to Redis: {e}")
                await self._cleanup()
                raise
    
    async def disconnect(self) -> None:
        """Disconnect from Redis and cleanup connection pool."""
        async with self._lock:
            await self._cleanup()
    
    async def _cleanup(self) -> None:
        """Clean up connections and pool."""
        if self.client:
            try:
                await self.client.close()
            except Exception as e:
                logger.warning(f"Error closing Redis client: {e}")
            finally:
                self.client = None
        
        if self.pool:
            try:
                await self.pool.disconnect()
            except Exception as e:
                logger.warning(f"Error disconnecting Redis pool: {e}")
            finally:
                self.pool = None
        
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
    
    async def get_connection_info(self) -> Dict[str, Any]:
        """Get connection pool information."""
        if not self.pool:
            return {"status": "not_connected"}
        
        try:
            return {
                "status": "connected" if self._connected else "disconnected",
                "pool_size": self.pool._pool.size,
                "available_connections": len(self.pool._pool._available_connections),
                "in_use_connections": len(self.pool._pool._in_use_connections),
                "max_connections": self.max_connections
            }
        except Exception as e:
            logger.error(f"Error getting connection info: {e}")
            return {"status": "error", "error": str(e)}
    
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
redis_client = RedisClient()  # Uses config values by default






