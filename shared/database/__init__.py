"""
Database package for the voice agent platform.
"""

from .manager import DatabaseManager, db_manager, initialize_database, shutdown_database, get_database_status, health_check
from .lead_manager import LeadManager, lead_manager
from .agent_manager import AgentManager, agent_manager
from .conversation_manager import ConversationManager, conversation_manager
from .session_manager import SessionManager, session_manager
from .client_manager import ClientManager, client_manager
from .tool_calls_manager import ToolCallsManager, tool_calls_manager
from .client_metrics_manager import ClientMetricsManager, client_metrics_manager
from .audit_logs_manager import AuditLogsManager, audit_logs_manager

__all__ = [
    # Database manager
    "DatabaseManager",
    "db_manager", 
    "initialize_database",
    "shutdown_database",
    "get_database_status",
    "health_check",
    
    # Lead manager
    "LeadManager",
    "lead_manager",
    
    # Agent manager
    "AgentManager",
    "agent_manager",
    
    # Conversation manager
    "ConversationManager",
    "conversation_manager",
    
    # Client manager
    "ClientManager",
    "client_manager",
    
    # Tool calls manager
    "ToolCallsManager",
    "tool_calls_manager",
    
    # Client metrics manager
    "ClientMetricsManager",
    "client_metrics_manager",
    
    # Audit logs manager
    "AuditLogsManager",
    "audit_logs_manager",
]






