#!/usr/bin/env python3
"""
Script to test database connection and lead operations.
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import db_manager, lead_manager
from shared.models.lead import Lead, LeadStatus


async def test_database():
    """Test database connection and operations."""
    
    print("🔧 Testing database connections...")
    
    try:
        # Initialize connections
        await db_manager.initialize()
        await lead_manager.initialize()
        
        print("✅ Database connections initialized")
        
        # Test connection status
        status = await db_manager.get_connection_status()
        print(f"📊 Connection status: {status}")
        
        # Test health check
        health = await db_manager.health_check()
        print(f"🏥 Health check: {health}")
        
        # Try to create a new test lead
        print("\n📝 Creating test lead...")
        lead_data = {
            "name": "test_rajendra",
            "phone": "+917848089207",
            "email": "test@example.com",
            "company": "Test Company",
            "status": LeadStatus.NEW,
            "notes": "Database connection test",
            "source": "db_test"
        }
        
        lead = await lead_manager.create_lead(lead_data)
        print(f"✅ Lead created: {lead.id}")
        
        # Try to retrieve the lead
        print("\n🔍 Retrieving lead...")
        retrieved_lead = await lead_manager.get_lead(lead.id)
        if retrieved_lead:
            print(f"✅ Lead retrieved: {retrieved_lead.name} - {retrieved_lead.phone}")
        else:
            print("❌ Lead not found")
        
        # Try to get by phone
        print("\n📞 Searching by phone...")
        phone_lead = await lead_manager.get_lead_by_phone("+917848089207")
        if phone_lead:
            print(f"✅ Lead found by phone: {phone_lead.name} - {phone_lead.phone}")
        else:
            print("❌ Lead not found by phone")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await db_manager.shutdown()


async def main():
    """Main function."""
    print("🚀 Database Connection Test")
    print("=" * 50)
    
    await test_database()
    
    print("=" * 50)
    print("✅ Test completed")


if __name__ == "__main__":
    asyncio.run(main())
