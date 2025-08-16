# make_call.py
#
# This script initiates an outbound call. It creates a room, dispatches the
# agent to that room, creates a SIP participant, and then monitors the call
# until the room is deleted.

import asyncio
import os
import logging
import random
import string
import sys
from livekit import api

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from shared.config import config

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("make-call")


# --- Configuration ---
# The name must match the agent_name in agent.py
AGENT_NAME = "outbound-caller" 
# Get the SIP Trunk ID from shared config
OUTBOUND_TRUNK_ID = config.SIP_OUTBOUND_TRUNK_ID
# The phone number you are calling TO
PHONE_NUMBER_TO_DIAL = "+917848089207" 
# PHONE_NUMBER_TO_DIAL = "+919717698845" 


async def make_call(lkapi: api.LiveKitAPI, phone_number: str):
    """Create a dispatch, add a SIP participant, and monitor the call."""
    
    # Create a unique room name for this call
    random_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
    room_name = f"outbound-call-{random_id}"

    # Create agent dispatch
    logger.info(f"Dispatching agent '{AGENT_NAME}' to room '{room_name}'")
    try:
        dispatch = await lkapi.agent_dispatch.create_dispatch(
            api.CreateAgentDispatchRequest(
                agent_name=AGENT_NAME, 
                room=room_name
            )
        )
        logger.info(f"Dispatch created: {dispatch.id}")
    except Exception as e:
        logger.error(f"Failed to dispatch agent: {e}")
        return
    
    # Create SIP participant to make the call
    if not OUTBOUND_TRUNK_ID or not OUTBOUND_TRUNK_ID.startswith("ST_"):
        logger.error("SIP_OUTBOUND_TRUNK_ID is not set or invalid in your .env file")
        return
    
    logger.info(f"Dialing {phone_number} and connecting to room '{room_name}'")
    
    sip_call_failed = False
    try:
        # Create SIP participant to initiate the call.
        await lkapi.sip.create_sip_participant(
            api.CreateSIPParticipantRequest(
                room_name=room_name,
                sip_trunk_id=OUTBOUND_TRUNK_ID,
                sip_call_to=phone_number,
                participant_identity=phone_number,
            )
        )
        logger.info(f"Successfully initiated call to {phone_number}. Monitoring room...")
    except Exception as e:
        logger.error(f"Error creating SIP participant: {e}")
        sip_call_failed = True # Flag the error but continue to monitor

    # Monitor the room until it is deleted by the agent or until an error occurs
    logger.info("Entering monitoring loop. Press Ctrl+C to hang up and exit.")
    try:
        while True:
            await asyncio.sleep(5) # Check every 5 seconds
            rooms = await lkapi.room.list_rooms(api.ListRoomsRequest(names=[room_name]))
            if not rooms.rooms:
                logger.info(f"Room '{room_name}' has been deleted. Call has ended.")
                break
            else:
                # If the SIP call failed initially, we don't need to keep the room open.
                if sip_call_failed:
                    logger.warning("SIP call failed, but room still exists. Cleaning up room.")
                    await lkapi.room.delete_room(api.DeleteRoomRequest(room=room_name))
                    break
                
                logger.info(f"Room '{room_name}' is still active. Continuing to monitor...")

    except asyncio.CancelledError:
        logger.info("Monitoring loop cancelled.")
    finally:
        # This block ensures we hang up the call if the script is interrupted
        logger.info(f"Cleaning up and deleting room '{room_name}'...")
        try:
            await lkapi.room.delete_room(api.DeleteRoomRequest(room=room_name))
            logger.info("Room deleted successfully.")
        except Exception as e:
            # This might fail if the room was already deleted, which is okay.
            logger.warning(f"Could not delete room (it may have already been closed): {e}")

    logger.info("Exiting make_call script.")

async def main():
    # Validate configuration using shared config
    missing_vars = config.validate_tier1_config()
    if missing_vars:
        logger.error(f"⚠️ Missing required LiveKit environment variables: {', '.join(missing_vars)}")
        return

    # Initialize LiveKit API with shared config
    lkapi = api.LiveKitAPI(
        config.LIVEKIT_URL,
        config.LIVEKIT_API_KEY,
        config.LIVEKIT_API_SECRET
    )
    
    async with lkapi:
        await make_call(lkapi, PHONE_NUMBER_TO_DIAL)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Script interrupted by user. Exiting.")
