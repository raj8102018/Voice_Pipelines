"""
Lead management models for the voice agent platform.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


class LeadStatus(str, Enum):
    """Lead status enumeration."""
    NEW = "new"
    CONTACTED = "contacted"
    INTERESTED = "interested"
    QUALIFIED = "qualified"
    PROPOSAL_SENT = "proposal_sent"
    NEGOTIATION = "negotiation"
    CLOSED_WON = "closed_won"
    CLOSED_LOST = "closed_lost"
    FOLLOW_UP = "follow_up"
    NO_INTEREST = "no_interest"


class CallOutcome(str, Enum):
    """Call outcome enumeration."""
    SUCCESSFUL = "successful"
    NO_ANSWER = "no_answer"
    BUSY = "busy"
    WRONG_NUMBER = "wrong_number"
    NOT_INTERESTED = "not_interested"
    CALLBACK_REQUESTED = "callback_requested"
    APPOINTMENT_SCHEDULED = "appointment_scheduled"


class Lead(BaseModel):
    """Lead model for database storage."""
    
    model_config = ConfigDict(from_attributes=True)
    
    # Core lead information
    id: Optional[str] = Field(default=None, description="Unique lead ID")
    client_id: str = Field(..., description="Associated client ID")
    name: str = Field(..., description="Lead's full name")
    phone: str = Field(..., description="Lead's phone number")
    email: Optional[str] = Field(default=None, description="Lead's email address")
    
    # Lead details
    company: Optional[str] = Field(default=None, description="Company name")
    title: Optional[str] = Field(default=None, description="Job title")
    industry: Optional[str] = Field(default=None, description="Industry")
    
    # Status and tracking
    status: LeadStatus = Field(default=LeadStatus.NEW, description="Current lead status")
    source: Optional[str] = Field(default=None, description="Lead source")
    assigned_to: Optional[str] = Field(default=None, description="Assigned agent/salesperson")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
    last_contacted: Optional[datetime] = Field(default=None, description="Last contact timestamp")
    
    # Additional data
    notes: Optional[str] = Field(default=None, description="General notes")
    tags: List[str] = Field(default_factory=list, description="Lead tags")
    custom_fields: Dict[str, Any] = Field(default_factory=dict, description="Custom fields")


class CallRecord(BaseModel):
    """Call record model for tracking individual calls."""
    
    model_config = ConfigDict(from_attributes=True)
    
    # Call identification
    id: Optional[str] = Field(default=None, description="Unique call ID")
    client_id: str = Field(..., description="Associated client ID")
    lead_id: str = Field(..., description="Associated lead ID")
    room_name: str = Field(..., description="LiveKit room name")
    
    # Call details
    call_type: str = Field(default="outbound", description="Type of call")
    purpose: str = Field(..., description="Call purpose")
    outcome: CallOutcome = Field(..., description="Call outcome")
    
    # Timing
    started_at: datetime = Field(default_factory=datetime.utcnow, description="Call start time")
    ended_at: Optional[datetime] = Field(default=None, description="Call end time")
    duration_seconds: Optional[int] = Field(default=None, description="Call duration in seconds")
    
    # Call content
    summary: Optional[str] = Field(default=None, description="Call summary")
    key_points: List[str] = Field(default_factory=list, description="Key discussion points")
    next_actions: List[str] = Field(default_factory=list, description="Next actions")
    
    # Agent information
    agent_name: str = Field(..., description="Agent name")
    agent_notes: Optional[str] = Field(default=None, description="Agent's notes")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    
    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class ConversationMessage(BaseModel):
    """Individual conversation message model."""
    
    model_config = ConfigDict(from_attributes=True)
    
    # Message identification
    id: Optional[str] = Field(default=None, description="Unique message ID")
    call_id: str = Field(..., description="Associated call ID")
    
    # Message content
    role: str = Field(..., description="Message role (user/assistant)")
    content: str = Field(..., description="Message content")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Message timestamp")
    
    # Additional context
    confidence: Optional[float] = Field(default=None, description="STT confidence score")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")


class LeadContext(BaseModel):
    """Context information passed to agents for lead interactions."""
    
    model_config = ConfigDict(from_attributes=True)
    
    # Lead information
    lead: Lead = Field(..., description="Lead information")
    
    # Call context
    call_purpose: str = Field(..., description="Purpose of the call")
    call_type: str = Field(default="outbound", description="Type of call")
    
    # Previous interactions
    previous_calls: List[CallRecord] = Field(default_factory=list, description="Previous call records")
    conversation_history: List[ConversationMessage] = Field(default_factory=list, description="Recent conversation history")
    
    # Agent instructions
    custom_instructions: Optional[str] = Field(default=None, description="Custom instructions for this lead")
    script_variations: Dict[str, str] = Field(default_factory=dict, description="Script variations for different scenarios")
    
    # Follow-up information
    follow_up_date: Optional[datetime] = Field(default=None, description="Scheduled follow-up date")
    follow_up_reason: Optional[str] = Field(default=None, description="Reason for follow-up")

