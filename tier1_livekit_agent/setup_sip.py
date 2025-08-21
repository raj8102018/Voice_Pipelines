#!/usr/bin/env python3
"""
LiveKit SIP Setup Script for Tier 1
Sets up inbound trunk, outbound trunk, and dispatch rule for telephony integration.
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
logger = logging.getLogger("sip-setup")


class LiveKitSIPSetup:
    def __init__(self):
        self.livekit_api = None
        self.outbound_trunk_id = None
        
    async def __aenter__(self):
        self.livekit_api = api.LiveKitAPI(
            config.LIVEKIT_URL,
            config.LIVEKIT_API_KEY,
            config.LIVEKIT_API_SECRET
        )
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.livekit_api:
            await self.livekit_api.aclose()
    
    def load_config(self, config_path: str) -> dict:
        """Load configuration from JSON file."""
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading config from {config_path}: {e}")
            raise
    

    
    async def create_outbound_trunk(self, config_data: dict) -> str:
        """Create outbound trunk for making outgoing calls."""
        try:
            logger.info("Creating outbound trunk...")
            
            trunk_config = config_data["trunk"]
            
            # Update with actual Twilio configuration
            if hasattr(config, 'TWILIO_TRUNK_DOMAIN') and config.TWILIO_TRUNK_DOMAIN:
                trunk_config["address"] = config.TWILIO_TRUNK_DOMAIN
            
            if hasattr(config, 'TWILIO_PHONE_NUMBER') and config.TWILIO_PHONE_NUMBER:
                trunk_config["numbers"] = [config.TWILIO_PHONE_NUMBER]
            
            # Debug: check what fields are available
            logger.info(f"Available fields in CreateSIPOutboundTrunkRequest: {dir(api.CreateSIPOutboundTrunkRequest())}")
            
            request = api.CreateSIPOutboundTrunkRequest(
                address=trunk_config["address"],
                destination_country=trunk_config["destination_country"],
                numbers=trunk_config["numbers"],
                auth_username=trunk_config["auth_username"],
                auth_password=trunk_config["auth_password"],
                transport=api.SIPTransport.SIP_TRANSPORT_TLS,
                media_encryption=api.SIPMediaEncryption.SIP_MEDIA_ENCRYPT_ALLOW
            )
            
            response = await self.livekit_api.sip.create_sip_outbound_trunk(request)
            trunk_id = response.sip_trunk_id
            
            logger.info(f"✅ Created outbound trunk: {trunk_id}")
            logger.info(f"  Name: {response.name}")
            logger.info(f"  Address: {response.address}")
            logger.info(f"  Numbers: {response.numbers}")
            logger.info(f"  Auth: {response.auth_username}")
            
            return trunk_id
            
        except Exception as e:
            logger.error(f"❌ Error creating outbound trunk: {e}")
            raise
    

    
    async def list_existing_config(self):
        """List existing SIP configuration."""
        try:
            logger.info("📋 Listing existing SIP configuration...")
            
            # List outbound trunks
            outbound_trunks = await self.livekit_api.sip.list_sip_outbound_trunk(
                api.ListSIPOutboundTrunkRequest()
            )
            
            # Debug: print the response structure
            logger.info(f"Response type: {type(outbound_trunks)}")
            logger.info(f"Response attributes: {dir(outbound_trunks)}")
            
            # Access trunks using the correct field name
            trunks_list = outbound_trunks.items
            logger.info(f"  Outbound trunks: {len(trunks_list)}")
            for trunk in trunks_list:
                logger.info(f"    - {trunk.name} ({trunk.sip_trunk_id})")
                
        except Exception as e:
            logger.error(f"❌ Error listing existing configuration: {e}")
            import traceback
            logger.error(f"Full traceback: {traceback.format_exc()}")
            raise
    
    async def setup_complete_sip(self):
        """Set up complete SIP configuration."""
        try:
            logger.info("🚀 Setting up LiveKit SIP configuration for Tier 1...")
            
            # List existing configuration first
            await self.list_existing_config()
            print()
            
            # Check if we already have the trunk we need
            outbound_trunks = await self.livekit_api.sip.list_sip_outbound_trunk(
                api.ListSIPOutboundTrunkRequest()
            )
            
            # Look for "My Twilio Outbound Trunk"
            target_trunk_id = None
            for trunk in outbound_trunks.items:
                if trunk.name == "My Twilio Outbound Trunk":
                    target_trunk_id = trunk.sip_trunk_id
                    logger.info(f"✅ Found existing trunk: {trunk.name} ({trunk.sip_trunk_id})")
                    break
            
            if not target_trunk_id:
                logger.error("❌ Could not find 'My Twilio Outbound Trunk'")
                return None
            
            self.outbound_trunk_id = target_trunk_id
            print()
            
            # Save configuration IDs
            config_data = {
                "outbound_trunk_id": self.outbound_trunk_id,
                "setup_complete": True
            }
            
            config_file = Path(__file__).parent / "sip_config" / "setup_complete.json"
            with open(config_file, 'w') as f:
                json.dump(config_data, f, indent=2)
            
            logger.info("🎉 SIP setup completed successfully!")
            logger.info("📁 Configuration saved to: sip_config/setup_complete.json")
            logger.info("")
            logger.info("📞 Next steps:")
            logger.info("  1. Test outbound calls using make_call.py")
            logger.info("  2. Test with specific lead: python make_call.py <lead_id>")
            
            return config_data
            
        except Exception as e:
            logger.error(f"❌ SIP setup failed: {e}")
            raise


async def main():
    """Main setup function."""
    try:
        async with LiveKitSIPSetup() as setup:
            await setup.setup_complete_sip()
    except KeyboardInterrupt:
        logger.info("Setup interrupted by user.")
    except Exception as e:
        logger.error(f"Setup failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
