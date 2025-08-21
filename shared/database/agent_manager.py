"""
Agent management database operations for the voice agent platform.
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from uuid import uuid4

from shared.config import config
from shared.models.agent import Agent, AgentPerformance, AgentRole, AgentStatus
from shared.database import db_manager

logger = logging.getLogger(__name__)


class AgentManager:
    """Manages agent-related database operations."""
    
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
    # AGENT OPERATIONS
    # =============================================================================
    
    async def create_agent(self, agent_data: Dict[str, Any]) -> Agent:
        """Create a new agent in the database."""
        try:
            # Generate unique ID
            agent_id = str(uuid4())
            agent_data['id'] = agent_id
            agent_data['created_at'] = datetime.utcnow()
            agent_data['updated_at'] = datetime.utcnow()
            
            # Create agent object
            agent = Agent(**agent_data)
            
            # Store in Supabase
            if self.supabase_client and self.supabase_client.client:
                # Convert datetime objects to ISO strings for JSON serialization
                agent_dict = agent.model_dump()
                agent_dict['created_at'] = agent_dict['created_at'].isoformat() if agent_dict['created_at'] else None
                agent_dict['updated_at'] = agent_dict['updated_at'].isoformat() if agent_dict['updated_at'] else None
                agent_dict['last_active'] = agent_dict['last_active'].isoformat() if agent_dict.get('last_active') else None
                
                response = self.supabase_client.client.table("agents").insert(agent_dict).execute()
                if response.data:
                    logger.info(f"Created agent {agent_id} in Supabase")
            
            # Cache in Redis
            if self.redis_client:
                cache_key = f"agent:{agent_id}"
                await self.redis_client.setex(
                    cache_key,
                    3600,  # 1 hour cache
                    json.dumps(agent_dict)
                )
                logger.info(f"Cached agent {agent_id} in Redis")
            
            return agent
            
        except Exception as e:
            logger.error(f"Error creating agent: {e}")
            raise
    
    async def get_agent(self, agent_id: str) -> Optional[Agent]:
        """Get an agent by ID."""
        try:
            # Try Redis cache first
            if self.redis_client:
                cache_key = f"agent:{agent_id}"
                cached_data = await self.redis_client.get(cache_key)
                if cached_data:
                    agent_dict = json.loads(cached_data)
                    return Agent(**agent_dict)
            
            # Get from Supabase
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("agents").select("*").eq("id", agent_id).execute()
                if response.data:
                    agent_dict = response.data[0]
                    agent = Agent(**agent_dict)
                    
                    # Cache in Redis
                    if self.redis_client:
                        await self.redis_client.setex(
                            cache_key,
                            3600,
                            json.dumps(agent_dict)
                        )
                    
                    return agent
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting agent {agent_id}: {e}")
            return None
    
    async def get_agent_by_email(self, email: str) -> Optional[Agent]:
        """Get an agent by email."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("agents").select("*").eq("email", email).execute()
                if response.data:
                    agent_dict = response.data[0]
                    return Agent(**agent_dict)
            return None
            
        except Exception as e:
            logger.error(f"Error getting agent by email {email}: {e}")
            return None
    
    async def update_agent(self, agent_id: str, agent_data: Dict[str, Any]) -> bool:
        """Update an agent."""
        try:
            agent_data['updated_at'] = datetime.utcnow()
            
            # Update in Supabase
            if self.supabase_client and self.supabase_client.client:
                # Convert datetime objects to ISO strings
                update_data = agent_data.copy()
                if 'updated_at' in update_data:
                    update_data['updated_at'] = update_data['updated_at'].isoformat()
                if 'last_active' in update_data and update_data['last_active']:
                    update_data['last_active'] = update_data['last_active'].isoformat()
                
                response = self.supabase_client.client.table("agents").update(update_data).eq("id", agent_id).execute()
                if response.data:
                    logger.info(f"Updated agent {agent_id} in Supabase")
                    
                    # Invalidate cache
                    if self.redis_client:
                        await self.redis_client.delete(f"agent:{agent_id}")
                    
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error updating agent {agent_id}: {e}")
            return False
    
    async def get_active_agents(self) -> List[Agent]:
        """Get all active agents."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("agents").select("*").eq("status", "active").execute()
                agents = []
                for agent_dict in response.data:
                    agents.append(Agent(**agent_dict))
                return agents
            return []
            
        except Exception as e:
            logger.error(f"Error getting active agents: {e}")
            return []
    
    async def assign_lead_to_agent(self, lead_id: str, agent_id: str) -> bool:
        """Assign a lead to an agent."""
        try:
            # Update lead's assigned_to field
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("leads").update({"assigned_to": agent_id}).eq("id", lead_id).execute()
                if response.data:
                    logger.info(f"Assigned lead {lead_id} to agent {agent_id}")
                    
                    # Update agent's total_leads_assigned count
                    agent = await self.get_agent(agent_id)
                    if agent:
                        await self.update_agent(agent_id, {
                            "total_leads_assigned": agent.total_leads_assigned + 1
                        })
                    
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error assigning lead {lead_id} to agent {agent_id}: {e}")
            return False
    
    async def get_agent_leads(self, agent_id: str) -> List[Dict[str, Any]]:
        """Get all leads assigned to an agent."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("leads").select("*").eq("assigned_to", agent_id).execute()
                return response.data or []
            return []
            
        except Exception as e:
            logger.error(f"Error getting leads for agent {agent_id}: {e}")
            return []
    
    async def update_agent_performance(self, agent_id: str, performance_data: Dict[str, Any]) -> bool:
        """Update agent performance metrics."""
        try:
            # Get current agent
            agent = await self.get_agent(agent_id)
            if not agent:
                return False
            
            # Update performance metrics
            update_data = {
                "total_calls_made": agent.total_calls_made + performance_data.get("calls_made", 0),
                "conversion_rate": performance_data.get("conversion_rate", agent.conversion_rate),
                "last_active": datetime.utcnow()
            }
            
            success = await self.update_agent(agent_id, update_data)
            return success
            
        except Exception as e:
            logger.error(f"Error updating agent performance {agent_id}: {e}")
            return False


# Global agent manager instance
agent_manager = AgentManager()
