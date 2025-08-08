# agent.py
#
# This script defines the conversational agent worker. It waits for a job
# and, once placed in a room with a user, starts a conversation.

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


class OutboundCaller(Agent):
    def __init__(self):
        super().__init__(
            instructions="""
            You are a Personal assistant for a user named Rajendra. Your interface is voice.
            Your goal is to remind the user to not think too much on output but only on efforts.
            You will be polite and professional. Allow the user to end the conversation.
            """
        )

    @function_tool()
    async def end_call(self, ctx: RunContext):
        """Called when the user wants to end the call."""
        logger.info("user wants to end the call")
        
        # Let the agent finish speaking before hanging up
        current_speech = ctx.session.current_speech
        if current_speech:
            await current_speech.wait_for_playout()

        # Hang up the call by deleting the room
        job_ctx = get_job_context()
        if job_ctx:
            await job_ctx.api.room.delete_room(
                api.DeleteRoomRequest(room=job_ctx.room.name)
            )


async def entrypoint(ctx: JobContext):
    logger.info(f"agent starting job for room {ctx.room.name}")
    await ctx.connect()
    logger.info(f"agent connected to room {ctx.room.name}")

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
        llm=openai.LLM(model="gpt-4o-mini"),
        tts=cartesia.TTS(model="sonic-english", voice="f786b574-daa5-4673-aa0c-cbe3e8534c02"),
        vad=silero.VAD.load(),
        turn_detection=MultilingualModel(),
    )

    # Start the agent session
    await session.start(
        agent=OutboundCaller(),
        room=ctx.room,
        room_input_options=RoomInputOptions(
            noise_cancellation=noise_cancellation.BVCTelephony(),
        ),
    )
    
    # Add an initial greeting from the agent
    logger.info("Agent session started. Generating initial greeting.")
    await session.generate_reply(
        instructions="Hello, this is Rajendra's personal assistant calling. I'm here to remind you to not think too much on output but only on efforts. speak a bit slowly and in telugu"
    )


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
