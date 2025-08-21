#!/usr/bin/env python3
"""
Script to create agent "raj" and assign all leads to him.
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import db_manager, lead_manager, agent_manager
from shared.models.lead import Lead, LeadStatus
from shared.models.agent import Agent, AgentRole, AgentStatus


async def create_agent_raj():
    """Create agent 'raj' with the specified details."""
    
    print("🔧 Initializing database connections...")
    await db_manager.initialize()
    await lead_manager.initialize()
    await agent_manager.initialize()
    
    try:
        # Check if agent already exists
        existing_agent = await agent_manager.get_agent_by_email("rajendraprasad@pravidhiai.com")
        if existing_agent:
            print(f"✅ Agent 'raj' already exists with ID: {existing_agent.id}")
            return existing_agent.id
        
        # Create agent data
        agent_data = {
            "name": "raj",
            "email": "rajendraprasad@pravidhiai.com",
            "role": AgentRole.BDA,
            "status": AgentStatus.ACTIVE,
            "notes": "Primary BDA for outbound calling",
            "skills": ["outbound_calling", "lead_qualification", "appointment_setting"],
            "territories": ["India", "APAC"]
        }
        
        print(f"📝 Creating agent: {agent_data['name']} - {agent_data['email']}")
        
        # Create the agent
        agent = await agent_manager.create_agent(agent_data)
        
        print(f"✅ Agent created successfully!")
        print(f"   ID: {agent.id}")
        print(f"   Name: {agent.name}")
        print(f"   Email: {agent.email}")
        print(f"   Role: {agent.role}")
        print(f"   Status: {agent.status}")
        print(f"   Created: {agent.created_at}")
        
        return agent.id
        
    except Exception as e:
        print(f"❌ Error creating agent: {e}")
        return None


async def assign_all_leads_to_agent(agent_id: str):
    """Assign all existing leads to the specified agent."""
    
    try:
        print(f"\n📋 Assigning all leads to agent {agent_id}...")
        
        # Get all leads that don't have an assigned agent
        if lead_manager.supabase_client and lead_manager.supabase_client.client:
            response = lead_manager.supabase_client.client.table("leads").select("*").is_("assigned_to", "null").execute()
            
            if not response.data:
                print("✅ No unassigned leads found")
                return 0
            
            assigned_count = 0
            for lead_data in response.data:
                lead_id = lead_data['id']
                success = await agent_manager.assign_lead_to_agent(lead_id, agent_id)
                if success:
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


async def verify_agent_and_leads(agent_id: str):
    """Verify the agent and their assigned leads."""
    
    try:
        print(f"\n🔍 Verifying agent and leads...")
        
        # Get agent details
        agent = await agent_manager.get_agent(agent_id)
        if agent:
            print(f"✅ Agent verified:")
            print(f"   Name: {agent.name}")
            print(f"   Email: {agent.email}")
            print(f"   Role: {agent.role}")
            print(f"   Status: {agent.status}")
            print(f"   Total leads assigned: {agent.total_leads_assigned}")
        else:
            print("❌ Agent not found")
            return
        
        # Get agent's leads
        agent_leads = await agent_manager.get_agent_leads(agent_id)
        print(f"\n📋 Agent's assigned leads ({len(agent_leads)} total):")
        
        for lead_data in agent_leads:
            print(f"   • {lead_data.get('name', 'Unknown')} - {lead_data.get('phone', 'No phone')} - {lead_data.get('status', 'Unknown status')}")
        
        print(f"\n✅ Verification complete!")
        
    except Exception as e:
        print(f"❌ Error during verification: {e}")


async def main():
    """Main function to create agent and assign leads."""
    
    print("🚀 Creating Agent 'raj' and Assigning Leads")
    print("=" * 60)
    
    try:
        # Create agent
        agent_id = await create_agent_raj()
        if not agent_id:
            print("❌ Failed to create agent")
            return
        
        # Assign all leads to the agent
        assigned_count = await assign_all_leads_to_agent(agent_id)
        
        # Verify everything
        await verify_agent_and_leads(agent_id)
        
        print("\n" + "=" * 60)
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
