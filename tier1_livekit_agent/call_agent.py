# agent.py
#
# This script defines the conversational agent worker. It waits for a job
# and, once placed in a room with a user, starts a conversation.
#
# TTS Configuration:
# - Currently using ElevenLabs TTS with Rachel voice (professional female)
# - Cartesia TTS commented out as backup option
# - Deepgram TTS with Aura 2 model commented out as backup option

from __future__ import annotations

import asyncio
import logging
import sys
import os
import json
import time
from typing import Any, Optional
from datetime import datetime

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from shared.config import config
from shared.database import lead_manager, session_manager, client_metrics_manager, audit_logs_manager
from shared.models.lead import LeadStatus, CallOutcome

# RAG Integration
from shared.rag.rag_manager import create_rag_manager

from livekit import rtc, api
from livekit.agents import (
    AgentSession,
    Agent,
    JobContext,
    function_tool,
    RunContext,
    get_job_context,
    cli,
    WorkerOptions,
    RoomInputOptions,
    RoomOutputOptions,
    UserStateChangedEvent,
    AgentStateChangedEvent,
    ChatContext,
    ChatMessage,
)
from livekit.plugins import (
    deepgram,
    openai,
    cartesia,
    silero,
    noise_cancellation,
    elevenlabs,
)
from livekit.plugins.turn_detector.multilingual import MultilingualModel

logger = logging.getLogger("outbound-caller-agent")
logger.setLevel(logging.INFO)


class OutboundCaller(Agent):
    def __init__(self, lead_context: Optional[dict] = None):
        # Initialize client context with defaults
        self._client_context = {
            "company_name": "Technology Company",  # Default fallback
            "client_name": "Unknown",
            "domain": "unknown",
            "custom_prompt": "Professional voice assistant",
            "agent_language": "en",
            "knowledge_summary": "Innovative technology solutions"
        }
        
        super().__init__(
            instructions=self._build_instructions(lead_context)
        )
        self.lead_context = lead_context
        self.call_id = None
        self.lead_id = None
        self.session_id = None
        self.client_id = None  # Add client_id attribute for database operations
        self.rag_manager = None  # RAG manager for knowledge base access
        
    async def initialize_rag(self):
        """Initialize RAG manager for this agent."""
        try:
            if self.client_id:
                # Add timeout to prevent RAG initialization from blocking
                import asyncio
                self.rag_manager = await asyncio.wait_for(
                    create_rag_manager(),
                    timeout=10.0  # 10 second timeout for RAG initialization
                )
                logger.info(f"✅ RAG manager initialized for client {self.client_id}")
                
                # Load client context after RAG initialization
                await self._load_client_context()
            else:
                logger.warning("⚠️ Cannot initialize RAG manager: client_id not set")
        except asyncio.TimeoutError:
            logger.warning("⚠️ RAG manager initialization timed out, continuing without RAG")
            self.rag_manager = None
        except Exception as e:
            logger.error(f"❌ Failed to initialize RAG manager: {e}")
            self.rag_manager = None
    
    async def _load_client_context(self):
        """Dynamically load client context from database and knowledge base."""
        try:
            if not self.client_id:
                logger.warning("⚠️ Cannot load client context: client_id not available")
                return
            
            # Import client manager
            from shared.database.client_manager import ClientManager
            client_mgr = ClientManager()
            await client_mgr.initialize()
            
            # Get client information
            client = await client_mgr.get_client(self.client_id)
            if client:
                self._client_context = {
                    "company_name": client.company_name,
                    "client_name": client.name,
                    "domain": client.domain,
                    "custom_prompt": client.custom_prompt,
                    "agent_language": client.agent_language
                }
                logger.info(f"✅ Loaded client context: {client.company_name}")
            else:
                logger.warning(f"⚠️ Client not found for ID: {self.client_id}")
                self._client_context = {}
            
            # Get client knowledge base summary (Tier 1)
            if self.rag_manager:
                knowledge_summary = await self.rag_manager.get_client_knowledge_summary(self.client_id)
                if knowledge_summary:
                    self._client_context["knowledge_summary"] = knowledge_summary
                    logger.info(f"✅ Loaded client knowledge summary ({len(knowledge_summary)} chars)")
                else:
                    logger.warning("⚠️ No knowledge summary found for client")
                    self._client_context["knowledge_summary"] = ""
            else:
                self._client_context["knowledge_summary"] = ""
            
            await client_mgr.close()
            
            # Update agent instructions with the new client context using the proper method
            if hasattr(self, 'lead_context'):
                new_instructions = self._build_instructions(self.lead_context)
                await self.update_instructions(new_instructions)
                logger.info(f"✅ Updated agent instructions with client context: {self._client_context['company_name']}")
                logger.info(f"🔍 DEBUG: New instructions preview: {new_instructions[:200]}...")
            else:
                logger.info(f"🔍 DEBUG: No lead_context available for instruction update")
            
        except Exception as e:
            logger.error(f"❌ Error loading client context: {e}")
            self._client_context = {
                "company_name": "Unknown Company",
                "client_name": "Unknown",
                "domain": "unknown",
                "custom_prompt": "Professional voice assistant",
                "agent_language": "en",
                "knowledge_summary": ""
            }
        
    async def on_user_turn_completed(
        self, turn_ctx: ChatContext, new_message: ChatMessage,
    ) -> None:
        """Inject RAG context before LLM generation for enhanced responses."""
        
        # Update last response time for performance monitoring
        self._last_response_time = time.time()
        
        logger.info(f"🔍 RAG Hook: on_user_turn_completed called")
        logger.info(f"🔍 RAG Hook: rag_manager exists: {self.rag_manager is not None}")
        logger.info(f"🔍 RAG Hook: client_id: {self.client_id}")
        
        if not self.rag_manager or not self.client_id:
            logger.warning(f"⚠️ RAG Hook: Missing rag_manager or client_id")
            return
        
        try:
            # Always inject client context first to ensure agent knows which company it represents
            if hasattr(self, '_client_context') and self._client_context.get('company_name'):
                client_context_msg = f"You are representing {self._client_context['company_name']}. Use this company's information in your responses."
                turn_ctx.add_message(role="system", content=[client_context_msg])
                logger.info(f"✅ RAG Hook: Injected client context: {self._client_context['company_name']}")
            else:
                logger.warning(f"⚠️ RAG Hook: No client context available")
            
            # Get RAG context for the user's query
            # Handle different message content formats
            if hasattr(new_message, 'text_content'):
                query = new_message.text_content  # It's a property, not a method
            elif hasattr(new_message, 'content') and isinstance(new_message.content, list):
                query = ' '.join(new_message.content)
            elif hasattr(new_message, 'content'):
                query = str(new_message.content)
            else:
                query = "Unknown query"
            
            logger.info(f"🔍 RAG Hook: Query extracted: '{query[:50]}...'")
            
            # Check if this is a call end request
            if any(phrase in query.lower() for phrase in ['end call', 'hang up', 'goodbye', 'bye', 'end the call', 'finish call']):
                logger.info(f"🔍 RAG Hook: Call end request detected: '{query}'")
                # Add a message to end the call gracefully
                turn_ctx.add_message(
                    role="assistant",
                    content=["Thank you for your time. I'll end the call now. Have a great day!"]
                )
                # Call the simple end call method
                await self.simple_end_call()
                return
            
            try:
                # Add timeout to prevent RAG from blocking the conversation
                import asyncio
                logger.info(f"🔍 RAG Hook: Calling get_rag_context with client_id: {self.client_id}, query: '{query[:50]}...'")
                
                # Reduced timeout for better performance
                rag_result = await asyncio.wait_for(
                    self.rag_manager.get_rag_context(
                        client_id=self.client_id,
                        query=query,
                        limit=3
                    ),
                    timeout=2.0  # Reduced from 5.0 to 2.0 seconds for faster response
                )
                logger.info(f"🔍 RAG Hook: RAG result received: {rag_result}")
                
            except asyncio.TimeoutError:
                logger.warning(f"⚠️ RAG Hook: RAG query timed out after 2 seconds, continuing without RAG")
                # Add a simple fallback response to prevent hanging
                turn_ctx.add_message(
                    role="system",
                    content=["Note: RAG query timed out, responding with general knowledge"]
                )
                return
            except Exception as e:
                logger.error(f"❌ RAG Hook: Error calling get_rag_context: {e}")
                # Add a simple fallback response to prevent hanging
                turn_ctx.add_message(
                    role="system",
                    content=["Note: RAG system encountered an error, responding with general knowledge"]
                )
                return
            
            # Validate RAG result structure
            if not isinstance(rag_result, dict):
                logger.error(f"❌ RAG Hook: RAG result is not a dictionary: {type(rag_result)}")
                return
            
            if not rag_result.get("success"):
                logger.warning(f"⚠️ RAG Hook: RAG query was not successful: {rag_result}")
                return
            
            if not rag_result.get("context"):
                logger.info(f"ℹ️ RAG Hook: No context found in RAG result")
                return
            
            if rag_result["success"] and rag_result["context"]:
                try:
                    # Inject context into chat context for LLM using proper method
                    context_message = f"Company knowledge base context: {rag_result['context']}"
                    turn_ctx.add_message(
                        role="system",
                        content=[context_message]
                    )
                    
                    # Note: update_chat_ctx is not a standard LiveKit method
                    # The context is already added to turn_ctx, which will be processed by LiveKit
                    logger.info(f"✅ RAG context added to turn_ctx")
                    
                    logger.info(f"✅ RAG context injected: {rag_result['context_count']} sources")
                    logger.info(f"📋 Context sources: {', '.join(rag_result['context_used'])}")
                    logger.info(f"📝 Context message length: {len(context_message)} characters")
                    
                except Exception as context_error:
                    logger.error(f"❌ RAG Hook: Error injecting context: {context_error}")
                    logger.error(f"❌ RAG Hook: Context injection error type: {type(context_error)}")
                    # Continue without context injection - don't break the conversation
                
            else:
                logger.info(f"ℹ️ No relevant RAG context found for query: '{query[:50]}...'")
                logger.info(f"🔍 RAG result: {rag_result}")
                
        except Exception as e:
            logger.error(f"⚠️ RAG context injection failed: {e}")
            logger.error(f"⚠️ RAG Hook: Exception type: {type(e)}")
            logger.error(f"⚠️ RAG Hook: Exception details: {str(e)}")
            # Continue without RAG context - don't break the conversation
        
    async def cleanup_rag(self):
        """Cleanup RAG manager."""
        if self.rag_manager:
            try:
                await self.rag_manager.close()
                logger.info("✅ RAG manager cleaned up")
            except Exception as e:
                logger.error(f"❌ Error cleaning up RAG manager: {e}")
    
    async def simple_end_call(self):
        """Simple method to end call from RAG hook."""
        logger.info("🔍 Simple call ending requested from RAG hook")
        # This will be handled by the LiveKit framework when the user disconnects
        # For now, just log the request
        return



    def _build_instructions(self, lead_context: Optional[dict]) -> str:
        """Build agent instructions based on lead context."""
        # Get current client context values
        company_name = self._client_context.get('company_name', 'Technology Company')
        knowledge_summary = self._client_context.get('knowledge_summary', 'Innovative technology solutions')
        custom_prompt = self._client_context.get('custom_prompt', 'Professional voice assistant')
        
        base_instructions = f"""
        You are a professional voice assistant for outbound sales calls.
        Your interface is voice. You will be polite, professional, and engaging.
        
        COMPANY INFORMATION:
        - Company Name: {company_name}
        - Company Description: {knowledge_summary}
        
        IMPORTANT: 
        - Introduce yourself as calling from {company_name}
        - Be helpful and professional
        - You have access to company knowledge base through context injection
        - Keep responses concise and natural for voice conversation
        """
        
        if lead_context:
            lead = lead_context.get('lead', {})
            custom_instructions = lead_context.get('custom_instructions', '')
            
            # Debug: Log what's in lead context to understand company name confusion
            logger.info(f"🔍 DEBUG: Lead context loaded - Lead company: {lead.get('company', 'Unknown')}, Client company: {self._client_context.get('company_name', 'Unknown')}")
            
            personalized_instructions = f"""
            {base_instructions}
            
            LEAD INFORMATION:
            - Name: {lead.get('name', 'Unknown')}
            - Company: {lead.get('company', 'Unknown')}
            - Title: {lead.get('title', 'Unknown')}
            
            IMPORTANT: 
            - Use the lead's name naturally in conversation
            - You are calling FROM {company_name}, not from the lead's company
            - The lead works at {lead.get('company', 'Unknown')} - this is THEIR company
            - Be professional and helpful
            """
            return personalized_instructions
        
        return base_instructions

    @function_tool()
    async def end_call(self, ctx: RunContext):
        """Called when the user wants to end the call."""
        logger.info("User wants to end the call")
        
        # Let the agent finish speaking before hanging up
        await ctx.wait_for_playout()

        # Complete the call in database
        if self.call_id:
            try:
                await lead_manager.complete_call(
                    call_id=self.call_id,
                    outcome=CallOutcome.SUCCESSFUL,
                    summary="Call completed successfully",
                    key_points=["Call ended naturally"],
                    next_actions=["Follow up as needed"]
                )
                logger.info(f"Call {self.call_id} completed in database")
                
                # Log call completion in audit logs
                try:
                    await audit_logs_manager.log_call_completed(
                        client_id=self.client_id,
                        call_id=self.call_id,
                        outcome="successful",
                        summary="Call completed successfully",
                        key_points=["Call ended naturally"]
                    )
                    logger.info(f"✅ Audit log: Call completion logged")
                except Exception as e:
                    logger.error(f"❌ Error logging call completion to audit: {e}")
                
                # Track call completion metrics
                if self.client_id:
                    try:
                        await client_metrics_manager.track_call_completion(
                            client_id=self.client_id,
                            call_id=self.call_id,
                            outcome=CallOutcome.SUCCESSFUL,
                            lead_id=self.lead_id
                        )
                        logger.info(f"✅ Tracked call completion metrics for client {self.client_id}")
                    except Exception as e:
                        logger.error(f"❌ Error tracking call completion metrics: {e}")
            except Exception as e:
                logger.error(f"Error completing call in database: {e}")
        
        # End the session
        if self.session_id:
            try:
                await session_manager.end_session(self.session_id)
                logger.info(f"Ended session {self.session_id}")
                
                # Log session ending in audit logs
                try:
                    await audit_logs_manager.log_session_ended(
                        client_id=self.client_id,
                        session_id=self.session_id,
                        session_data={
                            "state": "completed",
                            "ended_at": datetime.utcnow().isoformat()
                        }
                    )
                    logger.info(f"✅ Audit log: Session ending logged")
                except Exception as e:
                    logger.error(f"❌ Error logging session ending to audit: {e}")
                    
            except Exception as e:
                logger.error(f"Error ending session: {e}")

        # Hang up the call by deleting the room (only in real LiveKit environment)
        try:
            job_ctx = get_job_context()
            if job_ctx and hasattr(job_ctx, 'api') and job_ctx.api:
                await job_ctx.api.room.delete_room(
                    api.DeleteRoomRequest(room=job_ctx.room.name)
                )
                logger.info(f"Room {job_ctx.room.name} deleted successfully")
        except Exception as e:
            logger.info(f"Note: Could not delete room (this is normal in console mode): {e}")
            logger.info("Call ended successfully in console mode")

    @function_tool()
    async def update_lead_status(self, ctx: RunContext, status: str, notes: str = ""):
        """Update the lead status and add notes."""
        if not self.lead_id:
            return "No lead ID available"
        
        try:
            # Map status string to enum
            status_enum = LeadStatus(status.lower())
            
            success = await lead_manager.update_lead_status(
                lead_id=self.lead_id,
                status=status_enum,
                notes=notes
            )
            
            if success:
                logger.info(f"Updated lead {self.lead_id} status to {status}")
                
                # Track lead status change metrics
                if self.client_id:
                    try:
                        await client_metrics_manager.track_lead_status_change(
                            client_id=self.client_id,
                            lead_id=self.lead_id,
                            old_status="unknown",  # We don't have the old status, so use "unknown"
                            new_status=status,
                            notes=notes
                        )
                        logger.info(f"✅ Tracked lead status change metrics for client {self.client_id}")
                    except Exception as e:
                        logger.error(f"❌ Error tracking lead status change metrics: {e}")
                
                return f"Successfully updated lead status to {status}"
            else:
                return f"Failed to update lead status to {status}"
                
        except Exception as e:
            logger.error(f"Error updating lead status: {e}")
            return f"Error updating lead status: {str(e)}"

    @function_tool()
    async def log_conversation_summary(self, ctx: RunContext, summary: str, key_points: list[str] = None, next_actions: list[str] = None):
        """Log a conversation summary and key points.
        
        Args:
            summary: A summary of the conversation
            key_points: List of key points from the conversation
            next_actions: List of next actions to take
        """
        if not self.call_id:
            return "No call ID available"
        
        try:
            success = await lead_manager.complete_call(
                call_id=self.call_id,
                outcome=CallOutcome.SUCCESSFUL,
                summary=summary,
                key_points=key_points or [],
                next_actions=next_actions or []
            )
            
            if success:
                logger.info(f"Logged conversation summary for call {self.call_id}")
                return "Successfully logged conversation summary"
            else:
                return "Failed to log conversation summary"
                
        except Exception as e:
            logger.error(f"Error logging conversation summary: {e}")
            return f"Error logging summary: {str(e)}"

    async def on_message(self, ctx: RunContext, message: str, confidence: float = None):
        """Log user messages to database."""
        logger.info(f"🔍 DEBUG: on_message called with message: '{message[:50]}...' (confidence: {confidence})")
        if self.call_id:
            try:
                await lead_manager.add_conversation_message(
                    call_id=self.call_id,
                    role="user",
                    content=message,
                    confidence=confidence,
                    client_id=self.client_id
                )
                logger.info(f"✅ DEBUG: Successfully logged user message to database")
            except Exception as e:
                logger.error(f"❌ DEBUG: Error logging user message: {e}")
        else:
            logger.warning(f"⚠️ DEBUG: No call_id available for user message logging")

    async def on_assistant_message(self, ctx: RunContext, message: str):
        """Log assistant messages to database."""
        logger.info(f"🔍 DEBUG: on_assistant_message called with message: '{message[:50]}...'")
        if self.call_id:
            try:
                await lead_manager.add_conversation_message(
                    call_id=self.call_id,
                    role="assistant",
                    content=message,
                    client_id=self.client_id
                )
                logger.info(f"✅ DEBUG: Successfully logged assistant message to database")
            except Exception as e:
                logger.error(f"❌ DEBUG: Error logging assistant message: {e}")
        else:
            logger.warning(f"⚠️ DEBUG: No call_id available for assistant message logging")

    async def log_message_manually(self, role: str, content: str, confidence: float = None):
        """Manually log a message to the database."""
        logger.info(f"🔍 DEBUG: log_message_manually called - role: {role}, content: '{content[:50]}...', confidence: {confidence}")
        if self.call_id:
            try:
                await lead_manager.add_conversation_message(
                    call_id=self.call_id,
                    role=role,
                    content=content,
                    confidence=confidence,
                    client_id=self.client_id
                )
                logger.info(f"✅ DEBUG: Successfully manually logged {role} message to database")
                
                # Track conversation message metrics
                if self.client_id:
                    try:
                        await client_metrics_manager.track_conversation_message(
                            client_id=self.client_id,
                            call_id=self.call_id,
                            message_count=1,
                            role=role
                        )
                        logger.info(f"✅ Tracked conversation message metrics for client {self.client_id}")
                    except Exception as e:
                        logger.error(f"❌ Error tracking conversation message metrics: {e}")
            except Exception as e:
                logger.error(f"❌ DEBUG: Error manually logging {role} message: {e}")
                import traceback
                traceback.print_exc()
        else:
            logger.warning(f"⚠️ DEBUG: No call_id available for manual message logging")

    async def on_conversation_item_added(self, item: dict):
        """Called when a conversation item is added (transcription or agent response)."""
        logger.info(f"🔍 DEBUG: on_conversation_item_added called with item: {item}")
        try:
            if not self.call_id:
                logger.warning(f"⚠️ DEBUG: No call_id available for conversation item logging")
                return
                
            # Extract message details
            role = item.get('role', 'unknown')
            content = item.get('content', '')
            timestamp = item.get('timestamp')
            
            logger.info(f"🔍 DEBUG: Extracted - role: {role}, content: '{content[:50]}...', timestamp: {timestamp}")
            
            # Log to database
            await lead_manager.add_conversation_message(
                call_id=self.call_id,
                role=role,
                content=content,
                client_id=self.client_id
            )
            
            logger.info(f"✅ DEBUG: Successfully auto-logged {role} message to database")
            
        except Exception as e:
            logger.error(f"❌ DEBUG: Error in conversation item handler: {e}")
            import traceback
            traceback.print_exc()

    async def on_user_speech_committed(self, ctx: RunContext, text: str):
        """Called when user speech is committed (final transcription)."""
        logger.info(f"🔍 DEBUG: on_user_speech_committed called with text: '{text[:50]}...'")
        if self.call_id:
            try:
                await lead_manager.add_conversation_message(
                    call_id=self.call_id,
                    role="user",
                    content=text,
                    client_id=self.client_id
                )
                logger.info(f"✅ DEBUG: Successfully logged user speech to database")
            except Exception as e:
                logger.error(f"❌ DEBUG: Error logging user speech: {e}")
        else:
            logger.warning(f"⚠️ DEBUG: No call_id available for user speech logging")

    async def on_agent_stopped_speaking(self, ctx: RunContext, text: str):
        """Called when agent stops speaking (final response)."""
        logger.info(f"🔍 DEBUG: on_agent_stopped_speaking called with text: '{text[:50]}...'")
        if self.call_id:
            try:
                await lead_manager.add_conversation_message(
                    call_id=self.call_id,
                    role="assistant",
                    content=text,
                    client_id=self.client_id
                )
                logger.info(f"✅ DEBUG: Successfully logged agent speech to database")
            except Exception as e:
                logger.error(f"❌ DEBUG: Error logging agent speech: {e}")
        else:
            logger.warning(f"⚠️ DEBUG: No call_id available for agent speech logging")

    async def transcription_node(self, text, model_settings):
        """Handle real-time transcription with timing information."""
        logger.info(f"🔍 DEBUG: transcription_node called with model_settings: {model_settings}")
        try:
            async for chunk in text:
                # Log transcription chunks as they come in
                if hasattr(chunk, 'start_time') and hasattr(chunk, 'end_time'):
                    # TimedString with timing info
                    logger.info(f"🔍 DEBUG: Transcription timing: '{chunk}' ({chunk.start_time}s - {chunk.end_time}s)")
                else:
                    # Regular string
                    logger.info(f"🔍 DEBUG: Transcription: '{chunk}'")
                
                yield chunk
                
        except Exception as e:
            logger.error(f"❌ DEBUG: Error in transcription node: {e}")
            import traceback
            traceback.print_exc()
            yield text


async def entrypoint(ctx: JobContext):
    logger.info(f"Agent starting job for room {ctx.room.name}")
    
    # Initialize database
    try:
        await lead_manager.initialize()
        await session_manager.initialize()
        await client_metrics_manager.initialize()
        await audit_logs_manager.initialize()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        return
    
    await ctx.connect()
    logger.info(f"Agent connected to room {ctx.room.name}")

    # Extract lead context from room metadata
    lead_context = None
    lead_id = None
    call_purpose = "Initial contact"
    
    if ctx.room.metadata:
        try:
            metadata = json.loads(ctx.room.metadata)
            lead_id = metadata.get('lead_id')
            call_purpose = metadata.get('call_purpose', 'Initial contact')
            
            if lead_id:
                # Build lead context
                lead_context = await lead_manager.build_lead_context(
                    lead_id=lead_id,
                    call_purpose=call_purpose,
                    call_type="outbound"
                )
                logger.info(f"Built lead context for lead {lead_id}")
        except Exception as e:
            logger.error(f"Error parsing room metadata: {e}")

    # Create call record
    call_id = None
    session_id = None  # Initialize session_id to avoid UnboundLocalError
    if lead_id:
        try:
            # Get the lead to extract client_id
            lead = await lead_manager.get_lead(lead_id)
            if not lead:
                logger.error(f"Lead {lead_id} not found")
                return
            
            call_data = {
                "lead_id": lead_id,
                "room_name": ctx.room.name,
                "purpose": call_purpose,
                "outcome": CallOutcome.SUCCESSFUL,  # Will be updated when call completes
                "agent_name": "outbound-caller",
                "client_id": lead.client_id  # Add the missing client_id
            }
            
            call_record = await lead_manager.create_call_record(call_data)
            call_id = call_record.id
            logger.info(f"Created call record {call_id}")
            
            # Log call creation in audit logs
            try:
                await audit_logs_manager.log_call_created(
                    client_id=lead.client_id,
                    call_id=call_id,
                    call_data=call_data
                )
                logger.info(f"✅ Audit log: Call creation logged")
            except Exception as e:
                logger.error(f"❌ Error logging call creation to audit: {e}")
            
            # Create session record
            try:
                session_record = await session_manager.create_session(
                    tier="tier1",
                    client_id=lead.client_id,  # Add the missing client_id
                    lead_id=lead_id,  # Add lead_id to session
                    call_id=call_id,  # Add call_id to session
                    agent_name="outbound-caller",
                    room_name=ctx.room.name,
                    conversation_id=call_id,
                    metadata={
                        "lead_id": lead_id,
                        "call_purpose": call_purpose,
                        "call_type": "outbound"
                    }
                )
                session_id = session_record.session_id
                logger.info(f"Created session record {session_id}")
                
                # Log session creation in audit logs
                try:
                    await audit_logs_manager.log_session_created(
                        client_id=lead.client_id,
                        session_id=session_id,
                        session_data={
                            "tier": "tier1",
                            "lead_id": lead_id,
                            "call_id": call_id,
                            "agent_name": "outbound-caller",
                            "room_name": ctx.room.name
                        }
                    )
                    logger.info(f"✅ Audit log: Session creation logged")
                except Exception as e:
                    logger.error(f"❌ Error logging session creation to audit: {e}")
                    
            except Exception as e:
                logger.error(f"Error creating session record: {e}")
                session_id = None
        except Exception as e:
            logger.error(f"Error creating call record: {e}")

    # FIX: Wait for the SIP participant to join before starting the agent session
    try:
        logger.info("Waiting for a participant to join...")
        participant = await asyncio.wait_for(ctx.wait_for_participant(), timeout=30)
        logger.info(f"Participant '{participant.identity}' has joined the room.")
        
        # Now that we've confirmed the lead joined the call, update their status to "contacted"
        logger.info(f"🔍 DEBUG: About to update lead status. lead_id: {lead_id}, type: {type(lead_id)}")
        if lead_id:
            try:
                logger.info(f"🔍 DEBUG: Calling lead_manager.update_lead_status with lead_id: {lead_id}")
                # Get current lead data for audit logging
                current_lead = await lead_manager.get_lead(lead_id)
                old_status = current_lead.status if current_lead else "unknown"
                
                await lead_manager.update_lead_status(
                    lead_id=lead_id,
                    status=LeadStatus.CONTACTED,
                    notes=f"Lead joined call in room {ctx.room.name}"
                )
                logger.info(f"✅ Updated lead {lead_id} status to contacted - they joined the call")
                
                # Log lead status change in audit logs
                try:
                    await audit_logs_manager.log_lead_status_change(
                        client_id=lead.client_id,
                        lead_id=lead_id,
                        old_status=old_status,
                        new_status="contacted",
                        notes=f"Lead joined call in room {ctx.room.name}"
                    )
                    logger.info(f"✅ Audit log: Lead status change logged")
                except Exception as e:
                    logger.error(f"❌ Error logging lead status change to audit: {e}")
            except Exception as e:
                logger.error(f"❌ Error updating lead status: {e}")
                import traceback
                traceback.print_exc()
        else:
            logger.warning(f"⚠️ DEBUG: lead_id is None or falsy, cannot update lead status")
    except asyncio.TimeoutError:
        logger.error("Timed out waiting for a participant to join. Shutting down.")
        # Don't update lead status since they never joined
        await ctx.api.room.delete_room(api.DeleteRoomRequest(room=ctx.room.name))
        return

    # Set up audio recording using LiveKit Egress with GCP storage
    logger.info(f"🎙️ Setting up audio recording for room: {ctx.room.name}")
    
    # GCP Storage Configuration
    gcp_bucket = os.getenv("GCP_BUCKET_NAME")
    gcp_credentials_file = os.getenv("GCP_CREDENTIALS_FILE", "gcp-credentials.json")
    
    if gcp_bucket and os.path.exists(gcp_credentials_file):
        try:
            # Read GCS credentials file
            with open(gcp_credentials_file, "r") as f:
                credentials = f.read()
            
            # Create file output for GCP storage
            filepath = f"recordings/{ctx.room.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp4"
            file_output = api.EncodedFileOutput(
                file_type=api.EncodedFileType.MP4,  # MP4 format for better compatibility
                filepath=filepath,
                gcp=api.GCPUpload(
                    credentials=credentials,
                    bucket=gcp_bucket,
                )
            )
            
            logger.info(f"✅ Configured GCP storage: {gcp_bucket}")
            logger.info(f"✅ Recording will be saved to: gs://{gcp_bucket}/{filepath}")
            
            # Start recording using LiveKit API
            try:
                logger.info(f"🔧 Creating LiveKit API instance...")
                lkapi = api.LiveKitAPI()
                logger.info(f"🔧 LiveKit API instance created successfully")
                
                # Create recording request using the correct API structure
                recording_req = api.RoomCompositeEgressRequest(
                    room_name=ctx.room.name,
                    audio_only=True,
                    file_outputs=[file_output],  # Use only file_outputs as per LiveKit docs
                )
                
                logger.info(f"🔧 Created recording request:")
                logger.info(f"   Room: {recording_req.room_name}")
                logger.info(f"   Audio only: {recording_req.audio_only}")
                logger.info(f"   File outputs count: {len(recording_req.file_outputs) if recording_req.file_outputs else 0}")
                logger.info(f"   GCP Bucket: {gcp_bucket}")
                logger.info(f"   File path: {filepath}")
                
                logger.info(f"🔧 Starting room composite egress...")
                recording_response = await lkapi.egress.start_room_composite_egress(recording_req)
                logger.info(f"✅ Audio recording started successfully. Egress ID: {recording_response.egress_id}")
                
                # Store egress ID for cleanup
                egress_id = recording_response.egress_id
                
                # Add cleanup callback to stop recording when session ends
                async def stop_recording():
                    """Stop the audio recording when session ends."""
                    try:
                        await lkapi.egress.stop_egress(api.StopEgressRequest(egress_id=egress_id))
                        logger.info(f"✅ Audio recording stopped successfully. Egress ID: {egress_id}")
                    except Exception as e:
                        logger.warning(f"⚠️ Could not stop recording (may have already ended): {e}")
                    finally:
                        await lkapi.aclose()
                
                # Register recording cleanup callback
                ctx.add_shutdown_callback(stop_recording)
                
            except Exception as e:
                logger.error(f"❌ Failed to start audio recording: {e}")
                logger.info("🔄 Continuing without audio recording...")
                logger.info("💡 Note: Audio recording requires LiveKit Egress service to be enabled")
                # Continue without recording if it fails
        except Exception as e:
            logger.error(f"❌ Error setting up GCP storage: {e}")
            logger.info("🔄 Continuing without audio recording...")
    else:
        logger.warning("⚠️ GCP storage not configured. Skipping audio recording.")
        logger.info("💡 Set GCP_BUCKET_NAME and ensure gcp-credentials.json exists for recording")

    # Now that a participant is present, we can safely start the session
    session = AgentSession(
        stt=deepgram.STT(model="nova-2", language="multi"),
        llm=openai.LLM(model=config.OPENAI_MODEL, timeout=30),  # Add 30 second timeout to prevent hanging
        # TTS Configuration - Currently using ElevenLabs
        tts=elevenlabs.TTS(
            api_key=os.getenv("ELEVENLABS_TTS_API_KEY"),
            voice_id="21m00Tcm4TlvDq8ikWAM",  # Rachel - Professional female voice
            model="eleven_monolingual_v1"   # High quality, low latency model
        ),
        
        # Alternative TTS options (commented out):
        # Cartesia TTS (commented out)
        # tts=cartesia.TTS(model="sonic-english", voice="f786b574-daa5-4673-aa0c-cbe3e8534c02"),
        
        # Deepgram TTS with Aura 2 model (commented out)
        # tts=deepgram.TTS(model="aura-2-thalia-en"),
        
        vad=silero.VAD.load(),
        turn_detection=MultilingualModel(),
        use_tts_aligned_transcript=True,  # Enable TTS-aligned transcription for better sync
        # Optimize for faster response times
        allow_interruptions=True,  # Allow user to interrupt agent
        min_interruption_duration=0.2,  # Very low interruption threshold
        min_endpointing_delay=0.2,  # Very low endpointing delay
        max_endpointing_delay=2.0,  # Reduced max endpointing delay
        preemptive_generation=True,      # Enable preemptive generation for reduced latency
    )

    # Create agent with lead context
    agent = OutboundCaller(lead_context=lead_context.model_dump() if lead_context else None)
    agent.call_id = call_id
    agent.lead_id = lead_id
    agent.session_id = session_id
    agent.client_id = lead.client_id if lead else None  # Add client_id for database operations

    # Initialize RAG manager for the agent
    await agent.initialize_rag()

    # Start the agent session with transcription enabled
    await session.start(
        agent=agent,
        room=ctx.room,
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVCTelephony(),
        ),
        room_output_options=RoomOutputOptions(
            transcription_enabled=True,  # Enable transcription output
            sync_transcription=True,     # Sync transcription with speech
        ),
    )
    
    # Note: RAG hook is implemented as an overridden method in the OutboundCaller class
    # The on_user_turn_completed method will be called automatically by LiveKit
    
    # Configure for immediate response
    logger.info("⚡ Configuring agent for immediate response...")
    
    # Add performance monitoring and fallback
    async def monitor_agent_performance():
        """Monitor agent performance and provide fallback responses if needed."""
        import asyncio
        while True:
            await asyncio.sleep(5)  # Check every 5 seconds
            if hasattr(agent, '_last_response_time'):
                time_since_response = time.time() - agent._last_response_time
                if time_since_response > 15:  # If no response for 15 seconds
                    logger.warning(f"⚠️ Agent has been thinking for {time_since_response:.1f} seconds, this may indicate a hang")
    
    # Start performance monitoring in background
    asyncio.create_task(monitor_agent_performance())
    
    # Add shutdown callback to save session history and cleanup RAG
    async def save_session_history():
        """Save session history to database when session ends."""
        try:
            # Cleanup RAG manager first
            await agent.cleanup_rag()
            
            if session.history and call_id:
                logger.info(f"🔍 DEBUG: Saving session history for call {call_id}")
                history_dict = session.history.to_dict()
                logger.info(f"🔍 DEBUG: Session history: {history_dict}")
                
                # Log each conversation item from history
                for item in history_dict.get('items', []):
                    role = item.get('role', 'unknown')
                    content = item.get('content', '')
                    timestamp = item.get('timestamp')
                    
                    # Handle content that might be a list
                    if isinstance(content, list):
                        content = ' '.join(content) if content else ''
                    elif not isinstance(content, str):
                        content = str(content) if content else ''
                    
                    if content and role in ['user', 'assistant']:
                        try:
                            # Add conversation message to database
                            message_response = await lead_manager.add_conversation_message(
                                call_id=call_id,
                                role=role,
                                content=content,
                                client_id=agent.client_id  # Use agent.client_id instead of lead.client_id
                            )
                            logger.info(f"✅ DEBUG: Saved history item - {role}: {content[:50]}...")
                            
                            # Log conversation message in audit logs
                            if message_response and hasattr(message_response, 'id'):
                                try:
                                    await audit_logs_manager.log_conversation_message(
                                        client_id=agent.client_id,
                                        message_id=message_response.id,
                                        call_id=call_id,
                                        role=role,
                                        content=content
                                    )
                                    logger.info(f"✅ Audit log: Conversation message logged")
                                except Exception as e:
                                    logger.error(f"❌ Error logging conversation message to audit: {e}")
                        except Exception as e:
                            logger.error(f"❌ DEBUG: Failed to save history item: {e}")
                            logger.error(f"❌ DEBUG: Content type: {type(content)}, Content: {content}")
                
                logger.info(f"✅ DEBUG: Successfully saved session history to database")
        except Exception as e:
            logger.error(f"❌ DEBUG: Error saving session history: {e}")
            import traceback
            traceback.print_exc()
    
    # Register shutdown callback
    ctx.add_shutdown_callback(save_session_history)
    
    # Add event listeners for session state changes
    @session.on("user_state_changed")
    def on_user_state_changed(ev: UserStateChangedEvent):
        logger.info(f"🔍 DEBUG: User state changed: {ev.new_state}")
    
    @session.on("agent_state_changed")
    def on_agent_state_changed(ev: AgentStateChangedEvent):
        logger.info(f"🔍 DEBUG: Agent state changed: {ev.new_state}")
    
    # Add an initial greeting from the agent
    logger.info("Agent session started. Generating initial greeting.")
    
    # Log initial greeting manually (fallback since transcription events might not work)
    if call_id:
        try:
            initial_greeting = "Hello! Thank you for your time. I'm calling on behalf of our company to discuss how we can help your business. How are you doing today?"
            await agent.log_message_manually("assistant", initial_greeting)
            logger.info("✅ Logged initial greeting manually")
        except Exception as e:
            logger.error(f"Error logging initial greeting: {e}")
    
    await session.generate_reply(instructions="Greet the user and offer your assistance.")


if __name__ == "__main__":
    # Check for required environment variables for the agent
    if not (os.environ.get("LIVEKIT_URL") and
            os.environ.get("LIVEKIT_API_KEY") and
            os.environ.get("LIVEKIT_API_SECRET")):
        print("⚠️ Missing required LiveKit environment variables.")
    else:
        # Run the agent worker
        cli.run_app(
            WorkerOptions(
                entrypoint_fnc=entrypoint,
                agent_name="outbound-caller", initialize_process_timeout=180.0
            )
        )


