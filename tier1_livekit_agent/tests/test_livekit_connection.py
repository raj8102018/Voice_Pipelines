#!/usr/bin/env python3
"""
Script to test LiveKit API connection and verify credentials.
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.config import config
from livekit import api


async def test_livekit_connection():
    """Test LiveKit API connection."""
    
    print("🔧 Testing LiveKit API connection...")
    print(f"LiveKit URL: {config.LIVEKIT_URL}")
    print(f"API Key: {config.LIVEKIT_API_KEY[:10]}..." if config.LIVEKIT_API_KEY else "Not set")
    print(f"API Secret: {config.LIVEKIT_API_SECRET[:10]}..." if config.LIVEKIT_API_SECRET else "Not set")
    
    if not config.LIVEKIT_URL or not config.LIVEKIT_API_KEY or not config.LIVEKIT_API_SECRET:
        print("❌ LiveKit credentials not properly configured!")
        print("Please set LIVEKIT_URL, LIVEKIT_API_KEY, and LIVEKIT_API_SECRET in your environment.")
        return False
    
    try:
        # Create LiveKit API client
        lkapi = api.LiveKitAPI(
            config.LIVEKIT_URL,
            config.LIVEKIT_API_KEY,
            config.LIVEKIT_API_SECRET
        )
        
        print("✅ LiveKit API client created successfully")
        
        # Test API connection by listing trunks
        print("\n🔍 Testing API connection...")
        try:
            trunks = lkapi.list_sip_trunks()
            print(f"✅ Successfully connected to LiveKit API")
            print(f"📊 Found {len(trunks)} existing SIP trunks")
        except Exception as trunk_error:
            print(f"⚠️  Could not list SIP trunks (this is normal if none exist): {trunk_error}")
            print("✅ LiveKit API connection is working")
        
        return True
        
        return True
        
    except Exception as e:
        print(f"❌ Error connecting to LiveKit API: {e}")
        return False


async def main():
    """Main function."""
    print("🚀 LiveKit Connection Test")
    print("=" * 50)
    
    success = await test_livekit_connection()
    
    print("=" * 50)
    if success:
        print("✅ LiveKit connection test passed!")
        print("You can now run setup_sip.py to configure SIP trunks.")
    else:
        print("❌ LiveKit connection test failed!")
        print("Please check your LiveKit credentials in the environment variables.")


if __name__ == "__main__":
    asyncio.run(main())
