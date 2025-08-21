# simple_agent.py
#
# This script defines a simplified conversational agent worker that matches the working code.

from __future__ import annotations

import asyncio
import logging
from dotenv import load_dotenv
import json
import os
from typing import Any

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

# Load environment variables
load_dotenv()
logger = logging.getLogger("outbound-caller-agent")
logger.setLevel(logging.INFO)

# Add console handler for better logging
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)


class OutboundCaller(Agent):
    def __init__(self):
        super().__init__(
            instructions="""
            You are a Personal assistant for a user named Rajendra. Your interface is voice.
            Your goal is to remind the user to not think too much on output but only on efforts.
            You will be polite and professional. Allow the user to end the conversation.
            """
        )
        logger.info("OutboundCaller agent initialized")

    @function_tool()
    async def end_call(self, ctx: RunContext):
        """Called when the user wants to end the call."""
        logger.info("user wants to end the call")
        
        # Let the agent finish speaking before hanging up
        await ctx.wait_for_playout()

        # Hang up the call by deleting the room
        job_ctx = get_job_context()
        if job_ctx:
            try:
                await job_ctx.api.room.delete_room(
                    api.DeleteRoomRequest(room=job_ctx.room.name)
                )
                logger.info(f"Room {job_ctx.room.name} deleted successfully")
            except Exception as e:
                logger.info(f"Note: Could not delete room (this is normal in console mode): {e}")
                logger.info("Call ended successfully")


async def entrypoint(ctx: JobContext):
    logger.info(f"🚀 AGENT STARTING: agent starting job for room {ctx.room.name}")
    await ctx.connect()
    logger.info(f"✅ CONNECTED: agent connected to room {ctx.room.name}")

    # FIX: Wait for the SIP participant to join before starting the agent session
    try:
        logger.info("⏳ WAITING: Waiting for a participant to join...")
        participant = await asyncio.wait_for(ctx.wait_for_participant(), timeout=30)
        logger.info(f"👤 PARTICIPANT JOINED: Participant '{participant.identity}' has joined the room.")
    except asyncio.TimeoutError:
        logger.error("❌ TIMEOUT: Timed out waiting for a participant to join. Shutting down.")
        await ctx.api.room.delete_room(api.DeleteRoomRequest(room=ctx.room.name))
        return

    # Now that a participant is present, we can safely start the session
    logger.info("🔧 INITIALIZING: Creating AgentSession with plugins...")
    try:
        session = AgentSession(
            stt=deepgram.STT(model="nova-2", language="multi"),
            llm=openai.LLM(model="gpt-4o-mini"),
            tts=cartesia.TTS(model="sonic-english", voice="f786b574-daa5-4673-aa0c-cbe3e8534c02"),
            vad=silero.VAD.load(),
            turn_detection=MultilingualModel(),
        )
        logger.info("✅ PLUGINS: All plugins initialized successfully")
    except Exception as e:
        logger.error(f"❌ PLUGIN ERROR: Failed to initialize plugins: {e}")
        return

    # Start the agent session
    logger.info("🎯 STARTING: Starting agent session...")
    try:
        await session.start(
            agent=OutboundCaller(),
            room=ctx.room,
            room_input_options=RoomInputOptions(
                noise_cancellation=noise_cancellation.BVCTelephony(),
            ),
        )
        logger.info("✅ SESSION STARTED: Agent session started successfully")
    except Exception as e:
        logger.error(f"❌ SESSION ERROR: Failed to start agent session: {e}")
        return
    
    # Add an initial greeting from the agent
    logger.info("🗣️ SPEAKING: Generating initial greeting...")
    try:
        await session.generate_reply(
            instructions="Hello, this is Rajendra's personal assistant calling. I'm here to remind you to not think too much on output but only on efforts. speak a bit slowly and in telugu"
        )
        logger.info("✅ GREETING SENT: Initial greeting generated successfully")
    except Exception as e:
        logger.error(f"❌ GREETING ERROR: Failed to generate greeting: {e}")


if __name__ == "__main__":
    # Check for required environment variables for the agent
    logger.info("🔍 CHECKING: Checking environment variables...")
    if not (os.environ.get("LIVEKIT_URL") and
            os.environ.get("LIVEKIT_API_KEY") and
            os.environ.get("LIVEKIT_API_SECRET")):
        logger.error("❌ ENV ERROR: Missing required LiveKit environment variables.")
        print("⚠️ Missing required LiveKit environment variables.")
    else:
        logger.info("✅ ENV OK: All environment variables present")
        # Run the agent worker
        logger.info("🚀 WORKER: Starting agent worker...")
        cli.run_app(
            WorkerOptions(
                entrypoint_fnc=entrypoint,
                agent_name="outbound-caller", initialize_process_timeout=180.0
            )
        )
