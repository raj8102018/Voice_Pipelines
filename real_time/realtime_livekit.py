import os
import logging
import asyncio
from dotenv import load_dotenv

from livekit import agents, api
from livekit.agents import AgentSession, Agent, RoomInputOptions, JobContext
from livekit.plugins import (
    openai,
    noise_cancellation,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("tier3_livekit_agent")

# Load environment variables
load_dotenv()

# Agent configuration
AGENT_NAME = "tier3-realtime-agent"
DEFAULT_INSTRUCTIONS = """
You are a helpful and professional voice assistant. Your responses should be:
- Clear and concise
- Friendly but professional
- Focused on the user's needs
- Limited to 2-3 sentences maximum
"""

class RealtimeAssistant(Agent):
    def __init__(self, instructions: str = DEFAULT_INSTRUCTIONS) -> None:
        super().__init__(instructions=instructions)
        self.logger = logging.getLogger(f"{__name__}.RealtimeAssistant")

    async def on_connection_state_change(self, state: str) -> None:
        self.logger.info(f"Agent connection state changed to: {state}")


async def entrypoint(ctx: JobContext):
    logger.info(f"Starting agent for room {ctx.room.name}")
    
    # Wait for a participant to join before starting the session
    try:
        logger.info("Waiting for participant to join...")
        participant = await asyncio.wait_for(ctx.wait_for_participant(), timeout=30)
        logger.info(f"Participant '{participant.identity}' has joined the room.")
    except asyncio.TimeoutError:
        logger.error("Timed out waiting for participant to join")
        await ctx.room.disconnect()
        return

    # Initialize the session with OpenAI's realtime model
    session = AgentSession(
        llm=openai.realtime.RealtimeModel(
            voice="coral",  # or "shimmer", "alloy", etc.
            model="gpt-4o-realtime-preview"
        )
    )

    # Start the session with telephony-optimized settings
    await session.start(
        room=ctx.room,
        agent=RealtimeAssistant(),
        room_input_options=RoomInputOptions(
            # Use telephony-optimized noise cancellation
            noise_cancellation=noise_cancellation.BVCTelephony(),
        ),
    )
    
    # Initial greeting
    logger.info("Agent session started. Sending greeting...")
    await session.generate_reply(
        instructions="Greet the user and offer your assistance."
    )
    logger.info("Greeting sent")


def validate_env():
    """Validate required environment variables."""
    required_vars = [
        "LIVEKIT_URL",
        "LIVEKIT_API_KEY",
        "LIVEKIT_API_SECRET",
        "OPENAI_API_KEY"
    ]
    
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    if missing_vars:
        raise ValueError(f"Missing required environment variables: {', '.join(missing_vars)}")


if __name__ == "__main__":
    try:
        validate_env()
        logger.info(f"Starting {AGENT_NAME} worker...")
        agents.cli.run_app(
            agents.WorkerOptions(
                entrypoint_fnc=entrypoint,
                agent_name=AGENT_NAME,
                # Increase timeout for initialization
                initialize_process_timeout=180.0
            )
        )
    except Exception as e:
        logger.error(f"Failed to start agent: {e}", exc_info=True)
        raise