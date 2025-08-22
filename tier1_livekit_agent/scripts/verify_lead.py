#!/usr/bin/env python3
"""
Script to verify the test lead was created successfully.
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import db_manager, lead_manager


async def verify_lead():
    """Verify the test lead exists."""
    
    print("🔧 Initializing database connections...")
    await db_manager.initialize()
    await lead_manager.initialize()
    
    try:
        # Use the specific lead ID from creation
        lead_id = "d1522610-c7ef-46e4-bfe4-08263485a6f2"
        
        # Try to get the lead by ID
        lead = await lead_manager.get_lead(lead_id)
        
        if lead:
            print(f"✅ Lead found!")
            print(f"   ID: {lead.id}")
            print(f"   Name: {lead.name}")
            print(f"   Phone: {lead.phone}")
            print(f"   Status: {lead.status}")
            print(f"   Created: {lead.created_at}")
            return lead.id
        else:
            print("❌ Lead not found by ID")
            
            # Try by phone number as fallback
            lead = await lead_manager.get_lead_by_phone("+917848089207")
            if lead:
                print(f"✅ Lead found by phone number!")
                print(f"   ID: {lead.id}")
                print(f"   Name: {lead.name}")
                print(f"   Phone: {lead.phone}")
                print(f"   Status: {lead.status}")
                print(f"   Created: {lead.created_at}")
                return lead.id
            else:
                print("❌ Lead not found by phone number either")
                return None
            
    except Exception as e:
        print(f"❌ Error verifying lead: {e}")
        return None
    finally:
        await db_manager.shutdown()


async def main():
    """Main function to verify the lead."""
    print("🔍 Verifying test lead...")
    print("=" * 50)
    
    lead_id = await verify_lead()
    
    if lead_id:
        print("=" * 50)
        print("🎯 Ready to test outbound call!")
        print(f"Run: python make_call.py {lead_id}")
        print("=" * 50)
    else:
        print("❌ Lead verification failed.")


if __name__ == "__main__":
    asyncio.run(main())
