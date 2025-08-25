"""
Client management database operations for multi-tenant voice agent platform.
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from uuid import uuid4

from shared.config import config
from shared.models.client import Client, ClientStatus, SubscriptionPlan, ClientKnowledgeBase, ClientConfiguration, ClientMetrics
from shared.database import db_manager

logger = logging.getLogger(__name__)


class ClientManager:
    """Manages client-related database operations for multi-tenancy."""
    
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
    # CLIENT OPERATIONS
    # =============================================================================
    
    async def create_client(self, client_data: Dict[str, Any]) -> Client:
        """Create a new client in the database."""
        try:
            # Generate unique ID
            client_id = str(uuid4())
            client_data['id'] = client_id
            client_data['created_at'] = datetime.utcnow()
            client_data['updated_at'] = datetime.utcnow()
            
            # Create client object
            client = Client(**client_data)
            
            # Store in Supabase
            if self.supabase_client and self.supabase_client.client:
                # Convert datetime objects to ISO strings for JSON serialization
                client_dict = client.model_dump()
                client_dict['created_at'] = client_dict['created_at'].isoformat() if client_dict['created_at'] else None
                client_dict['updated_at'] = client_dict['updated_at'].isoformat() if client_dict['updated_at'] else None
                client_dict['trial_ends_at'] = client_dict['trial_ends_at'].isoformat() if client_dict.get('trial_ends_at') else None
                
                response = self.supabase_client.client.table("clients").insert(client_dict).execute()
                if response.data:
                    logger.info(f"Created client {client_id} in Supabase")
                    
                    # Create default configuration
                    await self.create_client_configuration(client_id)
            
            # Cache in Redis
            if self.redis_client:
                cache_dict = client.model_dump()
                cache_dict['created_at'] = cache_dict['created_at'].isoformat() if cache_dict['created_at'] else None
                cache_dict['updated_at'] = cache_dict['updated_at'].isoformat() if cache_dict['updated_at'] else None
                cache_dict['trial_ends_at'] = cache_dict['trial_ends_at'].isoformat() if cache_dict.get('trial_ends_at') else None
                
                await self.redis_client.set_cache(
                    f"client:{client_id}", 
                    cache_dict, 
                    ttl=3600  # 1 hour cache
                )
            
            return client
            
        except Exception as e:
            logger.error(f"Error creating client: {e}")
            raise
    
    async def get_client(self, client_id: str) -> Optional[Client]:
        """Retrieve a client by ID."""
        try:
            # Try Redis cache first
            if self.redis_client:
                cached_client = await self.redis_client.get_cache(f"client:{client_id}")
                if cached_client:
                    return Client(**cached_client)
            
            # Fetch from Supabase
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("clients").select("*").eq("id", client_id).execute()
                if response.data:
                    client_data = response.data[0]
                    
                    # Parse datetime strings back to datetime objects
                    if client_data.get('created_at'):
                        client_data['created_at'] = datetime.fromisoformat(client_data['created_at'].replace('Z', '+00:00'))
                    if client_data.get('updated_at'):
                        client_data['updated_at'] = datetime.fromisoformat(client_data['updated_at'].replace('Z', '+00:00'))
                    if client_data.get('trial_ends_at'):
                        client_data['trial_ends_at'] = datetime.fromisoformat(client_data['trial_ends_at'].replace('Z', '+00:00'))
                    
                    client = Client(**client_data)
                    
                    # Cache in Redis
                    if self.redis_client:
                        cache_dict = client.model_dump()
                        cache_dict['created_at'] = cache_dict['created_at'].isoformat() if cache_dict['created_at'] else None
                        cache_dict['updated_at'] = cache_dict['updated_at'].isoformat() if cache_dict['updated_at'] else None
                        cache_dict['trial_ends_at'] = cache_dict['trial_ends_at'].isoformat() if cache_dict.get('trial_ends_at') else None
                        
                        await self.redis_client.set_cache(
                            f"client:{client_id}", 
                            cache_dict, 
                            ttl=3600
                        )
                    
                    return client
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting client {client_id}: {e}")
            return None
    
    async def get_client_by_domain(self, domain: str) -> Optional[Client]:
        """Retrieve a client by domain."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("clients").select("*").eq("domain", domain).execute()
                if response.data:
                    client_data = response.data[0]
                    
                    # Parse datetime strings
                    if client_data.get('created_at'):
                        client_data['created_at'] = datetime.fromisoformat(client_data['created_at'].replace('Z', '+00:00'))
                    if client_data.get('updated_at'):
                        client_data['updated_at'] = datetime.fromisoformat(client_data['updated_at'].replace('Z', '+00:00'))
                    if client_data.get('trial_ends_at'):
                        client_data['trial_ends_at'] = datetime.fromisoformat(client_data['trial_ends_at'].replace('Z', '+00:00'))
                    
                    return Client(**client_data)
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting client by domain {domain}: {e}")
            return None
    
    async def update_client(self, client_id: str, update_data: Dict[str, Any]) -> bool:
        """Update client information."""
        try:
            update_data['updated_at'] = datetime.utcnow()
            
            if self.supabase_client and self.supabase_client.client:
                # Convert datetime objects to ISO strings
                if update_data.get('trial_ends_at'):
                    update_data['trial_ends_at'] = update_data['trial_ends_at'].isoformat()
                
                response = self.supabase_client.client.table("clients").update(update_data).eq("id", client_id).execute()
                
                if response.data:
                    # Clear cache
                    if self.redis_client:
                        await self.redis_client.delete_cache(f"client:{client_id}")
                    
                    logger.info(f"Updated client {client_id}")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error updating client {client_id}: {e}")
            return False
    
    async def list_active_clients(self) -> List[Client]:
        """Get all active clients."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("clients").select("*").eq("status", "active").execute()
                
                clients = []
                for client_data in response.data:
                    # Parse datetime strings
                    if client_data.get('created_at'):
                        client_data['created_at'] = datetime.fromisoformat(client_data['created_at'].replace('Z', '+00:00'))
                    if client_data.get('updated_at'):
                        client_data['updated_at'] = datetime.fromisoformat(client_data['updated_at'].replace('Z', '+00:00'))
                    if client_data.get('trial_ends_at'):
                        client_data['trial_ends_at'] = datetime.fromisoformat(client_data['trial_ends_at'].replace('Z', '+00:00'))
                    
                    clients.append(Client(**client_data))
                
                return clients
            
            return []
            
        except Exception as e:
            logger.error(f"Error listing active clients: {e}")
            return []
    
    # =============================================================================
    # CLIENT KNOWLEDGE BASE OPERATIONS
    # =============================================================================
    
    async def add_knowledge_entry(self, client_id: str, knowledge_data: Dict[str, Any]) -> ClientKnowledgeBase:
        """Add a knowledge base entry for a client."""
        try:
            knowledge_data['client_id'] = client_id
            knowledge_data['id'] = str(uuid4())
            knowledge_data['created_at'] = datetime.utcnow()
            knowledge_data['updated_at'] = datetime.utcnow()
            
            knowledge_entry = ClientKnowledgeBase(**knowledge_data)
            
            if self.supabase_client and self.supabase_client.client:
                # Convert datetime objects to ISO strings
                entry_dict = knowledge_entry.model_dump()
                entry_dict['created_at'] = entry_dict['created_at'].isoformat()
                entry_dict['updated_at'] = entry_dict['updated_at'].isoformat()
                
                response = self.supabase_client.client.table("client_knowledge_base").insert(entry_dict).execute()
                if response.data:
                    logger.info(f"Added knowledge entry for client {client_id}")
            
            return knowledge_entry
            
        except Exception as e:
            logger.error(f"Error adding knowledge entry for client {client_id}: {e}")
            raise
    
    async def search_knowledge_base(self, client_id: str, query: str, limit: int = 5) -> List[ClientKnowledgeBase]:
        """Search client knowledge base using semantic similarity."""
        try:
            if self.supabase_client and self.supabase_client.client:
                # For now, simple text search - later implement vector similarity
                response = self.supabase_client.client.table("client_knowledge_base").select("*").eq("client_id", client_id).eq("is_active", True).execute()
                
                entries = []
                for entry_data in response.data:
                    # Parse datetime strings
                    if entry_data.get('created_at'):
                        entry_data['created_at'] = datetime.fromisoformat(entry_data['created_at'].replace('Z', '+00:00'))
                    if entry_data.get('updated_at'):
                        entry_data['updated_at'] = datetime.fromisoformat(entry_data['updated_at'].replace('Z', '+00:00'))
                    
                    entries.append(ClientKnowledgeBase(**entry_data))
                
                # Simple relevance scoring (later replace with vector similarity)
                scored_entries = []
                for entry in entries:
                    score = 0
                    query_lower = query.lower()
                    
                    if query_lower in entry.title.lower():
                        score += 3
                    if query_lower in entry.content.lower():
                        score += 2
                    if any(tag.lower() in query_lower for tag in entry.tags):
                        score += 1
                    
                    scored_entries.append((entry, score))
                
                # Sort by score and return top results
                scored_entries.sort(key=lambda x: x[1], reverse=True)
                return [entry for entry, score in scored_entries[:limit]]
            
            return []
            
        except Exception as e:
            logger.error(f"Error searching knowledge base for client {client_id}: {e}")
            return []
    
    # =============================================================================
    # CLIENT CONFIGURATION OPERATIONS
    # =============================================================================
    
    async def create_client_configuration(self, client_id: str) -> ClientConfiguration:
        """Create default configuration for a new client."""
        try:
            config_data = {
                'id': str(uuid4()),
                'client_id': client_id,
                'feature_flags': {
                    'audio_recording': True,
                    'conversation_analytics': True,
                    'lead_scoring': False,
                    'crm_integration': False
                },
                'created_at': datetime.utcnow(),
                'updated_at': datetime.utcnow()
            }
            
            config = ClientConfiguration(**config_data)
            
            if self.supabase_client and self.supabase_client.client:
                config_dict = config.model_dump()
                config_dict['created_at'] = config_dict['created_at'].isoformat()
                config_dict['updated_at'] = config_dict['updated_at'].isoformat()
                
                response = self.supabase_client.client.table("client_configurations").insert(config_dict).execute()
                if response.data:
                    logger.info(f"Created default configuration for client {client_id}")
            
            return config
            
        except Exception as e:
            logger.error(f"Error creating configuration for client {client_id}: {e}")
            raise
    
    async def get_client_configuration(self, client_id: str) -> Optional[ClientConfiguration]:
        """Get client configuration."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("client_configurations").select("*").eq("client_id", client_id).execute()
                if response.data:
                    config_data = response.data[0]
                    
                    # Parse datetime strings
                    if config_data.get('created_at'):
                        config_data['created_at'] = datetime.fromisoformat(config_data['created_at'].replace('Z', '+00:00'))
                    if config_data.get('updated_at'):
                        config_data['updated_at'] = datetime.fromisoformat(config_data['updated_at'].replace('Z', '+00:00'))
                    
                    return ClientConfiguration(**config_data)
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting configuration for client {client_id}: {e}")
            return None
    
    # =============================================================================
    # CLIENT METRICS OPERATIONS
    # =============================================================================
    
    async def update_client_metrics(self, client_id: str, metrics_data: Dict[str, Any]) -> bool:
        """Update client performance metrics."""
        try:
            if self.supabase_client and self.supabase_client.client:
                # Check if metrics exist for today
                today = datetime.utcnow().date()
                response = self.supabase_client.client.table("client_metrics").select("*").eq("client_id", client_id).eq("metric_date", today.isoformat()).execute()
                
                if response.data:
                    # Update existing metrics
                    response = self.supabase_client.client.table("client_metrics").update(metrics_data).eq("client_id", client_id).eq("metric_date", today.isoformat()).execute()
                else:
                    # Create new metrics for today
                    metrics_data['client_id'] = client_id
                    metrics_data['metric_date'] = today.isoformat()
                    metrics_data['created_at'] = datetime.utcnow().isoformat()
                    metrics_data['updated_at'] = datetime.utcnow().isoformat()
                    
                    response = self.supabase_client.client.table("client_metrics").insert(metrics_data).execute()
                
                if response.data:
                    logger.info(f"Updated metrics for client {client_id}")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error updating metrics for client {client_id}: {e}")
            return False
    
    async def get_client_metrics(self, client_id: str, days: int = 30) -> List[ClientMetrics]:
        """Get client metrics for the last N days."""
        try:
            if self.supabase_client and self.supabase_client.client:
                end_date = datetime.utcnow().date()
                start_date = end_date - timedelta(days=days)
                
                response = self.supabase_client.client.table("client_metrics").select("*").eq("client_id", client_id).gte("metric_date", start_date.isoformat()).lte("metric_date", end_date.isoformat()).order("metric_date", desc=False).execute()
                
                metrics = []
                for metric_data in response.data:
                    # Parse datetime strings
                    if metric_data.get('created_at'):
                        metric_data['created_at'] = datetime.fromisoformat(metric_data['created_at'].replace('Z', '+00:00'))
                    if metric_data.get('updated_at'):
                        metric_data['updated_at'] = datetime.fromisoformat(metric_data['updated_at'].replace('Z', '+00:00'))
                    if metric_data.get('metric_date'):
                        metric_data['metric_date'] = datetime.fromisoformat(metric_data['metric_date'].replace('Z', '+00:00'))
                    
                    metrics.append(ClientMetrics(**metric_data))
                
                return metrics
            
            return []
            
        except Exception as e:
            logger.error(f"Error getting metrics for client {client_id}: {e}")
            return []


# Global instance
client_manager = ClientManager()


