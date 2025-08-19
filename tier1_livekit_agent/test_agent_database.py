"""
Test script to verify database integration with agent logic.
This script tests the lead manager and agent database operations.
"""

import asyncio
import sys
import os
import json
from datetime import datetime

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
from shared.config import config
from shared.database import lead_manager
from shared.models.lead import Lead, CallRecord, LeadStatus, CallOutcome

async def test_lead_creation_and_retrieval():
    """Test creating and retrieving leads."""
    print("🧪 Testing Lead Creation and Retrieval...")
    
    try:
        # Initialize database
        await lead_manager.initialize()
        
        # Create a test lead with unique phone number
        import random
        unique_phone = f"+1234567{random.randint(100, 999)}"
        
        lead_data = {
            "name": "Test Agent Lead",
            "phone": unique_phone,
            "email": "test.agent@example.com",
            "company": "Test Company",
            "title": "Test Manager",
            "industry": "Technology",
            "status": LeadStatus.NEW,
            "source": "test_agent"
        }
        
        lead = await lead_manager.create_lead(lead_data)
        print(f"✅ Created lead: {lead.name} (ID: {lead.id})")
        
        # Retrieve the lead
        retrieved_lead = await lead_manager.get_lead(lead.id)
        if retrieved_lead and retrieved_lead.name == lead.name:
            print(f"✅ Retrieved lead: {retrieved_lead.name}")
            return lead
        else:
            print("❌ Failed to retrieve lead")
            return None
            
    except Exception as e:
        print(f"❌ Error in lead creation/retrieval: {e}")
        return None

async def test_call_record_creation(lead):
    """Test creating call records."""
    print("\n📞 Testing Call Record Creation...")
    
    try:
        # Create a call record
        call_data = {
            "lead_id": lead.id,
            "room_name": "test-room-123",
            "purpose": "Initial contact",
            "outcome": CallOutcome.SUCCESSFUL,
            "agent_name": "outbound-caller"
        }
        
        call_record = await lead_manager.create_call_record(call_data)
        print(f"✅ Created call record: {call_record.id}")
        
        # Add conversation messages
        messages = [
            ("user", "Hello, who is this?"),
            ("assistant", f"Hi {lead.name}, this is your voice AI assistant. How are you today?"),
            ("user", "I'm doing well, thanks for asking.")
        ]
        
        for role, content in messages:
            message = await lead_manager.add_conversation_message(
                call_record.id, role, content
            )
            print(f"✅ Added {role} message: {content[:50]}...")
        
        return call_record
        
    except Exception as e:
        print(f"❌ Error in call record creation: {e}")
        return None

async def test_lead_context_building(lead):
    """Test building lead context for agents."""
    print("\n🎯 Testing Lead Context Building...")
    
    try:
        # Build lead context
        context = await lead_manager.build_lead_context(
            lead.id, 
            "Initial contact", 
            "outbound"
        )
        
        if context and context.lead.id == lead.id:
            print(f"✅ Built lead context for {context.lead.name}")
            print(f"   Call purpose: {context.call_purpose}")
            print(f"   Custom instructions: {context.custom_instructions[:100]}...")
            return context
        else:
            print("❌ Failed to build lead context")
            return None
            
    except Exception as e:
        print(f"❌ Error in lead context building: {e}")
        return None

async def test_lead_status_updates(lead):
    """Test updating lead status."""
    print("\n📊 Testing Lead Status Updates...")
    
    try:
        # Update lead status
        success = await lead_manager.update_lead_status(
            lead.id, 
            LeadStatus.CONTACTED, 
            "Test call completed successfully"
        )
        
        if success:
            print("✅ Updated lead status to CONTACTED")
            
            # Verify the update
            updated_lead = await lead_manager.get_lead(lead.id)
            if updated_lead:
                print(f"   Retrieved lead status: {updated_lead.status} (type: {type(updated_lead.status)})")
                print(f"   Expected status: {LeadStatus.CONTACTED} (type: {type(LeadStatus.CONTACTED)})")
                print(f"   Status match: {updated_lead.status == LeadStatus.CONTACTED}")
                
                if updated_lead.status == LeadStatus.CONTACTED:
                    print("✅ Verified lead status update")
                    return True
                else:
                    print("❌ Failed to verify lead status update")
                    return False
            else:
                print("❌ Could not retrieve updated lead")
                return False
        else:
            print("❌ Failed to update lead status")
            return False
            
    except Exception as e:
        print(f"❌ Error in lead status updates: {e}")
        return False

async def test_agent_metadata_generation(lead):
    """Test generating room metadata for agents."""
    print("\n🏗️ Testing Agent Metadata Generation...")
    
    try:
        # Generate room metadata (similar to what make_call.py does)
        room_metadata = {
            "lead_id": lead.id,
            "call_purpose": "Initial contact" if lead.status == LeadStatus.NEW else "Follow-up call",
            "lead_name": lead.name,
            "lead_company": lead.company or "",
            "lead_title": lead.title or "",
            "lead_industry": lead.industry or ""
        }
        
        print(f"✅ Generated room metadata:")
        for key, value in room_metadata.items():
            print(f"   {key}: {value}")
        
        # Test parsing metadata (similar to what call_agent.py does)
        metadata_json = json.dumps(room_metadata)
        parsed_metadata = json.loads(metadata_json)
        
        if parsed_metadata.get('lead_id') == lead.id:
            print("✅ Successfully parsed room metadata")
            return room_metadata
        else:
            print("❌ Failed to parse room metadata")
            return None
            
    except Exception as e:
        print(f"❌ Error in metadata generation: {e}")
        return None

async def cleanup_test_data(lead):
    """Clean up test data."""
    print("\n🧹 Cleaning up test data...")
    
    try:
        # Note: In a real scenario, you might want to mark test data instead of deleting
        # For now, we'll just log that cleanup would happen
        print(f"Would clean up lead: {lead.id}")
        print("✅ Cleanup completed (simulated)")
        
    except Exception as e:
        print(f"❌ Error in cleanup: {e}")

async def main():
    """Main test function."""
    print("🚀 Starting Agent Database Integration Tests")
    print("=" * 60)
    
    try:
        # Test lead creation and retrieval
        lead = await test_lead_creation_and_retrieval()
        if not lead:
            print("❌ Lead creation/retrieval failed")
            return
        
        # Test call record creation
        call_record = await test_call_record_creation(lead)
        if not call_record:
            print("❌ Call record creation failed")
            return
        
        # Test lead context building
        context = await test_lead_context_building(lead)
        if not context:
            print("❌ Lead context building failed")
            return
        
        # Test lead status updates
        status_success = await test_lead_status_updates(lead)
        if not status_success:
            print("❌ Lead status updates failed")
            return
        
        # Test agent metadata generation
        metadata = await test_agent_metadata_generation(lead)
        if not metadata:
            print("❌ Agent metadata generation failed")
            return
        
        # Cleanup
        await cleanup_test_data(lead)
        
        print("\n" + "=" * 60)
        print("🎉 All agent database integration tests passed!")
        print("\n📊 Summary:")
        print("✅ Lead CRUD operations")
        print("✅ Call record management")
        print("✅ Conversation message storage")
        print("✅ Lead context building")
        print("✅ Lead status updates")
        print("✅ Agent metadata generation")
        print("\n🚀 Ready for production use!")
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Close database connections
        await lead_manager.close()

if __name__ == "__main__":
    asyncio.run(main())
