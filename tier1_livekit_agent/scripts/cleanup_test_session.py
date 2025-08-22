#!/usr/bin/env python3
"""
Clean up test session.
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import db_manager


async def cleanup_test_session():
    """Clean up the test session."""
    
    print("🔧 Cleaning up test session...")
    await db_manager.initialize()
    
    try:
        db_manager.supabase_client.client.table('sessions').delete().eq('session_id', '37bb7aa3-d221-4de6-ab68-92c04ea007df').execute()
        print("✅ Test session cleaned up")
    except Exception as e:
        print(f"❌ Error cleaning up: {e}")
    finally:
        await db_manager.shutdown()


if __name__ == "__main__":
    asyncio.run(cleanup_test_session())

