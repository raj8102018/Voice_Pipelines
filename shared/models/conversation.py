"""
Conversation management models for the voice agent platform.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


class ConversationStatus(str, Enum):
    """Conversation status enumeration."""
    ACTIVE = "active"
    PAUSED = "paused"
    ENDED = "ended"
    TRANSFERRED = "transferred"
    ERROR = "error"


class MessageRole(str, Enum):
    """Message role enumeration."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    AGENT = "agent"


class ConversationType(str, Enum):
    """Conversation type enumeration."""
    INBOUND = "inbound"
    OUTBOUND = "outbound"
    TRANSFER = "transfer"
    FOLLOW_UP = "follow_up"


class Conversation(BaseModel):
    """Main conversation model for tracking voice conversations."""
    
    model_config = ConfigDict(from_attributes=True)
    
    # Core conversation information
    id: Optional[str] = Field(default=None, description="Unique conversation ID")
    lead_id: Optional[str] = Field(default=None, description="Associated lead ID")
    agent_id: Optional[str] = Field(default=None, description="Assigned agent ID")
    call_id: Optional[str] = Field(default=None, description="Associated call record ID")
    
    # Conversation details
    conversation_type: ConversationType = Field(default=ConversationType.OUTBOUND, description="Type of conversation")
    status: ConversationStatus = Field(default=ConversationStatus.ACTIVE, description="Current conversation status")
    room_name: Optional[str] = Field(default=None, description="LiveKit room name")
    
    # Timing
    started_at: datetime = Field(default_factory=datetime.utcnow, description="Conversation start time")
    ended_at: Optional[datetime] = Field(default=None, description="Conversation end time")
    duration_seconds: Optional[int] = Field(default=None, description="Conversation duration in seconds")
    
    # Content and analysis
    summary: Optional[str] = Field(default=None, description="Conversation summary")
    key_points: List[str] = Field(default_factory=list, description="Key discussion points")
    next_actions: List[str] = Field(default_factory=list, description="Next actions")
    sentiment_score: Optional[float] = Field(default=None, description="Overall sentiment score")
    
    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")


class ConversationMessage(BaseModel):
    """Individual message within a conversation."""
    
    model_config = ConfigDict(from_attributes=True)
    
    # Message identification
    id: Optional[str] = Field(default=None, description="Unique message ID")
    client_id: str = Field(..., description="Associated client ID")
    conversation_id: str = Field(..., description="Associated conversation ID")
    call_id: Optional[str] = Field(default=None, description="Associated call ID")
    
    # Message content
    role: MessageRole = Field(..., description="Message role (user/assistant/agent)")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Message timestamp")
    
    # Audio and processing details
    audio_url: Optional[str] = Field(default=None, description="URL to audio file")
    duration_seconds: Optional[float] = Field(default=None, description="Audio duration in seconds")
    confidence: Optional[float] = Field(default=None, description="STT confidence score")
    
    # Analysis
    sentiment: Optional[str] = Field(default=None, description="Message sentiment (positive/negative/neutral)")
    intent: Optional[str] = Field(default=None, description="Detected intent")
    entities: List[Dict[str, Any]] = Field(default_factory=list, description="Extracted entities")
    
    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class ConversationAnalytics(BaseModel):
    """Analytics data for a conversation."""
    
    model_config = ConfigDict(from_attributes=True)
    
    # Analytics identification
    id: Optional[str] = Field(default=None, description="Unique analytics ID")
    conversation_id: str = Field(..., description="Associated conversation ID")
    
    # Message statistics
    total_messages: int = Field(default=0, description="Total number of messages")
    user_messages: int = Field(default=0, description="Number of user messages")
    assistant_messages: int = Field(default=0, description="Number of assistant messages")
    
    # Timing analysis
    average_response_time: Optional[float] = Field(default=None, description="Average response time in seconds")
    longest_pause: Optional[float] = Field(default=None, description="Longest pause in seconds")
    speaking_time_ratio: Optional[float] = Field(default=None, description="Ratio of speaking time to total time")
    
    # Quality metrics
    overall_sentiment: Optional[str] = Field(default=None, description="Overall conversation sentiment")
    sentiment_trend: List[Dict[str, Any]] = Field(default_factory=list, description="Sentiment trend over time")
    key_topics: List[str] = Field(default_factory=list, description="Key topics discussed")
    
    # Engagement metrics
    engagement_score: Optional[float] = Field(default=None, description="Overall engagement score")
    interruption_count: int = Field(default=0, description="Number of interruptions")
    question_count: int = Field(default=0, description="Number of questions asked")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")


class ConversationContext(BaseModel):
    """Context information for conversation management."""
    
    model_config = ConfigDict(from_attributes=True)
    
    # Context identification
    conversation_id: str = Field(..., description="Associated conversation ID")
    
    # Lead and agent context
    lead_context: Optional[Dict[str, Any]] = Field(default=None, description="Lead context information")
    agent_context: Optional[Dict[str, Any]] = Field(default=None, description="Agent context information")
    
    # Conversation state
    current_topic: Optional[str] = Field(default=None, description="Current discussion topic")
    conversation_phase: Optional[str] = Field(default=None, description="Current conversation phase")
    goals_achieved: List[str] = Field(default_factory=list, description="Goals achieved in conversation")
    pending_goals: List[str] = Field(default_factory=list, description="Pending conversation goals")
    
    # Script and flow management
    script_section: Optional[str] = Field(default=None, description="Current script section")
    flow_state: Optional[str] = Field(default=None, description="Current conversation flow state")
    custom_instructions: Optional[str] = Field(default=None, description="Custom instructions for this conversation")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
