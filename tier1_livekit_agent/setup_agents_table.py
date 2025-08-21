#!/usr/bin/env python3
"""
Script to create the agents table in Supabase.
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import db_manager


async def create_agents_table():
    """Create the agents table in Supabase."""
    
    print("🔧 Initializing database connections...")
    await db_manager.initialize()
    
    try:
        # SQL to create agents table
        create_table_sql = """
        CREATE TABLE IF NOT EXISTS agents (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            name VARCHAR(255) NOT NULL,
            email VARCHAR(255) UNIQUE NOT NULL,
            phone VARCHAR(50),
            role VARCHAR(50) NOT NULL DEFAULT 'BDA',
            status VARCHAR(50) NOT NULL DEFAULT 'active',
            total_leads_assigned INTEGER DEFAULT 0,
            total_calls_made INTEGER DEFAULT 0,
            conversion_rate DECIMAL(5,2) DEFAULT 0.0,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            last_active TIMESTAMP WITH TIME ZONE,
            notes TEXT,
            skills TEXT[] DEFAULT '{}',
            territories TEXT[] DEFAULT '{}',
            custom_fields JSONB DEFAULT '{}'
        );
        """
        
        # Create indexes
        create_indexes_sql = """
        CREATE INDEX IF NOT EXISTS idx_agents_email ON agents(email);
        CREATE INDEX IF NOT EXISTS idx_agents_status ON agents(status);
        CREATE INDEX IF NOT EXISTS idx_agents_role ON agents(role);
        """
        
        # Create trigger function
        create_trigger_function_sql = """
        CREATE OR REPLACE FUNCTION update_agents_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
        """
        
        # Create trigger
        create_trigger_sql = """
        CREATE TRIGGER update_agents_updated_at_trigger
            BEFORE UPDATE ON agents
            FOR EACH ROW
            EXECUTE FUNCTION update_agents_updated_at();
        """
        
        print("📝 Creating agents table...")
        
        # Execute SQL statements
        if db_manager.supabase_client and db_manager.supabase_client.client:
            # Create table
            db_manager.supabase_client.client.rpc('exec_sql', {'sql': create_table_sql}).execute()
            print("✅ Agents table created")
            
            # Create indexes
            db_manager.supabase_client.client.rpc('exec_sql', {'sql': create_indexes_sql}).execute()
            print("✅ Indexes created")
            
            # Create trigger function
            db_manager.supabase_client.client.rpc('exec_sql', {'sql': create_trigger_function_sql}).execute()
            print("✅ Trigger function created")
            
            # Create trigger
            db_manager.supabase_client.client.rpc('exec_sql', {'sql': create_trigger_sql}).execute()
            print("✅ Trigger created")
            
            print("\n🎉 Agents table setup completed successfully!")
            return True
        
        return False
        
    except Exception as e:
        print(f"❌ Error creating agents table: {e}")
        return False
    
    finally:
        await db_manager.shutdown()


async def main():
    """Main function to setup agents table."""
    
    print("🚀 Setting up Agents Table in Supabase")
    print("=" * 50)
    
    success = await create_agents_table()
    
    if success:
        print("\n✅ Agents table is ready!")
        print("📋 Next steps:")
        print("   1. Run create_agent_raj.py to create the agent")
        print("   2. Assign leads to the agent")
        print("   3. Test the agent assignment")
    else:
        print("\n❌ Failed to create agents table")
        print("💡 You may need to run the SQL manually in Supabase SQL editor")


if __name__ == "__main__":
    asyncio.run(main())
