#!/usr/bin/env python3
"""
Script to test agent worker configuration and dispatch handling.
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.config import config
from livekit import api


async def test_agent_worker():
    """Test agent worker configuration."""
    
    print("🔧 Testing agent worker configuration...")
    
    try:
        # Create LiveKit API client
        lkapi = api.LiveKitAPI(
            config.LIVEKIT_URL,
            config.LIVEKIT_API_KEY,
            config.LIVEKIT_API_SECRET
        )
        
        print("✅ LiveKit API client created")
        
        # List registered workers
        print("\n📋 Checking registered workers...")
        workers = await lkapi.agent_dispatch.list_workers()
        print(f"Found {len(workers.workers)} registered workers:")
        
        for worker in workers.workers:
            print(f"  - Worker ID: {worker.id}")
            print(f"    Agent Name: {worker.agent_name}")
            print(f"    Status: {worker.status}")
            print(f"    Region: {worker.region}")
            print()
        
        # Check if our agent is registered
        outbound_caller_workers = [w for w in workers.workers if w.agent_name == "outbound-caller"]
        if outbound_caller_workers:
            print("✅ Found 'outbound-caller' agent worker(s):")
            for worker in outbound_caller_workers:
                print(f"  - {worker.id} (Status: {worker.status})")
        else:
            print("❌ No 'outbound-caller' agent workers found!")
            print("Make sure to run: python call_agent.py start")
        
        # List recent dispatches
        print("\n📋 Checking recent dispatches...")
        dispatches = await lkapi.agent_dispatch.list_dispatches()
        print(f"Found {len(dispatches.dispatches)} recent dispatches:")
        
        for dispatch in dispatches.dispatches[:5]:  # Show last 5
            print(f"  - Dispatch ID: {dispatch.id}")
            print(f"    Agent: {dispatch.agent_name}")
            print(f"    Room: {dispatch.room}")
            print(f"    Status: {dispatch.status}")
            print(f"    Created: {dispatch.created_at}")
            print()
            
    except Exception as e:
        print(f"❌ Error testing agent worker: {e}")
        import traceback
        traceback.print_exc()


async def main():
    """Main function."""
    print("🚀 Agent Worker Configuration Test")
    print("=" * 50)
    
    await test_agent_worker()
    
    print("=" * 50)
    print("✅ Test completed")


if __name__ == "__main__":
    asyncio.run(main())
