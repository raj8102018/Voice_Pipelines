#!/usr/bin/env python3
"""
Test script to verify agent database initialization.
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import lead_manager
from shared.models.lead import CallOutcome


async def test_agent_database():
    """Test the database initialization that the agent uses."""
    
    print("🔧 Testing Agent Database Initialization")
    print("=" * 50)
    
    # Step 1: Test database initialization (same as agent)
    print("\n1️⃣ Testing database initialization...")
    try:
        await lead_manager.initialize()
        print("✅ Database initialized successfully")
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        return
    
    # Step 2: Test call record creation with the same data structure as agent
    print("\n2️⃣ Testing call record creation with agent data structure...")
    try:
        call_data = {
            "lead_id": "67d6e138-4f90-4c12-82e9-2db4b01fb1ec",
            "room_name": "outbound-call-ZHWJ7PEX",
            "purpose": "Initial contact",
            "outcome": CallOutcome.SUCCESSFUL,
            "agent_name": "outbound-caller"
        }
        
        call_record = await lead_manager.create_call_record(call_data)
        print(f"✅ Call record created: {call_record.id}")
        print(f"   Room: {call_record.room_name}")
        print(f"   Lead: {call_record.lead_id}")
        print(f"   Agent: {call_record.agent_name}")
        
        # Clean up - delete the test record
        await lead_manager.complete_call(
            call_id=call_record.id,
            outcome=CallOutcome.SUCCESSFUL,
            summary="Test call - cleaning up",
            key_points=["Test"],
            next_actions=["Cleanup"]
        )
        print("✅ Test call record cleaned up")
        
    except Exception as e:
        print(f"❌ Call record creation failed: {e}")
        import traceback
        traceback.print_exc()
    
    print("\n🎉 Agent database test completed!")


async def main():
    """Main function."""
    await test_agent_database()


if __name__ == "__main__":
    asyncio.run(main())
