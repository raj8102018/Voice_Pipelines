"""
Agent management models for the voice agent platform.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


class AgentRole(str, Enum):
    """Agent role enumeration."""
    BDA = "BDA"  # Business Development Associate
    SDR = "SDR"  # Sales Development Representative
    AE = "AE"    # Account Executive
    MANAGER = "MANAGER"
    DIRECTOR = "DIRECTOR"
    VP = "VP"


class AgentStatus(str, Enum):
    """Agent status enumeration."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ON_LEAVE = "on_leave"
    TERMINATED = "terminated"


class Agent(BaseModel):
    """Agent model for database storage."""
    
    model_config = ConfigDict(from_attributes=True)
    
    # Core agent information
    id: Optional[str] = Field(default=None, description="Unique agent ID")
    client_id: Optional[str] = Field(default=None, description="Associated client ID (null for global agents)")
    name: str = Field(..., description="Agent's full name")
    email: str = Field(..., description="Agent's email address")
    phone: Optional[str] = Field(default=None, description="Agent's phone number")
    
    # Role and status
    role: AgentRole = Field(..., description="Agent's role")
    status: AgentStatus = Field(default=AgentStatus.ACTIVE, description="Agent's status")
    is_global: bool = Field(default=False, description="Whether agent is global/system-wide")
    
    # Performance tracking
    total_leads_assigned: int = Field(default=0, description="Total leads assigned")
    total_calls_made: int = Field(default=0, description="Total calls made")
    conversion_rate: float = Field(default=0.0, description="Conversion rate percentage")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
    last_active: Optional[datetime] = Field(default=None, description="Last activity timestamp")
    
    # Additional data
    notes: Optional[str] = Field(default=None, description="General notes")
    skills: List[str] = Field(default_factory=list, description="Agent skills")
    territories: List[str] = Field(default_factory=list, description="Assigned territories")
    custom_fields: Dict[str, Any] = Field(default_factory=dict, description="Custom fields")


class AgentPerformance(BaseModel):
    """Agent performance metrics model."""
    
    model_config = ConfigDict(from_attributes=True)
    
    # Performance identification
    id: Optional[str] = Field(default=None, description="Unique performance record ID")
    agent_id: str = Field(..., description="Associated agent ID")
    
    # Time period
    period_start: datetime = Field(..., description="Period start date")
    period_end: datetime = Field(..., description="Period end date")
    
    # Metrics
    leads_assigned: int = Field(default=0, description="Leads assigned in period")
    calls_made: int = Field(default=0, description="Calls made in period")
    calls_completed: int = Field(default=0, description="Calls completed in period")
    appointments_set: int = Field(default=0, description="Appointments set in period")
    conversions: int = Field(default=0, description="Conversions in period")
    
    # Calculated metrics
    conversion_rate: float = Field(default=0.0, description="Conversion rate")
    call_completion_rate: float = Field(default=0.0, description="Call completion rate")
    average_call_duration: float = Field(default=0.0, description="Average call duration in minutes")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
