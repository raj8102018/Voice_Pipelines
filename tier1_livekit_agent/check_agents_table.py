#!/usr/bin/env python3
"""
Script to check the structure of the agents table.
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import db_manager


async def check_agents_table():
    """Check the structure of the agents table."""
    
    print("🔧 Initializing database connections...")
    await db_manager.initialize()
    
    try:
        if db_manager.supabase_client and db_manager.supabase_client.client:
            # Try to get the table structure by attempting different column combinations
            print("🔍 Checking agents table structure...")
            
            # Try minimal columns first
            try:
                response = db_manager.supabase_client.client.table("agents").select("id").limit(1).execute()
                print("✅ Column 'id' exists")
            except Exception as e:
                print(f"❌ Column 'id' missing: {e}")
            
            try:
                response = db_manager.supabase_client.client.table("agents").select("name").limit(1).execute()
                print("✅ Column 'name' exists")
            except Exception as e:
                print(f"❌ Column 'name' missing: {e}")
            
            try:
                response = db_manager.supabase_client.client.table("agents").select("email").limit(1).execute()
                print("✅ Column 'email' exists")
            except Exception as e:
                print(f"❌ Column 'email' missing: {e}")
            
            try:
                response = db_manager.supabase_client.client.table("agents").select("role").limit(1).execute()
                print("✅ Column 'role' exists")
            except Exception as e:
                print(f"❌ Column 'role' missing: {e}")
            
            try:
                response = db_manager.supabase_client.client.table("agents").select("status").limit(1).execute()
                print("✅ Column 'status' exists")
            except Exception as e:
                print(f"❌ Column 'status' missing: {e}")
            
            try:
                response = db_manager.supabase_client.client.table("agents").select("created_at").limit(1).execute()
                print("✅ Column 'created_at' exists")
            except Exception as e:
                print(f"❌ Column 'created_at' missing: {e}")
            
            try:
                response = db_manager.supabase_client.client.table("agents").select("updated_at").limit(1).execute()
                print("✅ Column 'updated_at' exists")
            except Exception as e:
                print(f"❌ Column 'updated_at' missing: {e}")
            
            # Try to get all columns
            try:
                response = db_manager.supabase_client.client.table("agents").select("*").limit(1).execute()
                print(f"✅ All columns accessible: {list(response.data[0].keys()) if response.data else 'No data'}")
            except Exception as e:
                print(f"❌ Cannot access all columns: {e}")
            
            print("\n📋 Based on the results above, you may need to add missing columns.")
            print("💡 Run this SQL in your Supabase SQL editor to add missing columns:")
            print("""
            ALTER TABLE agents 
            ADD COLUMN IF NOT EXISTS role VARCHAR(50) DEFAULT 'BDA',
            ADD COLUMN IF NOT EXISTS status VARCHAR(50) DEFAULT 'active',
            ADD COLUMN IF NOT EXISTS created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW();
            """)
        
    except Exception as e:
        print(f"❌ Error checking table: {e}")
    
    finally:
        await db_manager.shutdown()


async def main():
    """Main function to check agents table."""
    
    print("🚀 Checking Agents Table Structure")
    print("=" * 50)
    
    await check_agents_table()


if __name__ == "__main__":
    asyncio.run(main())
