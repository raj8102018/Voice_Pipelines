#!/usr/bin/env python3
"""
Script to create a test lead for outbound call testing.
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import db_manager, lead_manager
from shared.models.lead import Lead, LeadStatus


async def create_test_lead():
    """Create a test lead with the specified details."""
    
    print("🔧 Initializing database connections...")
    await db_manager.initialize()
    
    try:
        # Create lead data
        lead_data = {
            "name": "rajendra",
            "phone": "+917848089207",
            "email": "rajendra@test.com",
            "company": "Test Company",
            "status": LeadStatus.NEW,
            "notes": "Test lead for outbound call verification",
            "source": "manual_test"
        }
        
        print(f"📝 Creating lead: {lead_data['name']} - {lead_data['phone']}")
        
        # Create the lead
        lead = await lead_manager.create_lead(lead_data)
        
        print(f"✅ Lead created successfully!")
        print(f"   ID: {lead.id}")
        print(f"   Name: {lead.name}")
        print(f"   Phone: {lead.phone}")
        print(f"   Status: {lead.status}")
        print(f"   Created: {lead.created_at}")
        
        # Verify the lead was created
        retrieved_lead = await lead_manager.get_lead(lead.id)
        if retrieved_lead:
            print(f"✅ Lead verification successful!")
            return lead.id
        else:
            print("❌ Lead verification failed!")
            return None
            
    except Exception as e:
        print(f"❌ Error creating lead: {e}")
        return None
    finally:
        await db_manager.shutdown()


async def main():
    """Main function to create the test lead."""
    print("🚀 Creating test lead for outbound call testing...")
    print("=" * 50)
    
    lead_id = await create_test_lead()
    
    if lead_id:
        print("=" * 50)
        print("🎯 Next steps:")
        print(f"1. Test outbound call: python make_call.py {lead_id}")
        print("2. Or test with next available lead: python make_call.py")
        print("=" * 50)
    else:
        print("❌ Failed to create test lead. Please check the error above.")


if __name__ == "__main__":
    asyncio.run(main())
