"""
Database manager for centralized connection management.

This module provides a unified interface for managing all database connections
with proper connection pooling, lifecycle management, and cleanup.
"""

import asyncio
import logging
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager

from .redis_client import RedisClient
from .supabase_client import SupabaseClient
from ..config import config

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Centralized database connection manager."""
    
    def __init__(self):
        """Initialize database manager."""
        self.redis_client = RedisClient()
        self.supabase_client = SupabaseClient()
        self._initialized = False
        self._lock = asyncio.Lock()
    
    async def initialize(self) -> None:
        """Initialize all database connections."""
        async with self._lock:
            if self._initialized:
                return
            
            logger.info("Initializing database connections...")
            
            # Initialize Redis
            try:
                await self.redis_client.connect()
                logger.info("Redis connection initialized")
            except Exception as e:
                logger.error(f"Failed to initialize Redis: {e}")
                # Don't fail completely if Redis is not available
                if config.ENVIRONMENT == "production":
                    raise
            
            # Initialize Supabase
            try:
                await self.supabase_client.connect()
                logger.info("Supabase connection initialized")
            except Exception as e:
                logger.error(f"Failed to initialize Supabase: {e}")
                # Don't fail completely if Supabase is not available
                if config.ENVIRONMENT == "production":
                    raise
            
            self._initialized = True
            logger.info("Database connections initialized successfully")
    
    async def shutdown(self) -> None:
        """Shutdown all database connections."""
        async with self._lock:
            if not self._initialized:
                return
            
            logger.info("Shutting down database connections...")
            
            # Shutdown Redis
            try:
                await self.redis_client.disconnect()
                logger.info("Redis connection closed")
            except Exception as e:
                logger.error(f"Error closing Redis connection: {e}")
            
            # Shutdown Supabase
            try:
                await self.supabase_client.disconnect()
                logger.info("Supabase connection closed")
            except Exception as e:
                logger.error(f"Error closing Supabase connection: {e}")
            
            self._initialized = False
            logger.info("Database connections shut down successfully")
    
    async def get_connection_status(self) -> Dict[str, Any]:
        """Get status of all database connections."""
        redis_info = await self.redis_client.get_connection_info()
        supabase_info = await self.supabase_client.get_connection_info()
        
        return {
            "redis": redis_info,
            "supabase": supabase_info,
            "initialized": self._initialized
        }
    
    async def health_check(self) -> Dict[str, bool]:
        """Perform health check on all database connections."""
        redis_healthy = await self.redis_client.is_connected()
        supabase_healthy = self.supabase_client.is_connected()
        
        return {
            "redis": redis_healthy,
            "supabase": supabase_healthy,
            "overall": redis_healthy and supabase_healthy
        }
    
    @asynccontextmanager
    async def get_redis_connection(self):
        """Context manager for Redis operations."""
        if not self._initialized:
            await self.initialize()
        
        try:
            yield self.redis_client
        except Exception as e:
            logger.error(f"Redis operation failed: {e}")
            raise
    
    @asynccontextmanager
    async def get_supabase_connection(self):
        """Context manager for Supabase operations."""
        if not self._initialized:
            await self.initialize()
        
        try:
            yield self.supabase_client
        except Exception as e:
            logger.error(f"Supabase operation failed: {e}")
            raise


# Global database manager instance
db_manager = DatabaseManager()


async def initialize_database():
    """Initialize the global database manager."""
    await db_manager.initialize()


async def shutdown_database():
    """Shutdown the global database manager."""
    await db_manager.shutdown()


async def get_database_status():
    """Get the status of all database connections."""
    return await db_manager.get_connection_status()


async def health_check():
    """Perform health check on all database connections."""
    return await db_manager.health_check()




