"""
Audit logs manager for tracking all database operations and changes.
"""

import asyncio
import logging
from typing import Dict, Any, Optional, Union
from datetime import datetime
from uuid import uuid4
import json

from .supabase_client import supabase_client

logger = logging.getLogger(__name__)


class AuditLogsManager:
    """Manages audit logging for all database operations."""
    
    def __init__(self):
        """Initialize the audit logs manager."""
        self.supabase_client = supabase_client
    
    async def initialize(self) -> None:
        """Initialize the audit logs manager."""
        try:
            # Ensure supabase client is connected
            if not self.supabase_client.client:
                await self.supabase_client.connect()
            logger.info("✅ Audit logs manager initialized successfully")
        except Exception as e:
            logger.error(f"❌ Error initializing audit logs manager: {e}")
    
    async def log_operation(self,
                           client_id: str,
                           action: str,
                           entity_type: str,
                           entity_id: Optional[str] = None,
                           old_values: Optional[Dict[str, Any]] = None,
                           new_values: Optional[Dict[str, Any]] = None,
                           user_id: Optional[str] = None,
                           user_email: Optional[str] = None,
                           ip_address: Optional[str] = None,
                           additional_context: Optional[Dict[str, Any]] = None) -> bool:
        """
        Log an audit operation.
        
        Args:
            client_id: The client ID this operation belongs to
            action: The action being performed (e.g., 'create', 'update', 'delete', 'status_change')
            entity_type: The type of entity being operated on (e.g., 'lead', 'call', 'session', 'conversation_message')
            entity_id: The ID of the entity being operated on
            old_values: Previous values before the operation (for updates)
            new_values: New values after the operation
            user_id: ID of the user performing the operation
            user_email: Email of the user performing the operation
            ip_address: IP address of the request
            additional_context: Any additional context to include in the log
        """
        try:
            # Prepare audit log data
            audit_data = {
                "id": str(uuid4()),
                "client_id": client_id,
                "action": action,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "old_values": old_values,
                "new_values": new_values,
                "user_id": user_id,
                "user_email": user_email,
                "ip_address": ip_address
            }
            
            # Add additional context to new_values if provided
            if additional_context:
                if new_values is None:
                    new_values = {}
                new_values["_audit_context"] = additional_context
                audit_data["new_values"] = new_values
            
            # Insert the audit log
            response = self.supabase_client.client.table("audit_logs").insert(audit_data).execute()
            
            if response.data:
                logger.info(f"✅ Audit log created: {action} on {entity_type} {entity_id or 'N/A'} for client {client_id}")
                return True
            else:
                logger.error(f"❌ Failed to create audit log: {action} on {entity_type}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Error creating audit log: {e}")
            return False
    
    # Convenience methods for common operations
    
    async def log_lead_created(self, client_id: str, lead_id: str, lead_data: Dict[str, Any], 
                              user_id: Optional[str] = None, user_email: Optional[str] = None) -> bool:
        """Log lead creation."""
        return await self.log_operation(
            client_id=client_id,
            action="create",
            entity_type="lead",
            entity_id=lead_id,
            new_values=lead_data,
            user_id=user_id,
            user_email=user_email
        )
    
    async def log_lead_updated(self, client_id: str, lead_id: str, old_data: Dict[str, Any], 
                              new_data: Dict[str, Any], user_id: Optional[str] = None, 
                              user_email: Optional[str] = None) -> bool:
        """Log lead update."""
        return await self.log_operation(
            client_id=client_id,
            action="update",
            entity_type="lead",
            entity_id=lead_id,
            old_values=old_data,
            new_values=new_data,
            user_id=user_id,
            user_email=user_email
        )
    
    async def log_lead_status_change(self, client_id: str, lead_id: str, old_status: str, 
                                   new_status: str, notes: Optional[str] = None,
                                   user_id: Optional[str] = None, user_email: Optional[str] = None) -> bool:
        """Log lead status change."""
        return await self.log_operation(
            client_id=client_id,
            action="status_change",
            entity_type="lead",
            entity_id=lead_id,
            old_values={"status": old_status},
            new_values={"status": new_status, "notes": notes},
            user_id=user_id,
            user_email=user_email
        )
    
    async def log_call_created(self, client_id: str, call_id: str, call_data: Dict[str, Any],
                              user_id: Optional[str] = None, user_email: Optional[str] = None) -> bool:
        """Log call creation."""
        return await self.log_operation(
            client_id=client_id,
            action="create",
            entity_type="call",
            entity_id=call_id,
            new_values=call_data,
            user_id=user_id,
            user_email=user_email
        )
    
    async def log_call_completed(self, client_id: str, call_id: str, outcome: str, 
                                summary: Optional[str] = None, key_points: Optional[list] = None,
                                user_id: Optional[str] = None, user_email: Optional[str] = None) -> bool:
        """Log call completion."""
        return await self.log_operation(
            client_id=client_id,
            action="complete",
            entity_type="call",
            entity_id=call_id,
            new_values={
                "outcome": outcome,
                "summary": summary,
                "key_points": key_points,
                "completed_at": datetime.utcnow().isoformat()
            },
            user_id=user_id,
            user_email=user_email
        )
    
    async def log_session_created(self, client_id: str, session_id: str, session_data: Dict[str, Any],
                                 user_id: Optional[str] = None, user_email: Optional[str] = None) -> bool:
        """Log session creation."""
        return await self.log_operation(
            client_id=client_id,
            action="create",
            entity_type="session",
            entity_id=session_id,
            new_values=session_data,
            user_id=user_id,
            user_email=user_email
        )
    
    async def log_session_ended(self, client_id: str, session_id: str, session_data: Dict[str, Any],
                               user_id: Optional[str] = None, user_email: Optional[str] = None) -> bool:
        """Log session ending."""
        return await self.log_operation(
            client_id=client_id,
            action="end",
            entity_type="session",
            entity_id=session_id,
            new_values=session_data,
            user_id=user_id,
            user_email=user_email
        )
    
    async def log_conversation_message(self, client_id: str, message_id: str, call_id: str,
                                     role: str, content: str, confidence: Optional[float] = None,
                                     user_id: Optional[str] = None, user_email: Optional[str] = None) -> bool:
        """Log conversation message."""
        return await self.log_operation(
            client_id=client_id,
            action="create",
            entity_type="conversation_message",
            entity_id=message_id,
            new_values={
                "call_id": call_id,
                "role": role,
                "content": content,
                "confidence": confidence
            },
            user_id=user_id,
            user_email=user_email
        )
    
    async def log_client_metrics_update(self, client_id: str, metric_date: str, 
                                      old_metrics: Optional[Dict[str, Any]] = None,
                                      new_metrics: Dict[str, Any] = None,
                                      user_id: Optional[str] = None, user_email: Optional[str] = None) -> bool:
        """Log client metrics update."""
        return await self.log_operation(
            client_id=client_id,
            action="metrics_update",
            entity_type="client_metrics",
            entity_id=metric_date,  # Use date as entity_id for metrics
            old_values=old_metrics,
            new_values=new_metrics,
            user_id=user_id,
            user_email=user_email
        )
    
    async def log_error(self, client_id: str, error_type: str, error_message: str, 
                       entity_type: Optional[str] = None, entity_id: Optional[str] = None,
                       additional_context: Optional[Dict[str, Any]] = None,
                       user_id: Optional[str] = None, user_email: Optional[str] = None) -> bool:
        """Log an error occurrence."""
        return await self.log_operation(
            client_id=client_id,
            action="error",
            entity_type=error_type,
            entity_id=entity_id,
            new_values={
                "error_message": error_message,
                "error_type": error_type,
                "entity_type": entity_type,
                "additional_context": additional_context
            },
            user_id=user_id,
            user_email=user_email
        )
    
    async def get_audit_logs(self, client_id: str, entity_type: Optional[str] = None, 
                            entity_id: Optional[str] = None, action: Optional[str] = None,
                            limit: int = 100, offset: int = 0) -> list:
        """Get audit logs with optional filtering."""
        try:
            query = self.supabase_client.client.table("audit_logs").select("*").eq("client_id", client_id)
            
            if entity_type:
                query = query.eq("entity_type", entity_type)
            if entity_id:
                query = query.eq("entity_id", entity_id)
            if action:
                query = query.eq("action", action)
            
            response = query.order("created_at", desc=True).range(offset, offset + limit - 1).execute()
            
            if response.data:
                return response.data
            else:
                return []
                
        except Exception as e:
            logger.error(f"❌ Error getting audit logs: {e}")
            return []
    
    async def get_audit_summary(self, client_id: str, days: int = 30) -> Dict[str, Any]:
        """Get audit summary for a client over a specified period."""
        try:
            from datetime import datetime, timedelta
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            response = self.supabase_client.client.table("audit_logs").select("*").eq("client_id", client_id).gte("created_at", cutoff_date.isoformat()).execute()
            
            if not response.data:
                return {
                    "client_id": client_id,
                    "period_days": days,
                    "total_operations": 0,
                    "operations_by_type": {},
                    "operations_by_action": {},
                    "recent_activity": []
                }
            
            logs = response.data
            
            # Count operations by entity type
            operations_by_type = {}
            operations_by_action = {}
            
            for log in logs:
                entity_type = log.get("entity_type", "unknown")
                action = log.get("action", "unknown")
                
                operations_by_type[entity_type] = operations_by_type.get(entity_type, 0) + 1
                operations_by_action[action] = operations_by_action.get(action, 0) + 1
            
            # Get recent activity
            recent_activity = logs[:10]  # Last 10 operations
            
            return {
                "client_id": client_id,
                "period_days": days,
                "total_operations": len(logs),
                "operations_by_type": operations_by_type,
                "operations_by_action": operations_by_action,
                "recent_activity": recent_activity
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting audit summary: {e}")
            return {}


# Global audit logs manager instance
audit_logs_manager = AuditLogsManager()
