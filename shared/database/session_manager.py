"""
Session management database operations for the voice agent platform.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Optional, Dict, Any
from uuid import uuid4

from shared.config import config
from shared.models.session import Session, SessionState
from shared.database import db_manager

logger = logging.getLogger(__name__)


class SessionManager:
    """Manages session-related database operations."""
    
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

    async def create_session(self, 
                           tier: str,
                           client_id: str,  # Add client_id parameter
                           lead_id: Optional[str] = None,  # Add lead_id parameter
                           call_id: Optional[str] = None,  # Add call_id parameter
                           agent_name: Optional[str] = None,
                           room_name: Optional[str] = None,
                           user_id: Optional[str] = None,
                           conversation_id: Optional[str] = None,
                           metadata: Optional[Dict[str, Any]] = None) -> Session:
        """Create a new session in the database."""
        try:
            session_id = str(uuid4())
            session = Session(
                session_id=session_id,
                client_id=client_id,  # Add client_id
                lead_id=lead_id,  # Add lead_id
                call_id=call_id,  # Add call_id
                user_id=user_id,
                conversation_id=conversation_id,
                tier=tier,
                agent_name=agent_name,
                room_name=room_name,
                state=SessionState.ACTIVE,
                metadata=metadata or {}
            )
            
            # Convert to dict for database insertion
            session_data = session.to_dict()
            
            # Insert into database
            response = self.supabase_client.client.table("sessions").insert(session_data).execute()
            
            if response.data:
                logger.info(f"Created session {session_id} in database")
                return session
            else:
                raise Exception("Failed to create session in database")
                
        except Exception as e:
            logger.error(f"Error creating session: {e}")
            raise

    async def get_session(self, session_id: str) -> Optional[Session]:
        """Get a session by ID."""
        try:
            response = self.supabase_client.client.table("sessions").select("*").eq("session_id", session_id).execute()
            
            if response.data:
                session_data = response.data[0]
                return Session(**session_data)
            return None
            
        except Exception as e:
            logger.error(f"Error getting session {session_id}: {e}")
            return None

    async def update_session_state(self, session_id: str, state: SessionState) -> bool:
        """Update session state."""
        try:
            update_data = {
                "state": state.value,
                "last_activity": datetime.utcnow().isoformat()
            }
            
            if state == SessionState.COMPLETED:
                update_data["ended_at"] = datetime.utcnow().isoformat()
            
            response = self.supabase_client.client.table("sessions").update(update_data).eq("session_id", session_id).execute()
            
            if response.data:
                logger.info(f"Updated session {session_id} state to {state.value}")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Error updating session {session_id} state: {e}")
            return False

    async def end_session(self, session_id: str) -> bool:
        """End a session."""
        return await self.update_session_state(session_id, SessionState.COMPLETED)

    async def get_active_sessions(self, tier: Optional[str] = None) -> list[Session]:
        """Get all active sessions."""
        try:
            query = self.supabase_client.client.table("sessions").select("*").eq("state", "active")
            
            if tier:
                query = query.eq("tier", tier)
            
            response = query.execute()
            
            if response.data:
                return [Session(**session_data) for session_data in response.data]
            return []
            
        except Exception as e:
            logger.error(f"Error getting active sessions: {e}")
            return []


# Global session manager instance
session_manager = SessionManager()




