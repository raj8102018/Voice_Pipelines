"""
Shared models for the voice agent platform.
"""

from .user import User, UserPreferences
from .session import Session, SessionState
from .lead import Lead, CallRecord, LeadContext, LeadStatus, CallOutcome
from .agent import Agent, AgentPerformance, AgentRole, AgentStatus
from .conversation import (
    Conversation, ConversationMessage, ConversationAnalytics, ConversationContext,
    ConversationStatus, MessageRole, ConversationType
)
from .client import Client, ClientStatus, SubscriptionPlan, ClientKnowledgeBase, ClientConfiguration, ClientMetrics
from .tool_calls import ToolCall, AuditLog

__all__ = [
    # User models
    "User",
    "UserPreferences",
    
    # Session models
    "Session",
    "SessionState",
    
    # Lead management models
    "Lead",
    "CallRecord", 
    "LeadContext",
    "LeadStatus",
    "CallOutcome",
    
    # Agent management models
    "Agent",
    "AgentPerformance",
    "AgentRole",
    "AgentStatus",
    
    # Conversation management models
    "Conversation",
    "ConversationMessage",
    "ConversationAnalytics",
    "ConversationContext",
    "ConversationStatus",
    "MessageRole",
    "ConversationType",
    
    # Client management models
    "Client",
    "ClientStatus",
    "SubscriptionPlan",
    "ClientKnowledgeBase",
    "ClientConfiguration",
    "ClientMetrics",
    
    # Tool usage and audit models
    "ToolCall",
    "AuditLog",
]
