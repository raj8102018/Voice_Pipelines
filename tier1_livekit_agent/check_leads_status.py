#!/usr/bin/env python3
"""
Script to check the current status of all leads and their assignments.
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import db_manager, lead_manager
from shared.models.lead import Lead, LeadStatus


async def check_leads_status():
    """Check the current status of all leads."""
    
    print("🔧 Initializing database connections...")
    await db_manager.initialize()
    await lead_manager.initialize()
    
    try:
        if db_manager.supabase_client and db_manager.supabase_client.client:
            print("🔍 Checking all leads status...")
            
            # Get all leads
            response = db_manager.supabase_client.client.table("leads").select("*").execute()
            leads = response.data or []
            
            print(f"\n📋 Found {len(leads)} total leads:")
            
            assigned_count = 0
            unassigned_count = 0
            
            for lead in leads:
                assigned_to = lead.get('assigned_to')
                status = lead.get('status', 'unknown')
                
                if assigned_to:
                    assigned_count += 1
                    print(f"   ✅ {lead.get('name', 'Unknown')} - {lead.get('phone', 'No phone')} - Status: {status} - Assigned to: {assigned_to}")
                else:
                    unassigned_count += 1
                    print(f"   ❌ {lead.get('name', 'Unknown')} - {lead.get('phone', 'No phone')} - Status: {status} - NOT ASSIGNED")
            
            print(f"\n📊 Summary:")
            print(f"   • Total leads: {len(leads)}")
            print(f"   • Assigned leads: {assigned_count}")
            print(f"   • Unassigned leads: {unassigned_count}")
            
            # Get agent "raj" details
            agent_response = db_manager.supabase_client.client.table("agents").select("*").eq("email", "rajendraprasad@pravidhiai.com").execute()
            if agent_response.data:
                agent = agent_response.data[0]
                agent_id = agent['id']
                
                # Get leads assigned to agent "raj"
                raj_leads_response = db_manager.supabase_client.client.table("leads").select("*").eq("assigned_to", agent_id).execute()
                raj_leads = raj_leads_response.data or []
                
                print(f"\n👤 Agent 'raj' ({agent_id}):")
                print(f"   • Name: {agent['name']}")
                print(f"   • Email: {agent['email']}")
                print(f"   • Leads assigned: {len(raj_leads)}")
                
                if raj_leads:
                    print(f"   • Assigned leads:")
                    for lead in raj_leads:
                        print(f"     - {lead.get('name', 'Unknown')} - {lead.get('phone', 'No phone')} - {lead.get('status', 'Unknown status')}")
                else:
                    print(f"   • No leads currently assigned to agent 'raj'")
            
            return leads
        
    except Exception as e:
        print(f"❌ Error checking leads: {e}")
        return []
    
    finally:
        await db_manager.shutdown()


async def reassign_leads_to_raj():
    """Reassign all leads to agent 'raj'."""
    
    print("🔧 Initializing database connections...")
    await db_manager.initialize()
    
    try:
        if db_manager.supabase_client and db_manager.supabase_client.client:
            # Get agent "raj"
            agent_response = db_manager.supabase_client.client.table("agents").select("*").eq("email", "rajendraprasad@pravidhiai.com").execute()
            if not agent_response.data:
                print("❌ Agent 'raj' not found")
                return
            
            agent_id = agent_response.data[0]['id']
            print(f"👤 Found agent 'raj' with ID: {agent_id}")
            
            # Get all leads
            leads_response = db_manager.supabase_client.client.table("leads").select("*").execute()
            leads = leads_response.data or []
            
            print(f"\n📋 Reassigning {len(leads)} leads to agent 'raj'...")
            
            reassigned_count = 0
            for lead in leads:
                lead_id = lead['id']
                current_assigned = lead.get('assigned_to')
                
                if current_assigned != agent_id:
                    # Update lead's assigned_to field
                    update_response = db_manager.supabase_client.client.table("leads").update({"assigned_to": agent_id}).eq("id", lead_id).execute()
                    if update_response.data:
                        reassigned_count += 1
                        print(f"   ✅ Reassigned: {lead.get('name', 'Unknown')} ({lead_id})")
                    else:
                        print(f"   ❌ Failed to reassign: {lead.get('name', 'Unknown')} ({lead_id})")
                else:
                    print(f"   ⏭️ Already assigned: {lead.get('name', 'Unknown')} ({lead_id})")
            
            print(f"\n📊 Summary: Reassigned {reassigned_count} leads to agent 'raj'")
        
    except Exception as e:
        print(f"❌ Error reassigning leads: {e}")
    
    finally:
        await db_manager.shutdown()


async def main():
    """Main function to check and reassign leads."""
    
    print("🚀 Checking Leads Status and Reassigning to Agent 'raj'")
    print("=" * 70)
    
    try:
        # Check current status
        leads = await check_leads_status()
        
        if leads:
            print(f"\n🤔 Would you like to reassign all leads to agent 'raj'?")
            print("💡 This will overwrite any existing assignments.")
            
            # For now, let's just reassign
            print("\n🔄 Reassigning all leads to agent 'raj'...")
            await reassign_leads_to_raj()
            
            print("\n✅ Reassignment completed!")
        
    except Exception as e:
        print(f"\n❌ Operation failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
