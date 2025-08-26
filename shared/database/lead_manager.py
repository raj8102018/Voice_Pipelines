"""
Lead management database operations for the voice agent platform.
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from uuid import uuid4

from shared.config import config
from shared.models.lead import Lead, CallRecord, LeadContext, LeadStatus, CallOutcome
from shared.models.conversation import ConversationMessage
from shared.database import db_manager

logger = logging.getLogger(__name__)


class LeadManager:
    """Manages lead-related database operations."""
    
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
    # LEAD OPERATIONS
    # =============================================================================
    
    async def create_lead(self, lead_data: Dict[str, Any]) -> Lead:
        """Create a new lead in the database."""
        try:
            # Generate unique ID
            lead_id = str(uuid4())
            lead_data['id'] = lead_id
            lead_data['created_at'] = datetime.utcnow()
            lead_data['updated_at'] = datetime.utcnow()
            
            # Create lead object
            lead = Lead(**lead_data)
            
            # Store in Supabase
            if self.supabase_client and self.supabase_client.client:
                # Convert datetime objects to ISO strings for JSON serialization
                lead_dict = lead.model_dump()
                lead_dict['created_at'] = lead_dict['created_at'].isoformat() if lead_dict['created_at'] else None
                lead_dict['updated_at'] = lead_dict['updated_at'].isoformat() if lead_dict['updated_at'] else None
                lead_dict['last_contacted'] = lead_dict['last_contacted'].isoformat() if lead_dict.get('last_contacted') else None
                lead_dict['last_call_at'] = lead_dict['last_call_at'].isoformat() if lead_dict.get('last_call_at') else None
                
                response = self.supabase_client.client.table("leads").insert(lead_dict).execute()
                if response.data:
                    logger.info(f"Created lead {lead_id} in Supabase")
            
            # Cache in Redis
            if self.redis_client:
                # Convert datetime objects to ISO strings for JSON serialization
                cache_dict = lead.model_dump()
                cache_dict['created_at'] = cache_dict['created_at'].isoformat() if cache_dict['created_at'] else None
                cache_dict['updated_at'] = cache_dict['updated_at'].isoformat() if cache_dict['updated_at'] else None
                cache_dict['last_contacted'] = cache_dict['last_contacted'].isoformat() if cache_dict.get('last_contacted') else None
                cache_dict['last_call_at'] = cache_dict['last_call_at'].isoformat() if cache_dict.get('last_call_at') else None
                
                await self.redis_client.set_cache(
                    f"lead:{lead_id}", 
                    cache_dict, 
                    ttl=3600  # 1 hour cache
                )
            
            return lead
            
        except Exception as e:
            logger.error(f"Error creating lead: {e}")
            raise
    
    async def get_lead(self, lead_id: str) -> Optional[Lead]:
        """Retrieve a lead by ID."""
        try:
            # Try Redis cache first
            if self.redis_client:
                cached_lead = await self.redis_client.get_cache(f"lead:{lead_id}")
                if cached_lead:
                    return Lead(**cached_lead)
            
            # Fetch from Supabase
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("leads").select("*").eq("id", lead_id).execute()
                if response.data:
                    lead_data = response.data[0]
                    lead = Lead(**lead_data)
                    
                    # Cache in Redis
                    if self.redis_client:
                        # Convert datetime objects to ISO strings for JSON serialization
                        cache_dict = lead.model_dump()
                        cache_dict['created_at'] = cache_dict['created_at'].isoformat() if cache_dict['created_at'] else None
                        cache_dict['updated_at'] = cache_dict['updated_at'].isoformat() if cache_dict['updated_at'] else None
                        cache_dict['last_contacted'] = cache_dict['last_contacted'].isoformat() if cache_dict.get('last_contacted') else None
                        cache_dict['last_call_at'] = cache_dict['last_call_at'].isoformat() if cache_dict.get('last_call_at') else None
                        
                        await self.redis_client.set_cache(
                            f"lead:{lead_id}", 
                            cache_dict, 
                            ttl=3600
                        )
                    
                    return lead
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving lead {lead_id}: {e}")
            return None
    
    async def get_lead_by_phone(self, phone: str) -> Optional[Lead]:
        """Retrieve a lead by phone number."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("leads").select("*").eq("phone", phone).execute()
                if response.data:
                    lead_data = response.data[0]
                    lead = Lead(**lead_data)
                    
                    # Cache in Redis
                    if self.redis_client:
                        # Convert datetime objects to ISO strings for JSON serialization
                        cache_dict = lead.model_dump()
                        cache_dict['created_at'] = cache_dict['created_at'].isoformat() if cache_dict['created_at'] else None
                        cache_dict['updated_at'] = cache_dict['updated_at'].isoformat() if cache_dict['updated_at'] else None
                        cache_dict['last_contacted'] = cache_dict['last_contacted'].isoformat() if cache_dict.get('last_contacted') else None
                        cache_dict['last_call_at'] = cache_dict['last_call_at'].isoformat() if cache_dict.get('last_call_at') else None
                        
                        await self.redis_client.set_cache(
                            f"lead:{lead.id}", 
                            cache_dict, 
                            ttl=3600
                        )
                    
                    return lead
            
            return None
            
        except Exception as e:
            logger.error(f"Error retrieving lead by phone {phone}: {e}")
            return None
    
    async def update_lead(self, lead_id: str, updates: Dict[str, Any]) -> Optional[Lead]:
        """Update a lead in the database."""
        try:
            # Ensure updated_at is set if not already provided
            if 'updated_at' not in updates:
                updates['updated_at'] = datetime.utcnow().isoformat()
            
            # Update in Supabase
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("leads").update(updates).eq("id", lead_id).execute()
                if response.data:
                    # Get updated lead
                    return await self.get_lead(lead_id)
            
            return None
            
        except Exception as e:
            logger.error(f"Error updating lead {lead_id}: {e}")
            return None
    
    async def update_lead_status(self, lead_id: str, status: LeadStatus, notes: Optional[str] = None) -> bool:
        """Update lead status and optionally add notes."""
        try:
            updates = {
                'status': status.value,
                'updated_at': datetime.utcnow().isoformat(),
                'last_contacted': datetime.utcnow().isoformat()
            }
            
            if notes:
                # Append to existing notes
                lead = await self.get_lead(lead_id)
                if lead and lead.notes:
                    updates['notes'] = f"{lead.notes}\n\n{datetime.utcnow().strftime('%Y-%m-%d %H:%M')}: {notes}"
                else:
                    updates['notes'] = f"{datetime.utcnow().strftime('%Y-%m-%d %H:%M')}: {notes}"
            
            updated_lead = await self.update_lead(lead_id, updates)
            if updated_lead:
                # Invalidate Redis cache to ensure fresh data
                if self.redis_client:
                    await self.redis_client.delete_cache(f"lead:{lead_id}")
                logger.info(f"Updated lead {lead_id} status to {status.value}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error updating lead status {lead_id}: {e}")
            return False
    
    async def get_leads_for_calling(self, limit: int = 10) -> List[Lead]:
        """Get leads that need to be called."""
        try:
            if self.supabase_client and self.supabase_client.client:
                # Get leads with status NEW or FOLLOW_UP, ordered by priority
                response = self.supabase_client.client.table("leads").select("*").in_("status", [
                    LeadStatus.NEW.value, 
                    LeadStatus.FOLLOW_UP.value
                ]).order("created_at", desc=False).limit(limit).execute()
                
                leads = []
                for lead_data in response.data:
                    leads.append(Lead(**lead_data))
                
                return leads
            
            return []
            
        except Exception as e:
            logger.error(f"Error getting leads for calling: {e}")
            return []
    
    # =============================================================================
    # CALL RECORD OPERATIONS
    # =============================================================================
    
    async def create_call_record(self, call_data: Dict[str, Any]) -> CallRecord:
        """Create a new call record."""
        try:
            # Generate unique ID and set defaults
            call_id = str(uuid4())
            call_data['id'] = call_id
            call_data['started_at'] = datetime.utcnow()
            
            # Ensure all required fields are present with defaults
            if 'created_at' not in call_data:
                call_data['created_at'] = datetime.utcnow()
            if 'call_type' not in call_data:
                call_data['call_type'] = 'outbound'
            
            # Create call record object
            call_record = CallRecord(**call_data)
            
            # Store in Supabase
            if self.supabase_client and self.supabase_client.client:
                # Convert datetime objects to ISO strings for JSON serialization
                call_dict = call_record.model_dump()
                call_dict['started_at'] = call_dict['started_at'].isoformat() if call_dict['started_at'] else None
                call_dict['ended_at'] = call_dict['ended_at'].isoformat() if call_dict.get('ended_at') else None
                call_dict['created_at'] = call_dict['created_at'].isoformat() if call_dict.get('created_at') else None
                
                response = self.supabase_client.client.table("calls").insert(call_dict).execute()
                if response.data:
                    logger.info(f"Created call record {call_id}")
            
            return call_record
            
        except Exception as e:
            logger.error(f"Error creating call record: {e}")
            raise
    
    async def update_call_record(self, call_id: str, updates: Dict[str, Any]) -> Optional[CallRecord]:
        """Update a call record."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("calls").update(updates).eq("id", call_id).execute()
                if response.data:
                    # Get updated record
                    response = self.supabase_client.client.table("calls").select("*").eq("id", call_id).execute()
                    if response.data:
                        return CallRecord(**response.data[0])
            
            return None
            
        except Exception as e:
            logger.error(f"Error updating call record {call_id}: {e}")
            return None
    
    async def complete_call(self, call_id: str, outcome: CallOutcome, summary: Optional[str] = None, 
                          key_points: Optional[List[str]] = None, next_actions: Optional[List[str]] = None) -> bool:
        """Complete a call with outcome and summary."""
        try:
            updates = {
                'outcome': outcome.value,
                'ended_at': datetime.utcnow().isoformat(),
                'summary': summary,
                'key_points': key_points or [],
                'next_actions': next_actions or []
            }
            
            # Calculate duration
            call_record = await self.get_call_record(call_id)
            if call_record and call_record.started_at:
                duration = (datetime.utcnow() - call_record.started_at).total_seconds()
                updates['duration_seconds'] = int(duration)
            
            updated_record = await self.update_call_record(call_id, updates)
            if updated_record:
                logger.info(f"Completed call {call_id} with outcome {outcome.value}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error completing call {call_id}: {e}")
            return False
    
    async def get_call_record(self, call_id: str) -> Optional[CallRecord]:
        """Get a call record by ID."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("calls").select("*").eq("id", call_id).execute()
                if response.data:
                    return CallRecord(**response.data[0])
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting call record {call_id}: {e}")
            return None
    
    async def get_lead_call_history(self, lead_id: str, limit: int = 10) -> List[CallRecord]:
        """Get call history for a lead."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("calls").select("*").eq("lead_id", lead_id).order("started_at", desc=True).limit(limit).execute()
                
                call_records = []
                for record_data in response.data:
                    call_records.append(CallRecord(**record_data))
                
                return call_records
            
            return []
            
        except Exception as e:
            logger.error(f"Error getting call history for lead {lead_id}: {e}")
            return []
    
    # =============================================================================
    # CONVERSATION OPERATIONS
    # =============================================================================
    
    async def add_conversation_message(self, call_id: str, role: str, content: str, 
                                      confidence: Optional[float] = None, client_id: Optional[str] = None) -> ConversationMessage:
        """Add a conversation message to a call."""
        try:
            # Use only the columns that exist in the current table
            message_data = {
                'call_id': call_id,
                'role': role,
                'content': content,
                'timestamp': datetime.utcnow()
            }
            
            # Add confidence if provided
            if confidence is not None:
                message_data['confidence'] = confidence
            
            # Generate unique ID
            message_id = str(uuid4())
            message_data['id'] = message_id
            
            # Create message object with minimal fields
            message = ConversationMessage(
                id=message_id,
                conversation_id=call_id,  # Use call_id as conversation_id
                call_id=call_id,
                role=role,
                content=content,
                timestamp=message_data['timestamp'],
                confidence=confidence,
                client_id=client_id  # Add the missing client_id field
            )
            
            # Store in Supabase
            if self.supabase_client and self.supabase_client.client:
                # Only send the fields that exist in the database
                message_dict = {
                    'id': message_id,
                    'call_id': call_id,
                    'role': role,
                    'content': content,
                    'timestamp': message_data['timestamp'].isoformat() if message_data['timestamp'] else None
                }
                
                # Add confidence if provided
                if confidence is not None:
                    message_dict['confidence'] = confidence
                
                # Add client_id if provided
                if client_id:
                    message_dict['client_id'] = client_id
                
                response = self.supabase_client.client.table("conversation_messages").insert(message_dict).execute()
                if response.data:
                    logger.debug(f"Added conversation message {message_id} to call {call_id}")
            
            return message
            
        except Exception as e:
            logger.error(f"Error adding conversation message: {e}")
            raise
    
    async def get_call_conversation(self, call_id: str) -> List[ConversationMessage]:
        """Get all conversation messages for a call."""
        try:
            if self.supabase_client and self.supabase_client.client:
                response = self.supabase_client.client.table("conversation_messages").select("*").eq("call_id", call_id).order("timestamp", desc=False).execute()
                
                messages = []
                for message_data in response.data:
                    # Add missing fields that the model expects
                    if 'conversation_id' not in message_data:
                        message_data['conversation_id'] = call_id
                    if 'audio_url' not in message_data:
                        message_data['audio_url'] = None
                    if 'duration_seconds' not in message_data:
                        message_data['duration_seconds'] = None
                    if 'sentiment' not in message_data:
                        message_data['sentiment'] = None
                    if 'intent' not in message_data:
                        message_data['intent'] = None
                    if 'entities' not in message_data:
                        message_data['entities'] = []
                    
                    messages.append(ConversationMessage(**message_data))
                
                return messages
            
            return []
            
        except Exception as e:
            logger.error(f"Error getting conversation for call {call_id}: {e}")
            return []
    
    # =============================================================================
    # LEAD CONTEXT OPERATIONS
    # =============================================================================
    
    async def build_lead_context(self, lead_id: str, call_purpose: str, call_type: str = "outbound") -> LeadContext:
        """Build comprehensive lead context for agent interactions."""
        try:
            # Get lead information
            lead = await self.get_lead(lead_id)
            if not lead:
                raise ValueError(f"Lead {lead_id} not found")
            
            # Get previous calls
            previous_calls = await self.get_lead_call_history(lead_id, limit=5)
            
            # Get recent conversation history (from last call)
            conversation_history = []
            if previous_calls:
                last_call = previous_calls[0]  # Most recent call
                conversation_history = await self.get_call_conversation(last_call.id)
            
            # Build custom instructions based on lead data
            custom_instructions = self._build_custom_instructions(lead, previous_calls)
            
            # Create lead context
            context = LeadContext(
                lead=lead,
                call_purpose=call_purpose,
                call_type=call_type,
                previous_calls=previous_calls,
                conversation_history=conversation_history,
                custom_instructions=custom_instructions
            )
            
            return context
            
        except Exception as e:
            logger.error(f"Error building lead context for {lead_id}: {e}")
            raise
    
    def _build_custom_instructions(self, lead: Lead, previous_calls: List[CallRecord]) -> str:
        """Build custom instructions for the agent based on lead data."""
        instructions = []
        
        # Basic lead information
        instructions.append(f"You are calling {lead.name} at {lead.phone}.")
        
        if lead.company:
            instructions.append(f"They work at {lead.company}.")
        
        if lead.title:
            instructions.append(f"Their title is {lead.title}.")
        
        if lead.industry:
            instructions.append(f"They are in the {lead.industry} industry.")
        
        # Previous interaction context
        if previous_calls:
            last_call = previous_calls[0]
            instructions.append(f"Last called on {last_call.started_at.strftime('%Y-%m-%d')} with outcome: {last_call.outcome.value}.")
            
            if last_call.summary:
                instructions.append(f"Last call summary: {last_call.summary}")
        
        # Status-based instructions
        if lead.status == LeadStatus.NEW:
            instructions.append("This is a new lead. Introduce yourself and explain the purpose of your call.")
        elif lead.status == LeadStatus.FOLLOW_UP:
            instructions.append("This is a follow-up call. Reference the previous conversation and check on their interest.")
        elif lead.status == LeadStatus.INTERESTED:
            instructions.append("This lead has shown interest. Focus on qualifying their needs and next steps.")
        
        return " ".join(instructions)


# Global lead manager instance
lead_manager = LeadManager()

