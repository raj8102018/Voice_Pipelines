"""
Conversation data models for the voice agent platform.
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field


class ConversationMetadata(BaseModel):
    """Metadata for a conversation."""
    
    tier: str = Field(..., description="Tier of the voice agent (tier1, tier2, tier3)")
    agent_name: Optional[str] = Field(None, description="Name of the agent")
    phone_number: Optional[str] = Field(None, description="Phone number involved in the conversation")
    user_id: Optional[str] = Field(None, description="User ID if available")
    session_id: Optional[str] = Field(None, description="Session ID")
    room_name: Optional[str] = Field(None, description="LiveKit room name if applicable")
    custom_data: Dict[str, Any] = Field(default_factory=dict, description="Additional custom data")


class Message(BaseModel):
    """A message in a conversation."""
    
    id: Optional[str] = Field(None, description="Unique message ID")
    conversation_id: str = Field(..., description="Conversation ID this message belongs to")
    role: str = Field(..., description="Role of the message sender (user, assistant, system)")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Message timestamp")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional message metadata")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class Conversation(BaseModel):
    """A conversation between a user and an agent."""
    
    conversation_id: str = Field(..., description="Unique conversation ID")
    started_at: datetime = Field(default_factory=datetime.utcnow, description="Conversation start time")
    ended_at: Optional[datetime] = Field(None, description="Conversation end time")
    status: str = Field(default="active", description="Conversation status (active, completed, failed)")
    metadata: ConversationMetadata = Field(..., description="Conversation metadata")
    messages: List[Message] = Field(default_factory=list, description="Messages in the conversation")
    summary: Optional[str] = Field(None, description="Conversation summary")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
    
    def add_message(self, role: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> Message:
        """Add a message to the conversation."""
        message = Message(
            conversation_id=self.conversation_id,
            role=role,
            content=content,
            metadata=metadata or {}
        )
        self.messages.append(message)
        return message
    
    def get_user_messages(self) -> List[Message]:
        """Get all user messages in the conversation."""
        return [msg for msg in self.messages if msg.role == "user"]
    
    def get_assistant_messages(self) -> List[Message]:
        """Get all assistant messages in the conversation."""
        return [msg for msg in self.messages if msg.role == "assistant"]
    
    def get_recent_messages(self, limit: int = 10) -> List[Message]:
        """Get the most recent messages in the conversation."""
        return sorted(self.messages, key=lambda x: x.timestamp, reverse=True)[:limit]
    
    def end_conversation(self, summary: Optional[str] = None) -> None:
        """End the conversation."""
        self.ended_at = datetime.utcnow()
        self.status = "completed"
        if summary:
            self.summary = summary





