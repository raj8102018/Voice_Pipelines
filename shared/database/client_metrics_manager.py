"""
Client metrics manager for tracking business intelligence data.
"""

import asyncio
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from uuid import uuid4

from .supabase_client import supabase_client
from ..models.lead import CallOutcome

logger = logging.getLogger(__name__)


class ClientMetricsManager:
    """Manages client metrics and business intelligence data."""
    
    def __init__(self):
        """Initialize the client metrics manager."""
        self.supabase_client = supabase_client
    
    async def initialize(self) -> None:
        """Initialize the metrics manager."""
        try:
            # Ensure supabase client is connected
            if not self.supabase_client.client:
                await self.supabase_client.connect()
            logger.info("✅ Client metrics manager initialized successfully")
        except Exception as e:
            logger.error(f"❌ Error initializing client metrics manager: {e}")
    
    async def track_call_completion(self, 
                                  client_id: str, 
                                  call_id: str, 
                                  outcome: CallOutcome,
                                  duration_seconds: Optional[int] = None,
                                  lead_id: Optional[str] = None) -> bool:
        """Track call completion metrics for a client by updating daily aggregated metrics."""
        try:
            today = datetime.utcnow().date()
            
            # Check if metrics record exists for today
            response = self.supabase_client.client.table("client_metrics").select("*").eq("client_id", client_id).eq("metric_date", today.isoformat()).execute()
            
            if response.data and len(response.data) > 0:
                # Update existing record
                existing_metrics = response.data[0]
                
                # Increment call counts
                total_calls = existing_metrics.get("total_calls", 0) + 1
                successful_calls = existing_metrics.get("successful_calls", 0)
                failed_calls = existing_metrics.get("failed_calls", 0)
                
                if outcome == CallOutcome.SUCCESSFUL:
                    successful_calls += 1
                else:
                    failed_calls += 1
                
                # Calculate new average call duration
                current_avg_duration = existing_metrics.get("average_call_duration", 0) or 0
                total_duration = current_avg_duration * (total_calls - 1) + (duration_seconds or 0)
                new_avg_duration = total_duration / total_calls if total_calls > 0 else 0
                
                # Update the record
                update_data = {
                    "total_calls": total_calls,
                    "successful_calls": successful_calls,
                    "failed_calls": failed_calls,
                    "average_call_duration": new_avg_duration,
                    "updated_at": datetime.utcnow().isoformat()
                }
                
                update_response = self.supabase_client.client.table("client_metrics").update(update_data).eq("id", existing_metrics["id"]).execute()
                
                if update_response.data:
                    logger.info(f"✅ Updated call completion metrics for client {client_id} on {today}")
                    return True
                else:
                    logger.error(f"❌ Failed to update call completion metrics for client {client_id}")
                    return False
            else:
                # Create new record for today
                new_metrics_data = {
                    "id": str(uuid4()),
                    "client_id": client_id,
                    "metric_date": today.isoformat(),
                    "total_calls": 1,
                    "successful_calls": 1 if outcome == CallOutcome.SUCCESSFUL else 0,
                    "failed_calls": 0 if outcome == CallOutcome.SUCCESSFUL else 1,
                    "average_call_duration": duration_seconds or 0,
                    "conversation_success_rate": 100.0 if outcome == CallOutcome.SUCCESSFUL else 0.0
                }
                
                insert_response = self.supabase_client.client.table("client_metrics").insert(new_metrics_data).execute()
                
                if insert_response.data:
                    logger.info(f"✅ Created call completion metrics for client {client_id} on {today}")
                    return True
                else:
                    logger.error(f"❌ Failed to create call completion metrics for client {client_id}")
                    return False
                
        except Exception as e:
            logger.error(f"❌ Error tracking call completion metric: {e}")
            return False
    
    async def track_lead_status_change(self, 
                                    client_id: str, 
                                    lead_id: str, 
                                    old_status: str, 
                                    new_status: str,
                                    notes: Optional[str] = None) -> bool:
        """Track lead status change metrics for a client by updating daily aggregated metrics."""
        try:
            today = datetime.utcnow().date()
            
            # Check if metrics record exists for today
            response = self.supabase_client.client.table("client_metrics").select("*").eq("client_id", client_id).eq("metric_date", today.isoformat()).execute()
            
            if response.data and len(response.data) > 0:
                # Update existing record
                existing_metrics = response.data[0]
                
                # Increment leads generated if status changed to interested/qualified
                leads_generated = existing_metrics.get("leads_generated", 0)
                conversions = existing_metrics.get("conversions", 0)
                
                if new_status in ["interested", "qualified", "proposal_sent", "negotiation", "closed_won"]:
                    leads_generated += 1
                
                if new_status in ["closed_won"]:
                    conversions += 1
                
                # Update the record
                update_data = {
                    "leads_generated": leads_generated,
                    "conversions": conversions,
                    "updated_at": datetime.utcnow().isoformat()
                }
                
                update_response = self.supabase_client.client.table("client_metrics").update(update_data).eq("id", existing_metrics["id"]).execute()
                
                if update_response.data:
                    logger.info(f"✅ Updated lead status change metrics for client {client_id} on {today}")
                    return True
                else:
                    logger.error(f"❌ Failed to update lead status change metrics for client {client_id}")
                    return False
            else:
                # Create new record for today if it doesn't exist
                new_metrics_data = {
                    "id": str(uuid4()),
                    "client_id": client_id,
                    "metric_date": today.isoformat(),
                    "leads_generated": 1 if new_status in ["interested", "qualified", "proposal_sent", "negotiation", "closed_won"] else 0,
                    "conversions": 1 if new_status in ["closed_won"] else 0
                }
                
                insert_response = self.supabase_client.client.table("client_metrics").insert(new_metrics_data).execute()
                
                if insert_response.data:
                    logger.info(f"✅ Created lead status change metrics for client {client_id} on {today}")
                    return True
                else:
                    logger.error(f"❌ Failed to create lead status change metrics for client {client_id}")
                    return False
                
        except Exception as e:
            logger.error(f"❌ Error tracking lead status change metric: {e}")
            return False
    
    async def track_conversation_message(self, 
                                       client_id: str, 
                                       call_id: str, 
                                       message_count: int,
                                       role: str) -> bool:
        """Track conversation message metrics for a client by updating daily aggregated metrics."""
        try:
            today = datetime.utcnow().date()
            
            # Check if metrics record exists for today
            response = self.supabase_client.client.table("client_metrics").select("*").eq("client_id", client_id).eq("metric_date", today.isoformat()).execute()
            
            if response.data and len(response.data) > 0:
                # Update existing record - conversation success rate can be calculated from successful calls
                # For now, we'll just update the timestamp to show activity
                update_data = {
                    "updated_at": datetime.utcnow().isoformat()
                }
                
                update_response = self.supabase_client.client.table("client_metrics").update(update_data).eq("id", response.data[0]["id"]).execute()
                
                if update_response.data:
                    logger.info(f"✅ Updated conversation message metrics for client {client_id} on {today}")
                    return True
                else:
                    logger.error(f"❌ Failed to update conversation message metrics for client {client_id}")
                    return False
            else:
                # Create new record for today if it doesn't exist
                new_metrics_data = {
                    "id": str(uuid4()),
                    "client_id": client_id,
                    "metric_date": today.isoformat()
                }
                
                insert_response = self.supabase_client.client.table("client_metrics").insert(new_metrics_data).execute()
                
                if insert_response.data:
                    logger.info(f"✅ Created conversation message metrics for client {client_id} on {today}")
                    return True
                else:
                    logger.error(f"❌ Failed to create conversation message metrics for client {client_id}")
                    return False
                
        except Exception as e:
            logger.error(f"❌ Error tracking conversation message metric: {e}")
            return False
    
    async def get_client_summary_metrics(self, client_id: str, days: int = 30) -> Dict[str, Any]:
        """Get summary metrics for a client over a specified period."""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Get all metrics for the client in the time period
            response = self.supabase_client.client.table("client_metrics").select("*").eq("client_id", client_id).gte("metric_date", cutoff_date.isoformat()).execute()
            
            if not response.data:
                return {
                    "client_id": client_id,
                    "period_days": days,
                    "total_calls": 0,
                    "successful_calls": 0,
                    "failed_calls": 0,
                    "total_leads": 0,
                    "converted_leads": 0,
                    "avg_call_duration": 0,
                    "conversation_success_rate": 0
                }
            
            metrics = response.data
            
            # Aggregate metrics from daily records
            total_calls = sum(m.get("total_calls", 0) for m in metrics)
            successful_calls = sum(m.get("successful_calls", 0) for m in metrics)
            failed_calls = sum(m.get("failed_calls", 0) for m in metrics)
            total_leads = sum(m.get("leads_generated", 0) for m in metrics)
            conversions = sum(m.get("conversions", 0) for m in metrics)
            
            # Calculate weighted average call duration
            total_duration = sum(m.get("average_call_duration", 0) * m.get("total_calls", 0) for m in metrics)
            avg_call_duration = total_duration / total_calls if total_calls > 0 else 0
            
            # Calculate weighted average conversation success rate
            total_success_rate = sum(m.get("conversation_success_rate", 0) * m.get("total_calls", 0) for m in metrics)
            avg_conversation_success_rate = total_success_rate / total_calls if total_calls > 0 else 0
            
            return {
                "client_id": client_id,
                "period_days": days,
                "total_calls": total_calls,
                "successful_calls": successful_calls,
                "failed_calls": failed_calls,
                "success_rate": (successful_calls / total_calls * 100) if total_calls > 0 else 0,
                "total_leads": total_leads,
                "converted_leads": conversions,
                "conversion_rate": (conversions / total_leads * 100) if total_leads > 0 else 0,
                "avg_call_duration": avg_call_duration,
                "conversation_success_rate": avg_conversation_success_rate
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting client summary metrics: {e}")
            return {}
    
    async def get_all_clients_summary(self, days: int = 30) -> List[Dict[str, Any]]:
        """Get summary metrics for all clients over a specified period."""
        try:
            # Get all unique client IDs
            response = self.supabase_client.client.table("clients").select("id, name").execute()
            
            if not response.data:
                return []
            
            client_summaries = []
            for client in response.data:
                client_id = client["id"]
                summary = await self.get_client_summary_metrics(client_id, days)
                if summary:
                    summary["client_name"] = client.get("name", "Unknown")
                    client_summaries.append(summary)
            
            return client_summaries
            
        except Exception as e:
            logger.error(f"❌ Error getting all clients summary: {e}")
            return []


# Global client metrics manager instance
client_metrics_manager = ClientMetricsManager()
