"""
Supabase client for conversation logging and persistent storage.

This module provides a unified Supabase client for storing conversation data,
user information, and analytics across all tiers with connection management.
"""

import logging
import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime
from supabase import create_client, Client
from ..config import config

logger = logging.getLogger(__name__)


class SupabaseClient:
    """Supabase client for conversation logging and persistent storage."""
    
    def __init__(self, url: Optional[str] = None, key: Optional[str] = None):
        """Initialize Supabase client."""
        self.url = url or config.SUPABASE_URL
        self.key = key or config.SUPABASE_KEY
        self.client: Optional[Client] = None
        self._connected = False
        self._lock = asyncio.Lock()
    
    async def connect(self) -> None:
        """Connect to Supabase."""
        async with self._lock:
            if self._connected:
                return
                
            if not self.url or not self.key:
                logger.warning("Supabase URL or key not configured")
                return
            
            try:
                self.client = create_client(self.url, self.key)
                self._connected = True
                logger.info("Connected to Supabase")
            except Exception as e:
                logger.error(f"Failed to connect to Supabase: {e}")
                raise
    
    async def disconnect(self) -> None:
        """Disconnect from Supabase."""
        async with self._lock:
            if self.client:
                try:
                    # Supabase client doesn't have explicit disconnect method
                    # but we can clean up our reference
                    self.client = None
                    self._connected = False
                    logger.info("Disconnected from Supabase")
                except Exception as e:
                    logger.warning(f"Error disconnecting from Supabase: {e}")
    
    def is_connected(self) -> bool:
        """Check if connected to Supabase."""
        return self._connected and self.client is not None
    
    async def get_connection_info(self) -> Dict[str, Any]:
        """Get connection information."""
        return {
            "status": "connected" if self.is_connected() else "disconnected",
            "url": self.url,
            "has_key": bool(self.key)
        }
    
    # =============================================================================
    # CONVERSATION LOGGING
    # =============================================================================
    
    async def log_conversation_start(self, conversation_id: str, metadata: Dict[str, Any]) -> bool:
        """Log the start of a conversation."""
        if not self.is_connected():
            return False
        
        try:
            data = {
                "conversation_id": conversation_id,
                "started_at": datetime.utcnow().isoformat(),
                "metadata": metadata,
                "status": "active"
            }
            
            result = self.client.table("conversations").insert(data).execute()
            logger.debug(f"Logged conversation start {conversation_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to log conversation start {conversation_id}: {e}")
            return False
    
    async def log_conversation_end(self, conversation_id: str, summary: Optional[str] = None) -> bool:
        """Log the end of a conversation."""
        if not self.is_connected():
            return False
        
        try:
            data = {
                "ended_at": datetime.utcnow().isoformat(),
                "status": "completed",
                "summary": summary
            }
            
            result = self.client.table("conversations").update(data).eq("conversation_id", conversation_id).execute()
            logger.debug(f"Logged conversation end {conversation_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to log conversation end {conversation_id}: {e}")
            return False
    
    async def log_message(self, conversation_id: str, message: Dict[str, Any]) -> bool:
        """Log a message in a conversation."""
        if not self.is_connected():
            return False
        
        try:
            data = {
                "conversation_id": conversation_id,
                "timestamp": datetime.utcnow().isoformat(),
                "role": message.get("role", "unknown"),
                "content": message.get("content", ""),
                "metadata": message.get("metadata", {})
            }
            
            result = self.client.table("messages").insert(data).execute()
            logger.debug(f"Logged message in conversation {conversation_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to log message in conversation {conversation_id}: {e}")
            return False
    
    async def get_conversation_history(self, conversation_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get conversation history."""
        if not self.is_connected():
            return []
        
        try:
            result = self.client.table("messages").select("*").eq("conversation_id", conversation_id).order("timestamp", desc=True).limit(limit).execute()
            return result.data
        except Exception as e:
            logger.error(f"Failed to get conversation history {conversation_id}: {e}")
            return []
    
    # =============================================================================
    # USER MANAGEMENT
    # =============================================================================
    
    async def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user information."""
        if not self.is_connected():
            return None
        
        try:
            result = self.client.table("users").select("*").eq("id", user_id).execute()
            if result.data:
                return result.data[0]
            return None
        except Exception as e:
            logger.error(f"Failed to get user {user_id}: {e}")
            return None
    
    async def create_user(self, user_data: Dict[str, Any]) -> bool:
        """Create a new user."""
        if not self.is_connected():
            return False
        
        try:
            result = self.client.table("users").insert(user_data).execute()
            logger.debug(f"Created user {user_data.get('id')}")
            return True
        except Exception as e:
            logger.error(f"Failed to create user: {e}")
            return False
    
    async def update_user(self, user_id: str, user_data: Dict[str, Any]) -> bool:
        """Update user information."""
        if not self.is_connected():
            return False
        
        try:
            result = self.client.table("users").update(user_data).eq("id", user_id).execute()
            logger.debug(f"Updated user {user_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to update user {user_id}: {e}")
            return False
    
    # =============================================================================
    # ANALYTICS
    # =============================================================================
    
    async def log_analytics_event(self, event_type: str, data: Dict[str, Any]) -> bool:
        """Log an analytics event."""
        if not self.is_connected():
            return False
        
        try:
            event_data = {
                "event_type": event_type,
                "timestamp": datetime.utcnow().isoformat(),
                "data": data
            }
            
            result = self.client.table("analytics_events").insert(event_data).execute()
            logger.debug(f"Logged analytics event {event_type}")
            return True
        except Exception as e:
            logger.error(f"Failed to log analytics event {event_type}: {e}")
            return False
    
    async def get_conversation_analytics(self, conversation_id: str) -> Dict[str, Any]:
        """Get analytics for a conversation."""
        if not self.is_connected():
            return {}
        
        try:
            # Get conversation details
            conv_result = self.client.table("conversations").select("*").eq("conversation_id", conversation_id).execute()
            
            # Get message count
            msg_result = self.client.table("messages").select("id", count="exact").eq("conversation_id", conversation_id).execute()
            
            # Get analytics events
            events_result = self.client.table("analytics_events").select("*").eq("data->conversation_id", conversation_id).execute()
            
            analytics = {
                "conversation": conv_result.data[0] if conv_result.data else None,
                "message_count": msg_result.count or 0,
                "events": events_result.data
            }
            
            return analytics
        except Exception as e:
            logger.error(f"Failed to get conversation analytics {conversation_id}: {e}")
            return {}


# Global Supabase client instance
supabase_client = SupabaseClient()






