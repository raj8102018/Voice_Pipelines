"""
Debug script to test lead status updates.
"""

import asyncio
import sys
import os
import random

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from shared.config import config
from shared.database import lead_manager
from shared.models.lead import LeadStatus

async def debug_status_update():
    """Debug lead status update issue."""
    print("🔍 Debugging Lead Status Update...")
    
    try:
        # Initialize database
        await lead_manager.initialize()
        
        # Create a test lead
        unique_phone = f"+1234567{random.randint(100, 999)}"
        lead_data = {
            "name": "Debug Test Lead",
            "phone": unique_phone,
            "email": "debug.test@example.com",
            "company": "Debug Company",
            "title": "Debug Manager",
            "industry": "Technology",
            "status": LeadStatus.NEW,
            "source": "debug_test"
        }
        
        lead = await lead_manager.create_lead(lead_data)
        print(f"✅ Created debug lead: {lead.name} (ID: {lead.id})")
        print(f"   Initial status: {lead.status}")
        
        # Update status
        print(f"\n🔄 Updating status to CONTACTED...")
        success = await lead_manager.update_lead_status(
            lead.id, 
            LeadStatus.CONTACTED, 
            "Debug test call"
        )
        
        print(f"   Update success: {success}")
        
        # Get the lead again
        print(f"\n🔍 Retrieving updated lead...")
        updated_lead = await lead_manager.get_lead(lead.id)
        
        if updated_lead:
            print(f"   Retrieved status: {updated_lead.status}")
            print(f"   Status match: {updated_lead.status == LeadStatus.CONTACTED}")
            print(f"   Lead data: {updated_lead.model_dump()}")
        else:
            print("   ❌ Could not retrieve updated lead")
        
        # Close connections
        await lead_manager.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_status_update())
