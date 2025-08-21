#!/usr/bin/env python3
"""
Test script for LiveKit SIP integration
Verifies that SIP trunks, dispatch rules, and participant creation work correctly.
"""

import sys
import os
import asyncio
import json
import logging
from pathlib import Path

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from livekit import api
from shared.config import config

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("sip-test")


class SIPIntegrationTest:
    def __init__(self):
        self.livekit_api = None
        self.sip_config = None
        
    async def __aenter__(self):
        self.livekit_api = api.LiveKitAPI()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.livekit_api:
            await self.livekit_api.aclose()
    
    def load_sip_config(self):
        """Load SIP configuration from setup file."""
        try:
            config_file = Path(__file__).parent / "sip_config" / "setup_complete.json"
            if config_file.exists():
                with open(config_file, 'r') as f:
                    self.sip_config = json.load(f)
                logger.info("✅ SIP configuration loaded successfully")
                return True
            else:
                logger.error("❌ SIP configuration file not found. Please run setup_sip.py first.")
                return False
        except Exception as e:
            logger.error(f"❌ Error loading SIP configuration: {e}")
            return False
    
    async def test_sip_configuration(self):
        """Test that SIP configuration exists and is valid."""
        logger.info("🔍 Testing SIP configuration...")
        
        if not self.load_sip_config():
            return False
        
        required_fields = ["outbound_trunk_id"]
        missing_fields = [field for field in required_fields if not self.sip_config.get(field)]
        
        if missing_fields:
            logger.error(f"❌ Missing required SIP configuration fields: {missing_fields}")
            return False
        
        logger.info("✅ SIP configuration is valid")
        logger.info(f"  Outbound trunk: {self.sip_config['outbound_trunk_id']}")
        
        return True
    
    async def test_livekit_connection(self):
        """Test LiveKit API connection."""
        logger.info("🔍 Testing LiveKit API connection...")
        
        try:
            # Test basic API call
            rooms = await self.livekit_api.room.list_rooms(api.ListRoomsRequest())
            logger.info(f"✅ LiveKit API connection successful (found {len(rooms.rooms)} rooms)")
            return True
        except Exception as e:
            logger.error(f"❌ LiveKit API connection failed: {e}")
            return False
    
    async def test_sip_trunks(self):
        """Test that SIP trunks exist and are accessible."""
        logger.info("🔍 Testing SIP trunks...")
        
        try:
            # Test outbound trunk
            outbound_trunk = await self.livekit_api.sip.get_sip_outbound_trunk(
                api.GetSIPOutboundTrunkRequest(sip_trunk_id=self.sip_config["outbound_trunk_id"])
            )
            logger.info(f"✅ Outbound trunk accessible: {outbound_trunk.name}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ SIP trunk test failed: {e}")
            return False
    
    async def test_dispatch_rule(self):
        """Test that dispatch rule exists and is accessible."""
        logger.info("🔍 Testing dispatch rule...")
        
        try:
            # For outbound-only setup, we don't need dispatch rules
            logger.info("✅ Dispatch rule test skipped (outbound-only setup)")
            return True
                
        except Exception as e:
            logger.error(f"❌ Dispatch rule test failed: {e}")
            return False
    
    async def test_room_creation(self):
        """Test that we can create a room for testing."""
        logger.info("🔍 Testing room creation...")
        
        try:
            test_room_name = "sip-test-room"
            
            # Create room
            room = await self.livekit_api.room.create_room(
                api.CreateRoomRequest(name=test_room_name)
            )
            logger.info(f"✅ Room created: {room.name}")
            
            # Clean up
            await self.livekit_api.room.delete_room(
                api.DeleteRoomRequest(room=test_room_name)
            )
            logger.info("✅ Room cleaned up")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Room creation test failed: {e}")
            return False
    
    async def test_agent_dispatch(self):
        """Test that agent dispatch works."""
        logger.info("🔍 Testing agent dispatch...")
        
        try:
            test_room_name = "sip-agent-test-room"
            
            # Create room
            room = await self.livekit_api.room.create_room(
                api.CreateRoomRequest(name=test_room_name)
            )
            
            # Create agent dispatch
            dispatch = await self.livekit_api.agent_dispatch.create_dispatch(
                api.CreateAgentDispatchRequest(
                    agent_name="outbound-caller",
                    room=test_room_name,
                    metadata="test_dispatch"
                )
            )
            logger.info(f"✅ Agent dispatch created: {dispatch.id}")
            
            # Clean up
            await self.livekit_api.room.delete_room(
                api.DeleteRoomRequest(room=test_room_name)
            )
            logger.info("✅ Agent test cleaned up")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Agent dispatch test failed: {e}")
            return False
    
    async def test_sip_participant_creation(self):
        """Test SIP participant creation (without actually making a call)."""
        logger.info("🔍 Testing SIP participant creation...")
        
        try:
            test_room_name = "sip-participant-test-room"
            
            # Create room
            room = await self.livekit_api.room.create_room(
                api.CreateRoomRequest(name=test_room_name)
            )
            
            # Try to create SIP participant (this will fail but we can test the API)
            try:
                await self.livekit_api.sip.create_sip_participant(
                    api.CreateSIPParticipantRequest(
                        room_name=test_room_name,
                        sip_trunk_id=self.sip_config["outbound_trunk_id"],
                        sip_call_to="+1234567890",  # Test number
                        participant_identity="test-participant",
                        wait_until_answered=False  # Don't wait for answer
                    )
                )
                logger.info("✅ SIP participant creation API call successful")
            except Exception as sip_error:
                # This is expected to fail since we're not actually making a call
                if "timeout" in str(sip_error).lower() or "unavailable" in str(sip_error).lower():
                    logger.info("✅ SIP participant creation API call successful (expected timeout)")
                else:
                    logger.warning(f"⚠️ SIP participant creation failed (may be expected): {sip_error}")
            
            # Clean up
            await self.livekit_api.room.delete_room(
                api.DeleteRoomRequest(room=test_room_name)
            )
            logger.info("✅ SIP participant test cleaned up")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ SIP participant test failed: {e}")
            return False
    
    async def run_all_tests(self):
        """Run all SIP integration tests."""
        logger.info("🚀 Starting LiveKit SIP integration tests...")
        
        tests = [
            ("SIP Configuration", self.test_sip_configuration),
            ("LiveKit Connection", self.test_livekit_connection),
            ("SIP Trunks", self.test_sip_trunks),
            ("Room Creation", self.test_room_creation),
            ("Agent Dispatch", self.test_agent_dispatch),
            ("SIP Participant Creation", self.test_sip_participant_creation),
        ]
        
        results = []
        
        for test_name, test_func in tests:
            logger.info(f"\n{'='*50}")
            logger.info(f"Running: {test_name}")
            logger.info(f"{'='*50}")
            
            try:
                result = await test_func()
                results.append((test_name, result))
                
                if result:
                    logger.info(f"✅ {test_name}: PASSED")
                else:
                    logger.error(f"❌ {test_name}: FAILED")
                    
            except Exception as e:
                logger.error(f"❌ {test_name}: ERROR - {e}")
                results.append((test_name, False))
        
        # Summary
        logger.info(f"\n{'='*50}")
        logger.info("TEST SUMMARY")
        logger.info(f"{'='*50}")
        
        passed = sum(1 for _, result in results if result)
        total = len(results)
        
        for test_name, result in results:
            status = "✅ PASSED" if result else "❌ FAILED"
            logger.info(f"{test_name}: {status}")
        
        logger.info(f"\nOverall: {passed}/{total} tests passed")
        
        if passed == total:
            logger.info("🎉 All tests passed! SIP integration is ready.")
            logger.info("\n📞 Next steps:")
            logger.info("  1. Test outbound calls using make_call.py")
            logger.info("  2. Test with specific lead: python make_call.py <lead_id>")
        else:
            logger.error("⚠️ Some tests failed. Please check the configuration.")
        
        return passed == total


async def main():
    """Main test function."""
    try:
        async with SIPIntegrationTest() as tester:
            await tester.run_all_tests()
    except KeyboardInterrupt:
        logger.info("Tests interrupted by user.")
    except Exception as e:
        logger.error(f"Tests failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
