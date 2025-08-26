"""
Session data models for the voice agent platform.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from enum import Enum


class SessionState(str, Enum):
    """Session states."""
    ACTIVE = "active"
    COMPLETED = "completed"


class Session(BaseModel):
    """A session in the voice agent platform."""
    
    model_config = ConfigDict(
        json_encoders={
            datetime: lambda v: v.isoformat()
        }
    )
    
    session_id: str = Field(..., description="Unique session ID")
    client_id: str = Field(..., description="Associated client ID")
    lead_id: Optional[str] = Field(None, description="Associated lead ID")
    call_id: Optional[str] = Field(None, description="Associated call ID")
    user_id: Optional[str] = Field(None, description="User ID if authenticated")
    conversation_id: Optional[str] = Field(None, description="Associated conversation ID")
    tier: str = Field(..., description="Tier of the voice agent (tier1, tier2, tier3)")
    agent_name: Optional[str] = Field(None, description="Name of the agent")
    room_name: Optional[str] = Field(None, description="LiveKit room name if applicable")
    state: SessionState = Field(default=SessionState.ACTIVE, description="Current session state")
    started_at: datetime = Field(default_factory=datetime.utcnow, description="Session start time")
    ended_at: Optional[datetime] = Field(None, description="Session end time")
    last_activity: datetime = Field(default_factory=datetime.utcnow, description="Last activity timestamp")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Session metadata")
    
    def update_state(self, state: SessionState) -> None:
        """Update session state."""
        self.state = state
        self.last_activity = datetime.utcnow()
        
        if state == SessionState.COMPLETED:
            self.ended_at = datetime.utcnow()
    
    def update_activity(self) -> None:
        """Update last activity timestamp."""
        self.last_activity = datetime.utcnow()
    
    def is_active(self) -> bool:
        """Check if session is active."""
        return self.state == SessionState.ACTIVE
    
    def is_ended(self) -> bool:
        """Check if session has ended."""
        return self.state == SessionState.COMPLETED
    
    def get_duration(self) -> Optional[float]:
        """Get session duration in seconds."""
        if self.ended_at:
            return (self.ended_at - self.started_at).total_seconds()
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert session to dictionary."""
        return {
            "session_id": self.session_id,
            "client_id": self.client_id,  # Add client_id to database insert
            "lead_id": self.lead_id,  # Add lead_id to database insert
            "call_id": self.call_id,  # Add call_id to database insert
            "user_id": self.user_id,
            "conversation_id": self.conversation_id,
            "tier": self.tier,
            "agent_name": self.agent_name,
            "room_name": self.room_name,
            "state": self.state.value,
            "started_at": self.started_at.isoformat(),
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "last_activity": self.last_activity.isoformat(),
            "metadata": self.metadata
        }






