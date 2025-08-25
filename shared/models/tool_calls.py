"""
Tool usage tracking models for agent observability and debugging.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, ConfigDict, Field


class ToolCall(BaseModel):
    """Model for tracking agent tool usage and reasoning."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: Optional[str] = Field(default=None, description="Unique tool call ID")
    client_id: str = Field(..., description="Associated client ID")
    call_id: Optional[str] = Field(default=None, description="Associated call ID")
    session_id: Optional[str] = Field(default=None, description="Associated session ID")
    
    # Tool Information
    tool_name: str = Field(..., description="Name of the tool used")
    tool_arguments: Dict[str, Any] = Field(..., description="Arguments passed to the tool")
    tool_result: Optional[Dict[str, Any]] = Field(default=None, description="Result returned by the tool")
    tool_error: Optional[str] = Field(default=None, description="Error message if tool failed")
    
    # Context Information
    message_id: Optional[str] = Field(default=None, description="Associated conversation message ID")
    conversation_context: Optional[str] = Field(default=None, description="What the agent was thinking")
    
    # Performance Metrics
    execution_time_ms: Optional[int] = Field(default=None, description="Tool execution time in milliseconds")
    success: bool = Field(default=True, description="Whether tool execution was successful")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    
    def get_execution_time_seconds(self) -> Optional[float]:
        """Get execution time in seconds."""
        if self.execution_time_ms is None:
            return None
        return self.execution_time_ms / 1000.0
    
    def is_successful(self) -> bool:
        """Check if tool call was successful."""
        return self.success and self.tool_error is None
    
    def get_tool_summary(self) -> str:
        """Get a summary of the tool call."""
        status = "✅ Success" if self.is_successful() else "❌ Failed"
        time_str = f" ({self.get_execution_time_seconds():.2f}s)" if self.execution_time_ms else ""
        return f"{status}: {self.tool_name}{time_str}"


class AuditLog(BaseModel):
    """Model for comprehensive audit logging."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: Optional[str] = Field(default=None, description="Unique audit log ID")
    client_id: str = Field(..., description="Associated client ID")
    
    # Action Details
    action: str = Field(..., description="Action performed")
    entity_type: str = Field(..., description="Type of entity affected")
    entity_id: Optional[str] = Field(default=None, description="ID of entity affected")
    old_values: Optional[Dict[str, Any]] = Field(default=None, description="Previous values")
    new_values: Optional[Dict[str, Any]] = Field(default=None, description="New values")
    
    # User Context
    user_id: Optional[str] = Field(default=None, description="User who performed the action")
    user_email: Optional[str] = Field(default=None, description="User email")
    ip_address: Optional[str] = Field(default=None, description="IP address of the action")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Creation timestamp")
    
    def get_change_summary(self) -> str:
        """Get a summary of what changed."""
        if not self.old_values and not self.new_values:
            return f"{self.action} on {self.entity_type}"
        
        if not self.old_values:
            return f"Created {self.entity_type} with values: {self.new_values}"
        
        if not self.new_values:
            return f"Deleted {self.entity_type} with values: {self.old_values}"
        
        return f"Updated {self.entity_type}: {self.old_values} → {self.new_values}"


