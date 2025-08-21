"""
Conversation management database operations for the voice agent platform.
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from uuid import uuid4

from shared.config import config
from shared.models.conversation import (
    Conversation, ConversationMessage, ConversationAnalytics, ConversationContext,
    ConversationStatus, MessageRole, ConversationType
)
from shared.database import db_manager

logger = logging.getLogger(__name__)


class ConversationManager:
    """Manages conversation-related database operations."""
    
    def __init__(self):
        self.redis_client = None
        self.supabase_client = None
    
    async def initialize(self):
        """Initialize database connections."""
        await db_manager.initialize()
        self.redis_client = db_manager.redis_client
        self.supabase_client = db_manager.supabase_client
    
    async def close(self):
        """Close database connections."""
        await db_manager.shutdown()
    
    # =============================================================================
    # CONVERSATION OPERATIONS
    # =============================================================================
    
    async def create_conversation(self, conversation_data: Dict[str, Any]) -> Conversation:
        """Create a new conversation in the database."""
        try:
            # Generate unique ID
            conversation_id = str(uuid4())
            conversation_data['id'] = conversation_id
            conversation_data['created_at'] = datetime.utcnow()
            conversation_data['updated_at'] = datetime.utcnow()
            
            # Create conversation object
            conversation = Conversation(**conversation_data)
            
            # Store in Supabase
            if self.supabase_client and self.supabase_client.client:
                # Convert datetime objects to ISO strings for JSON serialization
                conv_dict = conversation.model_dump()
                conv_dict['created_at'] = conv_dict['created_at'].isoformat() if conv_dict['created_at'] else None
                conv_dict['updated_at'] = conv_dict['updated_at'].isoformat() if conv_dict['updated_at'] else None
                conv_dict['started_at'] = conv_dict['started_at'].isoformat() if conv_dict['started_at'] else None
                conv_dict['ended_at'] = conv_dict['ended_at'].isoformat() if conv_dict.get('ended_at') else None
                
                response = self.supabase_client.client.table("conversations").insert(conv_dict).execute()
                if response.data:
                    logger.info(f"Created conversation {conversation_id} in Supabase")
            
            # Cache in Redis
            if self.redis_client:
                cache_key = f"conversation:{conversation_id}"
                await self.redis_client.setex(
                    cache_key,
                    3600,  # 1 hour cache
                    json.dumps(conv_dict)
                )
                logger.info(f"Cached conversation {conversation_id} in Redis")
            
            return conversation
            
        except Exception as e:
            logger.error(f"Error creating conversation: {e}")
            raise
    
    async def get_conversation(self, conversation_id: str) -> Optional[Conversation]:
        """Get a conversation by ID."""
        try:
            # Try Redis cache first
            if self.redis_client:
                cache_key = f"conversation:{conversation_id}"
                cached_data = await self.redis_client.get(cache_key)
                if cached_data:
                    conv_dict = json.loads(cached_data)
                    return Conversation(**conv_dict)
            
            # Get from Supabase
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("conversations").select("*").eq("id", conversation_id).execute()
                if response.data:
                    conv_dict = response.data[0]
                    conversation = Conversation(**conv_dict)
                    
                    # Cache in Redis
                    if self.redis_client:
                        await self.redis_client.setex(
                            cache_key,
                            3600,
                            json.dumps(conv_dict)
                        )
                    
                    return conversation
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting conversation {conversation_id}: {e}")
            return None
    
    async def update_conversation(self, conversation_id: str, conversation_data: Dict[str, Any]) -> bool:
        """Update a conversation."""
        try:
            conversation_data['updated_at'] = datetime.utcnow()
            
            # Update in Supabase
            if self.supabase_client and self.supabase_client.client:
                # Convert datetime objects to ISO strings
                update_data = conversation_data.copy()
                if 'updated_at' in update_data:
                    update_data['updated_at'] = update_data['updated_at'].isoformat()
                if 'ended_at' in update_data and update_data['ended_at']:
                    update_data['ended_at'] = update_data['ended_at'].isoformat()
                
                response = self.supabase_client.client.table("conversations").update(update_data).eq("id", conversation_id).execute()
                if response.data:
                    logger.info(f"Updated conversation {conversation_id} in Supabase")
                    
                    # Invalidate cache
                    if self.redis_client:
                        await self.redis_client.delete(f"conversation:{conversation_id}")
                    
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error updating conversation {conversation_id}: {e}")
            return False
    
    async def end_conversation(self, conversation_id: str, summary: Optional[str] = None, key_points: Optional[List[str]] = None) -> bool:
        """End a conversation with summary and key points."""
        try:
            end_data = {
                "status": ConversationStatus.ENDED,
                "ended_at": datetime.utcnow()
            }
            
            if summary:
                end_data["summary"] = summary
            
            if key_points:
                end_data["key_points"] = key_points
            
            # Calculate duration if started_at is available
            conversation = await self.get_conversation(conversation_id)
            if conversation and conversation.started_at:
                duration = (datetime.utcnow() - conversation.started_at).total_seconds()
                end_data["duration_seconds"] = int(duration)
            
            return await self.update_conversation(conversation_id, end_data)
            
        except Exception as e:
            logger.error(f"Error ending conversation {conversation_id}: {e}")
            return False
    
    # =============================================================================
    # MESSAGE OPERATIONS
    # =============================================================================
    
    async def add_message(self, message_data: Dict[str, Any]) -> ConversationMessage:
        """Add a message to a conversation."""
        try:
            # Generate unique ID
            message_id = str(uuid4())
            message_data['id'] = message_id
            message_data['timestamp'] = datetime.utcnow()
            
            # Create message object
            message = ConversationMessage(**message_data)
            
            # Store in Supabase
            if self.supabase_client and self.supabase_client.client:
                # Convert datetime objects to ISO strings
                msg_dict = message.model_dump()
                msg_dict['timestamp'] = msg_dict['timestamp'].isoformat() if msg_dict['timestamp'] else None
                
                response = self.supabase_client.client.table("conversation_messages").insert(msg_dict).execute()
                if response.data:
                    logger.info(f"Added message {message_id} to conversation {message_data['conversation_id']}")
            
            return message
            
        except Exception as e:
            logger.error(f"Error adding message: {e}")
            raise
    
    async def get_conversation_messages(self, conversation_id: str, limit: int = 50) -> List[ConversationMessage]:
        """Get messages for a conversation."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("conversation_messages").select("*").eq("conversation_id", conversation_id).order("timestamp", desc=True).limit(limit).execute()
                messages = []
                for msg_dict in response.data:
                    messages.append(ConversationMessage(**msg_dict))
                return messages
            return []
            
        except Exception as e:
            logger.error(f"Error getting messages for conversation {conversation_id}: {e}")
            return []
    
    # =============================================================================
    # ANALYTICS OPERATIONS
    # =============================================================================
    
    async def create_conversation_analytics(self, analytics_data: Dict[str, Any]) -> ConversationAnalytics:
        """Create analytics for a conversation."""
        try:
            # Generate unique ID
            analytics_id = str(uuid4())
            analytics_data['id'] = analytics_id
            analytics_data['created_at'] = datetime.utcnow()
            analytics_data['updated_at'] = datetime.utcnow()
            
            # Create analytics object
            analytics = ConversationAnalytics(**analytics_data)
            
            # Store in Supabase
            if self.supabase_client and self.supabase_client.client:
                # Convert datetime objects to ISO strings
                analytics_dict = analytics.model_dump()
                analytics_dict['created_at'] = analytics_dict['created_at'].isoformat() if analytics_dict['created_at'] else None
                analytics_dict['updated_at'] = analytics_dict['updated_at'].isoformat() if analytics_dict['updated_at'] else None
                
                response = self.supabase_client.client.table("conversation_analytics").insert(analytics_dict).execute()
                if response.data:
                    logger.info(f"Created analytics {analytics_id} for conversation {analytics_data['conversation_id']}")
            
            return analytics
            
        except Exception as e:
            logger.error(f"Error creating conversation analytics: {e}")
            raise
    
    async def get_conversation_analytics(self, conversation_id: str) -> Optional[ConversationAnalytics]:
        """Get analytics for a conversation."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("conversation_analytics").select("*").eq("conversation_id", conversation_id).execute()
                if response.data:
                    return ConversationAnalytics(**response.data[0])
            return None
            
        except Exception as e:
            logger.error(f"Error getting analytics for conversation {conversation_id}: {e}")
            return None
    
    # =============================================================================
    # CONTEXT OPERATIONS
    # =============================================================================
    
    async def create_conversation_context(self, context_data: Dict[str, Any]) -> ConversationContext:
        """Create context for a conversation."""
        try:
            context_data['created_at'] = datetime.utcnow()
            context_data['updated_at'] = datetime.utcnow()
            
            # Create context object
            context = ConversationContext(**context_data)
            
            # Store in Supabase
            if self.supabase_client and self.supabase_client.client:
                # Convert datetime objects to ISO strings
                context_dict = context.model_dump()
                context_dict['created_at'] = context_dict['created_at'].isoformat() if context_dict['created_at'] else None
                context_dict['updated_at'] = context_dict['updated_at'].isoformat() if context_dict['updated_at'] else None
                
                response = self.supabase_client.client.table("conversation_contexts").insert(context_dict).execute()
                if response.data:
                    logger.info(f"Created context for conversation {context_data['conversation_id']}")
            
            return context
            
        except Exception as e:
            logger.error(f"Error creating conversation context: {e}")
            raise
    
    async def update_conversation_context(self, conversation_id: str, context_data: Dict[str, Any]) -> bool:
        """Update context for a conversation."""
        try:
            context_data['updated_at'] = datetime.utcnow()
            
            # Update in Supabase
            if self.supabase_client and self.supabase_client.client:
                # Convert datetime objects to ISO strings
                update_data = context_data.copy()
                if 'updated_at' in update_data:
                    update_data['updated_at'] = update_data['updated_at'].isoformat()
                
                response = self.supabase_client.client.table("conversation_contexts").update(update_data).eq("conversation_id", conversation_id).execute()
                if response.data:
                    logger.info(f"Updated context for conversation {conversation_id}")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error updating conversation context {conversation_id}: {e}")
            return False


# Global conversation manager instance
conversation_manager = ConversationManager()
