#!/usr/bin/env python3
"""
Script to check constraints on the agents table.
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import db_manager


async def check_agent_constraints():
    """Check constraints on the agents table."""
    
    print("🔧 Initializing database connections...")
    await db_manager.initialize()
    
    try:
        if db_manager.supabase_client and db_manager.supabase_client.client:
            print("🔍 Checking agents table constraints...")
            
            # Try different role values to see what's allowed
            test_roles = ["BDA", "bda", "SDR", "sdr", "AE", "ae", "MANAGER", "manager", "DIRECTOR", "director", "VP", "vp"]
            
            for role in test_roles:
                try:
                    test_data = {
                        "name": f"test_agent_{role}",
                        "email": f"test_{role}@example.com",
                        "role": role,
                        "created_at": "2025-08-21T07:51:42.551765"
                    }
                    
                    response = db_manager.supabase_client.client.table("agents").insert(test_data).execute()
                    if response.data:
                        print(f"✅ Role '{role}' is valid")
                        # Delete the test record
                        db_manager.supabase_client.client.table("agents").delete().eq("email", f"test_{role}@example.com").execute()
                    else:
                        print(f"❌ Role '{role}' failed to insert")
                        
                except Exception as e:
                    print(f"❌ Role '{role}' error: {e}")
            
            print("\n💡 Based on the results above, use a valid role value.")
            print("📋 Common valid roles might be: 'bda', 'sdr', 'ae', 'manager', 'director', 'vp'")
        
    except Exception as e:
        print(f"❌ Error checking constraints: {e}")
    
    finally:
        await db_manager.shutdown()


async def main():
    """Main function to check constraints."""
    
    print("🚀 Checking Agents Table Constraints")
    print("=" * 50)
    
    await check_agent_constraints()


if __name__ == "__main__":
    asyncio.run(main())
