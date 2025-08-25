"""
Tool usage tracking and audit logging for agent observability.
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from uuid import uuid4

from shared.config import config
from shared.models.tool_calls import ToolCall, AuditLog
from shared.database import db_manager

logger = logging.getLogger(__name__)


class ToolCallsManager:
    """Manages tool usage tracking and audit logging."""
    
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
    
    # =============================================================================
    # TOOL CALLS TRACKING
    # =============================================================================
    
    async def log_tool_call(self, tool_call_data: Dict[str, Any]) -> ToolCall:
        """Log a tool call for observability and debugging."""
        try:
            # Generate unique ID
            tool_call_id = str(uuid4())
            tool_call_data['id'] = tool_call_id
            tool_call_data['created_at'] = datetime.utcnow()
            
            # Create tool call object
            tool_call = ToolCall(**tool_call_data)
            
            # Store in Supabase
            if self.supabase_client and self.supabase_client.client:
                # Convert datetime objects to ISO strings
                call_dict = tool_call.model_dump()
                call_dict['created_at'] = call_dict['created_at'].isoformat()
                
                response = self.supabase_client.client.table("tool_calls").insert(call_dict).execute()
                if response.data:
                    logger.info(f"Logged tool call {tool_call_id} for {tool_call.tool_name}")
            
            return tool_call
            
        except Exception as e:
            logger.error(f"Error logging tool call: {e}")
            raise
    
    async def log_tool_call_with_timing(self, client_id: str, tool_name: str, tool_arguments: Dict[str, Any], 
                                       call_id: Optional[str] = None, session_id: Optional[str] = None,
                                       message_id: Optional[str] = None, conversation_context: Optional[str] = None) -> ToolCall:
        """Log a tool call with execution timing."""
        start_time = time.time()
        
        try:
            # Execute the tool (placeholder - actual tool execution would happen here)
            tool_result = {"status": "executed", "message": "Tool executed successfully"}
            success = True
            tool_error = None
            
        except Exception as e:
            tool_result = None
            success = False
            tool_error = str(e)
            logger.error(f"Tool {tool_name} execution failed: {e}")
        
        finally:
            # Calculate execution time
            execution_time_ms = int((time.time() - start_time) * 1000)
            
            # Log the tool call
            tool_call_data = {
                'client_id': client_id,
                'call_id': call_id,
                'session_id': session_id,
                'tool_name': tool_name,
                'tool_arguments': tool_arguments,
                'tool_result': tool_result,
                'tool_error': tool_error,
                'message_id': message_id,
                'conversation_context': conversation_context,
                'execution_time_ms': execution_time_ms,
                'success': success
            }
            
            return await self.log_tool_call(tool_call_data)
    
    async def get_tool_calls_for_call(self, call_id: str) -> List[ToolCall]:
        """Get all tool calls for a specific call."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("tool_calls").select("*").eq("call_id", call_id).order("created_at", desc=False).execute()
                
                tool_calls = []
                for call_data in response.data:
                    # Parse datetime strings
                    if call_data.get('created_at'):
                        call_data['created_at'] = datetime.fromisoformat(call_data['created_at'].replace('Z', '+00:00'))
                    
                    tool_calls.append(ToolCall(**call_data))
                
                return tool_calls
            
            return []
            
        except Exception as e:
            logger.error(f"Error getting tool calls for call {call_id}: {e}")
            return []
    
    async def get_tool_calls_for_client(self, client_id: str, limit: int = 100) -> List[ToolCall]:
        """Get recent tool calls for a client."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("tool_calls").select("*").eq("client_id", client_id).order("created_at", desc=True).limit(limit).execute()
                
                tool_calls = []
                for call_data in response.data:
                    # Parse datetime strings
                    if call_data.get('created_at'):
                        call_data['created_at'] = datetime.fromisoformat(call_data['created_at'].replace('Z', '+00:00'))
                    
                    tool_calls.append(ToolCall(**call_data))
                
                return tool_calls
            
            return []
            
        except Exception as e:
            logger.error(f"Error getting tool calls for client {client_id}: {e}")
            return []
    
    async def get_tool_usage_stats(self, client_id: str, days: int = 30) -> Dict[str, Any]:
        """Get tool usage statistics for a client."""
        try:
            if self.supabase_client and self.supabase_client.client:
                end_date = datetime.utcnow()
                start_date = end_date.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=days)
                
                response = self.supabase_client.client.table("tool_calls").select("*").eq("client_id", client_id).gte("created_at", start_date.isoformat()).lte("created_at", end_date.isoformat()).execute()
                
                if not response.data:
                    return {
                        'total_calls': 0,
                        'successful_calls': 0,
                        'failed_calls': 0,
                        'average_execution_time': 0,
                        'tool_breakdown': {},
                        'success_rate': 0.0
                    }
                
                # Calculate statistics
                total_calls = len(response.data)
                successful_calls = sum(1 for call in response.data if call.get('success', False))
                failed_calls = total_calls - successful_calls
                
                # Calculate average execution time
                execution_times = [call.get('execution_time_ms', 0) for call in response.data if call.get('execution_time_ms')]
                average_execution_time = sum(execution_times) / len(execution_times) if execution_times else 0
                
                # Tool breakdown
                tool_breakdown = {}
                for call in response.data:
                    tool_name = call.get('tool_name', 'unknown')
                    if tool_name not in tool_breakdown:
                        tool_breakdown[tool_name] = {'total': 0, 'successful': 0, 'failed': 0}
                    
                    tool_breakdown[tool_name]['total'] += 1
                    if call.get('success', False):
                        tool_breakdown[tool_name]['successful'] += 1
                    else:
                        tool_breakdown[tool_name]['failed'] += 1
                
                success_rate = (successful_calls / total_calls * 100) if total_calls > 0 else 0.0
                
                return {
                    'total_calls': total_calls,
                    'successful_calls': successful_calls,
                    'failed_calls': failed_calls,
                    'average_execution_time': average_execution_time,
                    'tool_breakdown': tool_breakdown,
                    'success_rate': success_rate
                }
            
            return {}
            
        except Exception as e:
            logger.error(f"Error getting tool usage stats for client {client_id}: {e}")
            return {}
    
    # =============================================================================
    # AUDIT LOGGING
    # =============================================================================
    
    async def log_audit_event(self, audit_data: Dict[str, Any]) -> AuditLog:
        """Log an audit event for compliance and debugging."""
        try:
            # Generate unique ID
            audit_id = str(uuid4())
            audit_data['id'] = audit_id
            audit_data['created_at'] = datetime.utcnow()
            
            # Create audit log object
            audit_log = AuditLog(**audit_data)
            
            # Store in Supabase
            if self.supabase_client and self.supabase_client.client:
                # Convert datetime objects to ISO strings
                log_dict = audit_log.model_dump()
                log_dict['created_at'] = log_dict['created_at'].isoformat()
                
                response = self.supabase_client.client.table("audit_logs").insert(log_dict).execute()
                if response.data:
                    logger.info(f"Logged audit event {audit_id}: {audit_log.get_change_summary()}")
            
            return audit_log
            
        except Exception as e:
            logger.error(f"Error logging audit event: {e}")
            raise
    
    async def log_entity_creation(self, client_id: str, entity_type: str, entity_id: str, 
                                 new_values: Dict[str, Any], user_id: Optional[str] = None,
                                 user_email: Optional[str] = None, ip_address: Optional[str] = None) -> AuditLog:
        """Log entity creation event."""
        audit_data = {
            'client_id': client_id,
            'action': 'created',
            'entity_type': entity_type,
            'entity_id': entity_id,
            'new_values': new_values,
            'user_id': user_id,
            'user_email': user_email,
            'ip_address': ip_address
        }
        
        return await self.log_audit_event(audit_data)
    
    async def log_entity_update(self, client_id: str, entity_type: str, entity_id: str,
                               old_values: Dict[str, Any], new_values: Dict[str, Any],
                               user_id: Optional[str] = None, user_email: Optional[str] = None,
                               ip_address: Optional[str] = None) -> AuditLog:
        """Log entity update event."""
        audit_data = {
            'client_id': client_id,
            'action': 'updated',
            'entity_type': entity_type,
            'entity_id': entity_id,
            'old_values': old_values,
            'new_values': new_values,
            'user_id': user_id,
            'user_email': user_email,
            'ip_address': ip_address
        }
        
        return await self.log_audit_event(audit_data)
    
    async def log_entity_deletion(self, client_id: str, entity_type: str, entity_id: str,
                                 old_values: Dict[str, Any], user_id: Optional[str] = None,
                                 user_email: Optional[str] = None, ip_address: Optional[str] = None) -> AuditLog:
        """Log entity deletion event."""
        audit_data = {
            'client_id': client_id,
            'action': 'deleted',
            'entity_type': entity_type,
            'entity_id': entity_id,
            'old_values': old_values,
            'user_id': user_id,
            'user_email': user_email,
            'ip_address': ip_address
        }
        
        return await self.log_audit_event(audit_data)
    
    async def get_audit_logs_for_client(self, client_id: str, limit: int = 100) -> List[AuditLog]:
        """Get recent audit logs for a client."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("audit_logs").select("*").eq("client_id", client_id).order("created_at", desc=True).limit(limit).execute()
                
                audit_logs = []
                for log_data in response.data:
                    # Parse datetime strings
                    if log_data.get('created_at'):
                        log_data['created_at'] = datetime.fromisoformat(log_data['created_at'].replace('Z', '+00:00'))
                    
                    audit_logs.append(AuditLog(**log_data))
                
                return audit_logs
            
            return []
            
        except Exception as e:
            logger.error(f"Error getting audit logs for client {client_id}: {e}")
            return []
    
    async def get_audit_logs_for_entity(self, client_id: str, entity_type: str, entity_id: str) -> List[AuditLog]:
        """Get audit logs for a specific entity."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("audit_logs").select("*").eq("client_id", client_id).eq("entity_type", entity_type).eq("entity_id", entity_id).order("created_at", desc=False).execute()
                
                audit_logs = []
                for log_data in response.data:
                    # Parse datetime strings
                    if log_data.get('created_at'):
                        log_data['created_at'] = datetime.fromisoformat(log_data['created_at'].replace('Z', '+00:00'))
                    
                    audit_logs.append(AuditLog(**log_data))
                
                return audit_logs
            
            return []
            
        except Exception as e:
            logger.error(f"Error getting audit logs for entity {entity_type}:{entity_id}: {e}")
            return []


# Global instance
tool_calls_manager = ToolCallsManager()


