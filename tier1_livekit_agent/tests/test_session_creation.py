#!/usr/bin/env python3
"""
Test session creation and check sessions table.
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import db_manager, session_manager


async def test_session_creation():
    """Test session creation and check sessions table."""
    
    print("🔧 Initializing database connections...")
    await db_manager.initialize()
    await session_manager.initialize()
    
    try:
        # First check if sessions table exists
        print("🔍 Checking if sessions table exists...")
        try:
            response = db_manager.supabase_client.client.table("sessions").select("*").limit(1).execute()
            print("✅ Sessions table exists and is accessible")
        except Exception as e:
            print(f"❌ Error accessing sessions table: {e}")
            return
        
        # Try to create a test session
        print("🔍 Creating test session...")
        try:
            test_session = await session_manager.create_session(
                tier="tier1",
                agent_name="test-agent",
                room_name="test-room",
                metadata={"test": "data"}
            )
            print(f"✅ Created test session: {test_session.session_id}")
            
            # Check if session was actually created in database
            print("🔍 Verifying session in database...")
            db_session = await session_manager.get_session(test_session.session_id)
            if db_session:
                print(f"✅ Session found in database: {db_session.session_id}")
                print(f"   State: {db_session.state}")
                print(f"   Room: {db_session.room_name}")
            else:
                print("❌ Session not found in database")
                
        except Exception as e:
            print(f"❌ Error creating test session: {e}")
            import traceback
            traceback.print_exc()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await db_manager.shutdown()


async def main():
    """Main function."""
    print("🚀 Testing Session Creation")
    print("=" * 50)
    await test_session_creation()


if __name__ == "__main__":
    asyncio.run(main())

