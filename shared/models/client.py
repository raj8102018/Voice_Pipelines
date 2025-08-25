"""
Client management models for multi-tenant voice agent platform.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


class ClientStatus(str, Enum):
    """Client status enumeration."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    SUSPENDED = "suspended"


class SubscriptionPlan(str, Enum):
    """Subscription plan enumeration."""
    BASIC = "basic"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"
    CUSTOM = "custom"


class Client(BaseModel):
    """Client model for multi-tenant platform."""
    
    model_config = ConfigDict(from_attributes=True)
    
    # Core identification
    id: Optional[str] = Field(default=None, description="Unique client ID")
    name: str = Field(..., description="Client contact name")
    company_name: str = Field(..., description="Company name")
    domain: str = Field(..., description="Client domain (unique)")
    status: ClientStatus = Field(default=ClientStatus.ACTIVE, description="Client status")
    
    # Agent Configuration
    custom_prompt: str = Field(..., description="Base agent persona and mission")
    agent_voice_id: Optional[str] = Field(default=None, description="TTS voice ID")
    agent_language: str = Field(default="en", description="Primary language")
    
    # Business Rules
    business_hours: Dict[str, Any] = Field(default_factory=dict, description="Operating hours by timezone")
    call_rules: Dict[str, Any] = Field(default_factory=dict, description="Call timing, retry logic")
    
    # Contact Information
    contact_email: Optional[str] = Field(default=None, description="Contact email")
    contact_phone: Optional[str] = Field(default=None, description="Contact phone")
    billing_address: Dict[str, Any] = Field(default_factory=dict, description="Billing address")
    
    # Subscription & Limits
    subscription_plan: SubscriptionPlan = Field(default=SubscriptionPlan.BASIC, description="Subscription plan")
    monthly_call_limit: int = Field(default=1000, description="Monthly call limit")
    concurrent_calls_limit: int = Field(default=10, description="Concurrent calls limit")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
    trial_ends_at: Optional[datetime] = Field(default=None, description="Trial end date")
    
    def is_active(self) -> bool:
        """Check if client is active."""
        return self.status == ClientStatus.ACTIVE
    
    def is_trial_active(self) -> bool:
        """Check if trial is still active."""
        if not self.trial_ends_at:
            return False
        return datetime.utcnow() < self.trial_ends_at
    
    def can_make_call(self, current_monthly_calls: int = 0) -> bool:
        """Check if client can make a call based on limits."""
        if not self.is_active():
            return False
        return current_monthly_calls < self.monthly_call_limit


class ClientKnowledgeBase(BaseModel):
    """Client-specific knowledge base entry for RAG."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: Optional[str] = Field(default=None, description="Unique entry ID")
    client_id: str = Field(..., description="Associated client ID")
    
    # Content Information
    title: str = Field(..., description="Knowledge entry title")
    content: str = Field(..., description="Knowledge content")
    content_type: str = Field(default="faq", description="Content type")
    
    # Vector Embedding
    embedding: Optional[List[float]] = Field(default=None, description="Vector embedding for semantic search")
    
    # Metadata
    tags: List[str] = Field(default_factory=list, description="Content tags")
    priority: int = Field(default=1, description="Content priority")
    is_active: bool = Field(default=True, description="Whether entry is active")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")


class ClientConfiguration(BaseModel):
    """Client-specific configuration and feature flags."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: Optional[str] = Field(default=None, description="Unique configuration ID")
    client_id: str = Field(..., description="Associated client ID")
    
    # Feature Flags
    feature_flags: Dict[str, Any] = Field(default_factory=dict, description="Feature flags")
    
    # Integration Settings
    crm_integration: Dict[str, Any] = Field(default_factory=dict, description="CRM integration settings")
    calendar_integration: Dict[str, Any] = Field(default_factory=dict, description="Calendar integration settings")
    payment_integration: Dict[str, Any] = Field(default_factory=dict, description="Payment integration settings")
    
    # Custom Fields
    custom_fields: Dict[str, Any] = Field(default_factory=dict, description="Custom configuration fields")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")


class ClientMetrics(BaseModel):
    """Client performance metrics."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: Optional[str] = Field(default=None, description="Unique metrics ID")
    client_id: str = Field(..., description="Associated client ID")
    
    # Call Metrics
    total_calls: int = Field(default=0, description="Total calls made")
    successful_calls: int = Field(default=0, description="Successful calls")
    failed_calls: int = Field(default=0, description="Failed calls")
    average_call_duration: Optional[float] = Field(default=None, description="Average call duration")
    
    # Agent Performance
    average_response_time: Optional[float] = Field(default=None, description="Average agent response time")
    conversation_success_rate: Optional[float] = Field(default=None, description="Conversation success rate")
    
    # Business Metrics
    leads_generated: int = Field(default=0, description="Leads generated")
    appointments_scheduled: int = Field(default=0, description="Appointments scheduled")
    conversions: int = Field(default=0, description="Conversions achieved")
    
    # Date Range
    metric_date: datetime = Field(..., description="Metrics date")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last update timestamp")
    
    def success_rate(self) -> float:
        """Calculate call success rate."""
        if self.total_calls == 0:
            return 0.0
        return (self.successful_calls / self.total_calls) * 100
    
    def conversion_rate(self) -> float:
        """Calculate lead conversion rate."""
        if self.leads_generated == 0:
            return 0.0
        return (self.conversions / self.leads_generated) * 100


