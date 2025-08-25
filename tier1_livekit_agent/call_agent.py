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
from shared.database import lead_manager, session_manager
from shared.models.lead import LeadStatus, CallOutcome
from recording_config import RecordingConfig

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
        self.session_id = None
        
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
        
        # End the session
        if self.session_id:
            try:
                await session_manager.end_session(self.session_id)
                logger.info(f"Ended session {self.session_id}")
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
                    confidence=confidence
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
                    content=message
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
                    confidence=confidence
                )
                logger.info(f"✅ DEBUG: Successfully manually logged {role} message to database")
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
                content=content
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
                    content=text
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
                    content=text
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
            
            # Create session record
            try:
                session_record = await session_manager.create_session(
                    tier="tier1",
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
    except asyncio.TimeoutError:
        logger.error("Timed out waiting for a participant to join. Shutting down.")
        await ctx.api.room.delete_room(api.DeleteRoomRequest(room=ctx.room.name))
        return

    # Set up audio recording using LiveKit Egress
    logger.info(f"🎙️ Setting up audio recording for room: {ctx.room.name}")
    
    # Get storage configuration
    storage_config = RecordingConfig.get_storage_config()
    filepath = f"{RecordingConfig.FILE_PREFIX}/{ctx.room.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.ogg"
    
    # Create file output with cloud storage if configured
    file_output = api.EncodedFileOutput(
        file_type=api.EncodedFileType.OGG,  # OGG format for good audio quality
        filepath=filepath,
    )
    
    # Add cloud storage configuration if available
    if storage_config:
        if storage_config["type"] == "s3":
            file_output.s3 = api.S3Upload(
                bucket=storage_config["bucket"],
                region=storage_config["region"],
                access_key=storage_config["access_key"],
                secret_key=storage_config["secret_key"],
            )
            logger.info(f"✅ Configured S3 storage: {storage_config['bucket']}")
        elif storage_config["type"] == "gcs":
            # Read GCS credentials file
            with open(storage_config["credentials_file"], "r") as f:
                credentials = f.read()
            file_output.gcp = api.GCPUpload(
                credentials=credentials,
                bucket=storage_config["bucket"],
            )
            logger.info(f"✅ Configured GCS storage: {storage_config['bucket']}")
        elif storage_config["type"] == "azure":
            file_output.azure = api.AzureBlobUpload(
                account_name=storage_config["account_name"],
                account_key=storage_config["account_key"],
                container_name=storage_config["container"],
            )
            logger.info(f"✅ Configured Azure storage: {storage_config['container']}")
    
    # Create recording request using correct API structure from LiveKit docs
    recording_req = api.RoomCompositeEgressRequest(
        room_name=ctx.room.name,
        audio_only=RecordingConfig.AUDIO_ONLY,  # Record only audio for voice calls
        file_outputs=[file_output],  # Use file_outputs list as per official docs
    )
    
    # Start the recording
    try:
        lkapi = api.LiveKitAPI()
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
    
    # Now that a participant is present, we can safely start the session
    session = AgentSession(
        stt=deepgram.STT(model="nova-2", language="multi"),
        llm=openai.LLM(model=config.OPENAI_MODEL),
        tts=cartesia.TTS(model="sonic-english", voice="f786b574-daa5-4673-aa0c-cbe3e8534c02"),
        vad=silero.VAD.load(),
        turn_detection=MultilingualModel(),
        use_tts_aligned_transcript=True,  # Enable TTS-aligned transcription for better sync
        # Optimize for faster response times
        allow_interruptions=True,  # Allow user to interrupt agent
        min_interruption_duration=0.2,  # Very low interruption threshold
        min_endpointing_delay=0.2,  # Very low endpointing delay
        max_endpointing_delay=2.0,  # Reduced max endpointing delay
    )

    # Create agent with lead context
    agent = OutboundCaller(lead_context=lead_context.model_dump() if lead_context else None)
    agent.call_id = call_id
    agent.lead_id = lead_id
    agent.session_id = session_id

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
    
    # Configure for immediate response
    logger.info("⚡ Configuring agent for immediate response...")
    
    # Add shutdown callback to save session history
    async def save_session_history():
        """Save session history to database when session ends."""
        try:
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
                            await lead_manager.add_conversation_message(
                                call_id=call_id,
                                role=role,
                                content=content
                            )
                            logger.info(f"✅ DEBUG: Saved history item - {role}: {content[:50]}...")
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
            
            # Create session record
            try:
                session_record = await session_manager.create_session(
                    tier="tier1",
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
    except asyncio.TimeoutError:
        logger.error("Timed out waiting for a participant to join. Shutting down.")
        await ctx.api.room.delete_room(api.DeleteRoomRequest(room=ctx.room.name))
        return

    # Set up audio recording using LiveKit Egress
    logger.info(f"🎙️ Setting up audio recording for room: {ctx.room.name}")
    
    # Get storage configuration
    storage_config = RecordingConfig.get_storage_config()
    filepath = f"{RecordingConfig.FILE_PREFIX}/{ctx.room.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.ogg"
    
    # Create file output with cloud storage if configured
    file_output = api.EncodedFileOutput(
        file_type=api.EncodedFileType.OGG,  # OGG format for good audio quality
        filepath=filepath,
    )
    
    # Add cloud storage configuration if available
    if storage_config:
        if storage_config["type"] == "s3":
            file_output.s3 = api.S3Upload(
                bucket=storage_config["bucket"],
                region=storage_config["region"],
                access_key=storage_config["access_key"],
                secret_key=storage_config["secret_key"],
            )
            logger.info(f"✅ Configured S3 storage: {storage_config['bucket']}")
        elif storage_config["type"] == "gcs":
            # Read GCS credentials file
            with open(storage_config["credentials_file"], "r") as f:
                credentials = f.read()
            file_output.gcp = api.GCPUpload(
                credentials=credentials,
                bucket=storage_config["bucket"],
            )
            logger.info(f"✅ Configured GCS storage: {storage_config['bucket']}")
        elif storage_config["type"] == "azure":
            file_output.azure = api.AzureBlobUpload(
                account_name=storage_config["account_name"],
                account_key=storage_config["account_key"],
                container_name=storage_config["container"],
            )
            logger.info(f"✅ Configured Azure storage: {storage_config['container']}")
    
    # Create recording request using correct API structure from LiveKit docs
    recording_req = api.RoomCompositeEgressRequest(
        room_name=ctx.room.name,
        audio_only=RecordingConfig.AUDIO_ONLY,  # Record only audio for voice calls
        file_outputs=[file_output],  # Use file_outputs list as per official docs
    )
    
    # Start the recording
    try:
        lkapi = api.LiveKitAPI()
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
    
    # Now that a participant is present, we can safely start the session
    session = AgentSession(
        stt=deepgram.STT(model="nova-2", language="multi"),
        llm=openai.LLM(model=config.OPENAI_MODEL),
        tts=cartesia.TTS(model="sonic-english", voice="f786b574-daa5-4673-aa0c-cbe3e8534c02"),
        vad=silero.VAD.load(),
        turn_detection=MultilingualModel(),
        use_tts_aligned_transcript=True,  # Enable TTS-aligned transcription for better sync
        # Optimize for faster response times
        allow_interruptions=True,  # Allow user to interrupt agent
        min_interruption_duration=0.2,  # Very low interruption threshold
        min_endpointing_delay=0.2,  # Very low endpointing delay
        max_endpointing_delay=2.0,  # Reduced max endpointing delay
    )

    # Create agent with lead context
    agent = OutboundCaller(lead_context=lead_context.model_dump() if lead_context else None)
    agent.call_id = call_id
    agent.lead_id = lead_id
    agent.session_id = session_id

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
    
    # Configure for immediate response
    logger.info("⚡ Configuring agent for immediate response...")
    
    # Add shutdown callback to save session history
    async def save_session_history():
        """Save session history to database when session ends."""
        try:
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
                            await lead_manager.add_conversation_message(
                                call_id=call_id,
                                role=role,
                                content=content
                            )
                            logger.info(f"✅ DEBUG: Saved history item - {role}: {content[:50]}...")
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
