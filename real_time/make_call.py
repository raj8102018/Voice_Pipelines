import os
import asyncio
import logging
import random
import string
from dotenv import load_dotenv
from livekit import api

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("tier3_make_call")

# Load environment variables
load_dotenv()

# Configuration
AGENT_NAME = "tier3-realtime-agent"  # Must match the agent_name in realtime_livekit.py
PHONE_NUMBER = os.getenv("PHONE_NUMBER_TO_DIAL")  # The number to call
SIP_OUTBOUND_TRUNK_ID = os.getenv("SIP_OUTBOUND_TRUNK_ID")  # LiveKit SIP trunk ID

# Validate environment variables
REQUIRED_ENV = [
    "LIVEKIT_URL",
    "LIVEKIT_API_KEY",
    "LIVEKIT_API_SECRET",
    "SIP_OUTBOUND_TRUNK_ID",
    "PHONE_NUMBER_TO_DIAL"
]

class CallOrchestrator:
    def __init__(self):
        self.lkapi = api.LiveKitAPI(
            os.getenv("LIVEKIT_URL"),
            os.getenv("LIVEKIT_API_KEY"),
            os.getenv("LIVEKIT_API_SECRET")
        )
        self.room_name = self._generate_room_name()
        
    def _generate_room_name(self, length=8):
        """Generate a random room name."""
        return f"tier3-call-{''.join(random.choices(string.ascii_lowercase + string.digits, k=length))}"
    
    async def start_call(self):
        """Start a new outbound call."""
        logger.info(f"Starting new outbound call to {PHONE_NUMBER}")
        
        # 1. Create a dispatch for the agent
        try:
            logger.info(f"Dispatching agent '{AGENT_NAME}' to room '{self.room_name}'")
            dispatch = await self.lkapi.agent_dispatch.create_dispatch(
                api.CreateAgentDispatchRequest(
                    agent_name=AGENT_NAME,
                    room=self.room_name
                )
            )
            logger.info(f"Dispatch created: {dispatch.id}")
        except Exception as e:
            logger.error(f"Failed to dispatch agent: {e}")
            return
        
        # 2. Create a SIP participant to make the call
        if not SIP_OUTBOUND_TRUNK_ID or not SIP_OUTBOUND_TRUNK_ID.startswith("ST_"):
            logger.error("SIP_OUTBOUND_TRUNK_ID is not set or invalid in your .env file")
            return
        
        logger.info(f"Dialing {PHONE_NUMBER} and connecting to room '{self.room_name}'")
        
        try:
            # Create SIP participant to initiate the call
            await self.lkapi.sip.create_sip_participant(
                api.CreateSIPParticipantRequest(
                    room_name=self.room_name,
                    sip_trunk_id=SIP_OUTBOUND_TRUNK_ID,
                    sip_call_to=PHONE_NUMBER,
                    participant_identity=f"phone-{PHONE_NUMBER}",
                )
            )
            logger.info(f"Successfully initiated call to {PHONE_NUMBER}")
        except Exception as e:
            logger.error(f"Error creating SIP participant: {e}")
            return
        
        # 3. Monitor the room until the call ends
        await self._monitor_room()
    
    async def _monitor_room(self):
        """Monitor the room until it's deleted."""
        logger.info("Monitoring room. Press Ctrl+C to end the call.")
        
        try:
            while True:
                await asyncio.sleep(5)
                rooms = await self.lkapi.room.list_rooms(api.ListRoomsRequest(names=[self.room_name]))
                
                if not rooms.rooms:
                    logger.info(f"Room '{self.room_name}' has been deleted. Call has ended.")
                    break
                
                logger.debug(f"Room '{self.room_name}' is still active. Participants: {[p.identity for p in rooms.rooms[0].participants]}")
                
        except asyncio.CancelledError:
            logger.info("Monitoring loop cancelled.")
        except Exception as e:
            logger.error(f"Error monitoring room: {e}")
        finally:
            # Clean up the room if it still exists
            await self._cleanup_room()
    
    async def _cleanup_room(self):
        """Clean up the room if it still exists."""
        try:
            await self.lkapi.room.delete_room(api.DeleteRoomRequest(room=self.room_name))
            logger.info(f"Cleaned up room: {self.room_name}")
        except Exception as e:
            logger.error(f"Error cleaning up room: {e}")

def validate_environment():
    """Validate that all required environment variables are set."""
    missing_vars = [var for var in REQUIRED_ENV if not os.getenv(var)]
    if missing_vars:
        logger.error(f"Missing required environment variables: {', '.join(missing_vars)}")
        return False
    return True

async def main():
    if not validate_environment():
        return
    
    orchestrator = CallOrchestrator()
    
    try:
        await orchestrator.start_call()
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt. Shutting down...")
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
    finally:
        await orchestrator._cleanup_room()

if __name__ == "__main__":
    asyncio.run(main())
