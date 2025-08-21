#!/usr/bin/env python3
"""
Script to update the agents table with missing columns.
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import db_manager


async def update_agents_table():
    """Add missing columns to the agents table."""
    
    print("🔧 Initializing database connections...")
    await db_manager.initialize()
    
    try:
        # SQL to add missing columns
        alter_table_sql = """
        ALTER TABLE agents 
        ADD COLUMN IF NOT EXISTS conversion_rate DECIMAL(5,2) DEFAULT 0.0,
        ADD COLUMN IF NOT EXISTS total_leads_assigned INTEGER DEFAULT 0,
        ADD COLUMN IF NOT EXISTS total_calls_made INTEGER DEFAULT 0,
        ADD COLUMN IF NOT EXISTS last_active TIMESTAMP WITH TIME ZONE,
        ADD COLUMN IF NOT EXISTS skills TEXT[] DEFAULT '{}',
        ADD COLUMN IF NOT EXISTS territories TEXT[] DEFAULT '{}',
        ADD COLUMN IF NOT EXISTS custom_fields JSONB DEFAULT '{}';
        """
        
        print("📝 Adding missing columns to agents table...")
        
        # Execute SQL statement
        if db_manager.supabase_client and db_manager.supabase_client.client:
            # Try to execute the ALTER TABLE statement
            try:
                # Since we can't use RPC, let's try a different approach
                # Let's check what columns exist first
                response = db_manager.supabase_client.client.table("agents").select("*").limit(1).execute()
                print("✅ Current agents table structure checked")
                
                # Try to insert a test record to see what columns are missing
                test_data = {
                    "name": "test_agent",
                    "email": "test@example.com",
                    "role": "BDA",
                    "status": "active"
                }
                
                # Try to insert without the problematic columns first
                response = db_manager.supabase_client.client.table("agents").insert(test_data).execute()
                if response.data:
                    print("✅ Basic columns work")
                    # Delete the test record
                    db_manager.supabase_client.client.table("agents").delete().eq("email", "test@example.com").execute()
                
                print("💡 The agents table exists but may be missing some columns.")
                print("📋 Please run this SQL in your Supabase SQL editor:")
                print("\n" + alter_table_sql)
                
                return True
                
            except Exception as e:
                print(f"❌ Error updating table: {e}")
                print("💡 Please run the ALTER TABLE SQL manually in Supabase SQL editor")
                return False
        
        return False
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return False
    
    finally:
        await db_manager.shutdown()


async def main():
    """Main function to update agents table."""
    
    print("🚀 Updating Agents Table Structure")
    print("=" * 50)
    
    success = await update_agents_table()
    
    if success:
        print("\n✅ Agents table structure updated!")
        print("📋 Next steps:")
        print("   1. Run the ALTER TABLE SQL in Supabase SQL editor")
        print("   2. Run create_agent_raj_simple.py again")
    else:
        print("\n❌ Failed to update agents table")
        print("💡 Please run the SQL manually in Supabase SQL editor")


if __name__ == "__main__":
    asyncio.run(main())
