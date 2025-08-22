#!/usr/bin/env python3
"""
Agent Creation Script for Voice Agent Platform

This script creates the primary agent "raj" in the database with all necessary
configuration for the voice agent platform. It includes agent profile setup,
lead assignment capabilities, and performance tracking fields.

Features:
- Complete agent profile creation with all required fields
- Automatic lead assignment to the created agent
- Performance metrics initialization
- Duplicate agent detection and handling
- Comprehensive error handling and logging

Usage:
    python scripts/create_agent_raj_simple.py
"""

import asyncio
import sys
import os
import json
from datetime import datetime
from uuid import uuid4

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import db_manager, lead_manager
from shared.models.lead import Lead, LeadStatus


async def create_agent_raj_simple():
    """
    Create the primary agent "raj" with complete profile and configuration.
    
    This function creates a new agent record in the database with all necessary
    fields for the voice agent platform. It includes profile information,
    performance tracking fields, and automatic lead assignment capabilities.
    
    Returns:
        str: The created agent ID if successful, None if failed.
        
    Raises:
        Exception: If database operations fail or agent creation encounters errors.
    """
    
    print("🔧 Initializing database connections...")
    await db_manager.initialize()
    await lead_manager.initialize()
    
    try:
        # Check if agents table exists by trying to query it
        if db_manager.supabase_client and db_manager.supabase_client.client:
            try:
                # Try to query the agents table
                response = db_manager.supabase_client.client.table("agents").select("id").limit(1).execute()
                print("✅ Agents table exists")
            except Exception as e:
                print(f"❌ Agents table doesn't exist: {e}")
                print("💡 Please create the agents table manually in Supabase SQL editor using the SQL from create_agents_table.sql")
                return None
            
            # Check if agent already exists
            try:
                response = db_manager.supabase_client.client.table("agents").select("*").eq("email", "rajendraprasad@pravidhiai.com").execute()
                if response.data:
                    existing_agent = response.data[0]
                    print(f"✅ Agent 'raj' already exists with ID: {existing_agent['id']}")
                    return existing_agent['id']
            except Exception as e:
                print(f"Error checking existing agent: {e}")
            
            # Create agent data
            agent_id = str(uuid4())
            agent_data = {
                "id": agent_id,
                "name": "raj",
                "email": "rajendraprasad@pravidhiai.com",
                "role": "BDA",
                "status": "active",
                "total_leads_assigned": 0,
                "total_calls_made": 0,
                "conversion_rate": 0.0,
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat(),
                "notes": "Primary BDA for outbound calling",
                "skills": ["outbound_calling", "lead_qualification", "appointment_setting"],
                "territories": ["India", "APAC"],
                "custom_fields": {}
            }
            
            print(f"📝 Creating agent: {agent_data['name']} - {agent_data['email']}")
            
            # Insert agent
            response = db_manager.supabase_client.client.table("agents").insert(agent_data).execute()
            if response.data:
                print(f"✅ Agent created successfully!")
                print(f"   ID: {agent_id}")
                print(f"   Name: {agent_data['name']}")
                print(f"   Email: {agent_data['email']}")
                print(f"   Role: {agent_data['role']}")
                print(f"   Status: {agent_data['status']}")
                return agent_id
            else:
                print("❌ Failed to create agent")
                return None
        
        return None
        
    except Exception as e:
        print(f"❌ Error creating agent: {e}")
        return None


async def assign_all_leads_to_agent_simple(agent_id: str):
    """Assign all existing leads to the specified agent."""
    
    try:
        print(f"\n📋 Assigning all leads to agent {agent_id}...")
        
        if db_manager.supabase_client and db_manager.supabase_client.client:
            # Get all leads that don't have an assigned agent
            response = db_manager.supabase_client.client.table("leads").select("*").is_("assigned_to", "null").execute()
            
            if not response.data:
                print("✅ No unassigned leads found")
                return 0
            
            assigned_count = 0
            for lead_data in response.data:
                lead_id = lead_data['id']
                
                # Update lead's assigned_to field
                update_response = db_manager.supabase_client.client.table("leads").update({"assigned_to": agent_id}).eq("id", lead_id).execute()
                if update_response.data:
                    assigned_count += 1
                    print(f"   ✅ Assigned lead: {lead_data.get('name', 'Unknown')} ({lead_id})")
                else:
                    print(f"   ❌ Failed to assign lead: {lead_data.get('name', 'Unknown')} ({lead_id})")
            
            print(f"\n📊 Summary: Assigned {assigned_count} leads to agent")
            return assigned_count
        
        return 0
        
    except Exception as e:
        print(f"❌ Error assigning leads: {e}")
        return 0


async def verify_agent_and_leads_simple(agent_id: str):
    """Verify the agent and their assigned leads."""
    
    try:
        print(f"\n🔍 Verifying agent and leads...")
        
        if db_manager.supabase_client and db_manager.supabase_client.client:
            # Get agent details
            agent_response = db_manager.supabase_client.client.table("agents").select("*").eq("id", agent_id).execute()
            if agent_response.data:
                agent = agent_response.data[0]
                print(f"✅ Agent verified:")
                print(f"   Name: {agent['name']}")
                print(f"   Email: {agent['email']}")
                print(f"   Role: {agent['role']}")
                print(f"   Status: {agent['status']}")
                print(f"   Total leads assigned: {agent['total_leads_assigned']}")
            else:
                print("❌ Agent not found")
                return
            
            # Get agent's leads
            leads_response = db_manager.supabase_client.client.table("leads").select("*").eq("assigned_to", agent_id).execute()
            agent_leads = leads_response.data or []
            
            print(f"\n📋 Agent's assigned leads ({len(agent_leads)} total):")
            
            for lead_data in agent_leads:
                print(f"   • {lead_data.get('name', 'Unknown')} - {lead_data.get('phone', 'No phone')} - {lead_data.get('status', 'Unknown status')}")
            
            print(f"\n✅ Verification complete!")
        
    except Exception as e:
        print(f"❌ Error during verification: {e}")


async def main():
    """Main function to create agent and assign leads."""
    
    print("🚀 Creating Agent 'raj' and Assigning Leads (Simple Version)")
    print("=" * 70)
    
    try:
        # Create agent
        agent_id = await create_agent_raj_simple()
        if not agent_id:
            print("❌ Failed to create agent")
            return
        
        # Assign all leads to the agent
        assigned_count = await assign_all_leads_to_agent_simple(agent_id)
        
        # Verify everything
        await verify_agent_and_leads_simple(agent_id)
        
        print("\n" + "=" * 70)
        print("🎉 Agent setup completed successfully!")
        print(f"📊 Summary:")
        print(f"   • Agent 'raj' created/verified")
        print(f"   • {assigned_count} leads assigned")
        print(f"   • Ready for outbound calling")
        
    except Exception as e:
        print(f"\n❌ Setup failed with error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Close database connections
        await db_manager.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
