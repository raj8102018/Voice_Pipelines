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
import json
from pathlib import Path
from typing import Optional
from livekit import api

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from shared.config import config
from shared.database import lead_manager
from shared.models.lead import LeadStatus

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("make-call")


# --- Configuration ---
# The name must match the agent_name in agent.py
AGENT_NAME = "outbound-caller" 

# Get the SIP Trunk ID from environment variables
OUTBOUND_TRUNK_ID = os.getenv("SIP_OUTBOUND_TRUNK_ID")


async def get_next_lead_to_call() -> Optional[dict]:
    """Get the next lead that needs to be called from the database."""
    try:
        # Initialize database
        await lead_manager.initialize()
        
        # Get leads that need calling (NEW or FOLLOW_UP status)
        leads = await lead_manager.get_leads_for_calling(limit=1)
        
        if leads:
            lead = leads[0]
            logger.info(f"Found lead to call: {lead.name} ({lead.phone})")
            return lead.model_dump()
        else:
            logger.info("No leads found for calling")
            return None
            
    except Exception as e:
        logger.error(f"Error getting next lead: {e}")
        return None


async def make_call(lkapi: api.LiveKitAPI, lead_data: Optional[dict] = None):
    """Create a dispatch, add a SIP participant, and monitor the call."""
    
    # If no lead data provided, get from database
    if not lead_data:
        lead_data = await get_next_lead_to_call()
        if not lead_data:
            logger.error("No lead data available for calling")
            return
    
    # Extract lead information
    lead_id = lead_data.get('id')
    phone_number = lead_data.get('phone')
    lead_name = lead_data.get('name', 'Unknown')
    
    if not phone_number:
        logger.error("No phone number found in lead data")
        return
    
    # Create a unique room name for this call
    random_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
    room_name = f"outbound-call-{random_id}"

    # Prepare room metadata with lead context
    room_metadata = {
        "lead_id": lead_id,
        "call_purpose": "Initial contact" if lead_data.get('status') == 'new' else "Follow-up call",
        "lead_name": lead_name,
        "lead_company": lead_data.get('company', ''),
        "lead_title": lead_data.get('title', ''),
        "lead_industry": lead_data.get('industry', '')
    }

    # Create room with metadata first
    logger.info(f"Creating room '{room_name}' with metadata for lead {lead_name}")
    try:
        room = await lkapi.room.create_room(
            api.CreateRoomRequest(
                name=room_name,
                metadata=json.dumps(room_metadata)
            )
        )
        logger.info(f"Room created: {room.name}")
    except Exception as e:
        logger.error(f"Failed to create room: {e}")
        return

    # Create agent dispatch
    logger.info(f"Dispatching agent '{AGENT_NAME}' to room '{room_name}' for lead {lead_name}")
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
    if not OUTBOUND_TRUNK_ID:
        logger.error("SIP outbound trunk ID not found. Please run setup_sip.py first to configure SIP trunks.")
        return
    
    logger.info(f"Dialing {phone_number} ({lead_name}) and connecting to room '{room_name}'")
    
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
        
        # Update lead status to contacted
        if lead_id:
            try:
                await lead_manager.update_lead_status(
                    lead_id=lead_id,
                    status=LeadStatus.CONTACTED,
                    notes=f"Call initiated to {phone_number}"
                )
                logger.info(f"Updated lead {lead_id} status to contacted")
            except Exception as e:
                logger.error(f"Error updating lead status: {e}")
                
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


async def make_call_to_specific_lead(lkapi: api.LiveKitAPI, lead_id: str):
    """Make a call to a specific lead by ID."""
    try:
        # Initialize database
        await lead_manager.initialize()
        
        # Get lead by ID
        lead = await lead_manager.get_lead(lead_id)
        if not lead:
            logger.error(f"Lead {lead_id} not found")
            return
        
        logger.info(f"Making call to specific lead: {lead.name} ({lead.phone})")
        await make_call(lkapi, lead.model_dump())
        
    except Exception as e:
        logger.error(f"Error making call to specific lead: {e}")


async def main():
    """Main function to run the call script."""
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
        # Check if a specific lead ID was provided as command line argument
        if len(sys.argv) > 1:
            lead_id = sys.argv[1]
            logger.info(f"Calling specific lead: {lead_id}")
            await make_call_to_specific_lead(lkapi, lead_id)
        else:
            # Get next lead from database
            logger.info("Getting next lead from database...")
            await make_call(lkapi)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Script interrupted by user. Exiting.")
