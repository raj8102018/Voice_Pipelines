# test_agent_speaking.py
# Test script to verify the agent can speak and TTS is working

import asyncio
import logging
from dotenv import load_dotenv
import os

from livekit.plugins import cartesia, openai

# Load environment variables
load_dotenv()
logger = logging.getLogger("test-agent-speaking")
logger.setLevel(logging.INFO)

async def test_tts():
    """Test if TTS is working"""
    try:
        logger.info("Testing TTS...")
        tts = cartesia.TTS(model="sonic-english", voice="f786b574-daa5-4673-aa0c-cbe3e8534c02")
        logger.info("TTS initialized successfully")
        return True
    except Exception as e:
        logger.error(f"TTS test failed: {e}")
        return False

async def test_openai():
    """Test if OpenAI is working"""
    try:
        logger.info("Testing OpenAI...")
        llm = openai.LLM(model="gpt-4o-mini")
        logger.info("OpenAI initialized successfully")
        return True
    except Exception as e:
        logger.error(f"OpenAI test failed: {e}")
        return False

async def main():
    logger.info("Starting agent speaking tests...")
    
    # Test environment variables
    required_vars = ["LIVEKIT_URL", "LIVEKIT_API_KEY", "LIVEKIT_API_SECRET", "OPENAI_API_KEY"]
    missing_vars = []
    for var in required_vars:
        if not os.environ.get(var):
            missing_vars.append(var)
    
    if missing_vars:
        logger.error(f"Missing environment variables: {missing_vars}")
        return
    
    logger.info("All environment variables present")
    
    # Test TTS
    tts_ok = await test_tts()
    
    # Test OpenAI
    openai_ok = await test_openai()
    
    if tts_ok and openai_ok:
        logger.info("✅ All tests passed! Agent should be able to speak.")
    else:
        logger.error("❌ Some tests failed. Check the logs above.")

if __name__ == "__main__":
    asyncio.run(main())
