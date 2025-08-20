# agent.py
#
# This script defines the conversational agent worker. It waits for a job
# and, once placed in a room with a user, starts a conversation.

from __future__ import annotations

import asyncio
import logging
import sys
import os
import json
from typing import Any, Optional
from datetime import datetime

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from shared.config import config
from shared.database import lead_manager
from shared.models.lead import LeadStatus, CallOutcome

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
)
from livekit.plugins import (
    deepgram,
    openai,
    cartesia,
    silero,
    noise_cancellation,
)
from livekit.plugins.turn_detector.multilingual import MultilingualModel

logger = logging.getLogger("outbound-caller-agent")
logger.setLevel(logging.INFO)


class OutboundCaller(Agent):
    def __init__(self, lead_context: Optional[dict] = None):
        super().__init__(
            instructions=self._build_instructions(lead_context)
        )
        self.lead_context = lead_context
        self.call_id = None
        self.lead_id = None
        
    def _build_instructions(self, lead_context: Optional[dict]) -> str:
        """Build agent instructions based on lead context."""
        base_instructions = """
        You are a professional voice assistant for outbound sales calls. 
        Your interface is voice. You will be polite, professional, and engaging.
        Allow the user to end the conversation naturally.
        """
        
        if lead_context:
            lead = lead_context.get('lead', {})
            custom_instructions = lead_context.get('custom_instructions', '')
            
            personalized_instructions = f"""
            {base_instructions}
            
            LEAD INFORMATION:
            - Name: {lead.get('name', 'Unknown')}
            - Company: {lead.get('company', 'Unknown')}
            - Title: {lead.get('title', 'Unknown')}
            - Industry: {lead.get('industry', 'Unknown')}
            - Status: {lead.get('status', 'new')}
            
            CUSTOM INSTRUCTIONS:
            {custom_instructions}
            
            IMPORTANT: Use the lead's name naturally in conversation and reference their company/role when appropriate.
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
            except Exception as e:
                logger.error(f"Error completing call in database: {e}")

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
        if self.call_id:
            try:
                await lead_manager.add_conversation_message(
                    call_id=self.call_id,
                    role="user",
                    content=message,
                    confidence=confidence
                )
            except Exception as e:
                logger.error(f"Error logging user message: {e}")

    async def on_assistant_message(self, ctx: RunContext, message: str):
        """Log assistant messages to database."""
        if self.call_id:
            try:
                await lead_manager.add_conversation_message(
                    call_id=self.call_id,
                    role="assistant",
                    content=message
                )
            except Exception as e:
                logger.error(f"Error logging assistant message: {e}")


async def entrypoint(ctx: JobContext):
    logger.info(f"Agent starting job for room {ctx.room.name}")
    
    # Initialize database
    try:
        await lead_manager.initialize()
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
    if lead_id:
        try:
            call_data = {
                "lead_id": lead_id,
                "room_name": ctx.room.name,
                "purpose": call_purpose,
                "outcome": CallOutcome.SUCCESSFUL,  # Will be updated when call completes
                "agent_name": "outbound-caller"
            }
            
            call_record = await lead_manager.create_call_record(call_data)
            call_id = call_record.id
            logger.info(f"Created call record {call_id}")
        except Exception as e:
            logger.error(f"Error creating call record: {e}")

    # FIX: Wait for the SIP participant to join before starting the agent session
    try:
        logger.info("Waiting for a participant to join...")
        participant = await asyncio.wait_for(ctx.wait_for_participant(), timeout=30)
        logger.info(f"Participant '{participant.identity}' has joined the room.")
    except asyncio.TimeoutError:
        logger.error("Timed out waiting for a participant to join. Shutting down.")
        await ctx.api.room.delete_room(api.DeleteRoomRequest(room=ctx.room.name))
        return

    # Now that a participant is present, we can safely start the session
    session = AgentSession(
        stt=deepgram.STT(model="nova-2", language="multi"),
        llm=openai.LLM(model=config.OPENAI_MODEL),
        tts=cartesia.TTS(model="sonic-english", voice="f786b574-daa5-4673-aa0c-cbe3e8534c02"),
        vad=silero.VAD.load(),
        turn_detection=MultilingualModel(),
    )

    # Create agent with lead context
    agent = OutboundCaller(lead_context=lead_context.model_dump() if lead_context else None)
    agent.call_id = call_id
    agent.lead_id = lead_id

    # Start the agent session
    await session.start(
        agent=agent,
        room=ctx.room,
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVCTelephony(),
        ),
    )
    
    # Add an initial greeting from the agent
    logger.info("Agent session started. Generating initial greeting.")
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
