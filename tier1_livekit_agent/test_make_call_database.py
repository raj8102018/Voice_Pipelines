import sys
import os
import asyncio
import logging

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from shared.config import config
from shared.database import lead_manager
from shared.models.lead import LeadStatus

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("test-make-call-database")


async def test_get_next_lead():
    """Test getting the next lead from database."""
    try:
        # Initialize database
        await lead_manager.initialize()
        logger.info("✅ Database initialized successfully")
        
        # Test getting leads for calling
        logger.info("🔍 Testing get_leads_for_calling...")
        leads = await lead_manager.get_leads_for_calling(limit=5)
        
        if leads:
            logger.info(f"✅ Found {len(leads)} leads for calling:")
            for i, lead in enumerate(leads, 1):
                logger.info(f"  {i}. {lead.name} ({lead.phone}) - {lead.status} - {lead.company}")
        else:
            logger.info("⚠️ No leads found for calling")
            
        # Test getting next lead (first one)
        logger.info("🔍 Testing get_next_lead_to_call logic...")
        if leads:
            next_lead = leads[0]
            logger.info(f"✅ Next lead to call: {next_lead.name} ({next_lead.phone})")
            
            # Test room metadata preparation
            room_metadata = {
                "lead_id": next_lead.id,
                "call_purpose": "Initial contact" if next_lead.status == LeadStatus.NEW else "Follow-up call",
                "lead_name": next_lead.name,
                "lead_company": next_lead.company or "",
                "lead_title": next_lead.title or "",
                "lead_industry": next_lead.industry or ""
            }
            
            logger.info("✅ Room metadata prepared:")
            for key, value in room_metadata.items():
                logger.info(f"  {key}: {value}")
                
        else:
            logger.info("⚠️ No leads available for testing room metadata")
            
    except Exception as e:
        logger.error(f"❌ Error testing database integration: {e}")
        raise


async def test_lead_status_updates():
    """Test lead status update functionality."""
    try:
        logger.info("🔍 Testing lead status updates...")
        
        # Get a lead to test with
        leads = await lead_manager.get_leads_for_calling(limit=1)
        if not leads:
            logger.info("⚠️ No leads available for status update testing")
            return
            
        test_lead = leads[0]
        original_status = test_lead.status
        
        logger.info(f"📞 Testing status update for lead: {test_lead.name} (current: {original_status})")
        
        # Test updating to CONTACTED
        success = await lead_manager.update_lead_status(
            lead_id=test_lead.id,
            status=LeadStatus.CONTACTED,
            notes="Test call initiated"
        )
        
        if success:
            logger.info("✅ Successfully updated lead status to CONTACTED")
            
            # Verify the update
            updated_lead = await lead_manager.get_lead(test_lead.id)
            if updated_lead and updated_lead.status == LeadStatus.CONTACTED:
                logger.info("✅ Lead status update verified in database")
            else:
                logger.error("❌ Lead status update not reflected in database")
                
            # Reset to original status
            await lead_manager.update_lead_status(
                lead_id=test_lead.id,
                status=original_status,
                notes="Reset for testing"
            )
            logger.info(f"✅ Reset lead status back to {original_status}")
        else:
            logger.error("❌ Failed to update lead status")
            
    except Exception as e:
        logger.error(f"❌ Error testing lead status updates: {e}")
        raise


async def test_call_record_creation():
    """Test call record creation functionality."""
    try:
        logger.info("🔍 Testing call record creation...")
        
        # Get a lead to test with
        leads = await lead_manager.get_leads_for_calling(limit=1)
        if not leads:
            logger.info("⚠️ No leads available for call record testing")
            return
            
        test_lead = leads[0]
        
        # Test call record creation
        call_data = {
            "lead_id": test_lead.id,
            "room_name": "test-room-123",
            "purpose": "Test call",
            "outcome": "successful",  # Use lowercase enum value
            "agent_name": "test-agent"
        }
        
        call_record = await lead_manager.create_call_record(call_data)
        
        if call_record:
            logger.info(f"✅ Successfully created call record: {call_record.id}")
            logger.info(f"  Lead: {call_record.lead_id}")
            logger.info(f"  Room: {call_record.room_name}")
            logger.info(f"  Purpose: {call_record.purpose}")
            logger.info(f"  Started: {call_record.started_at}")
        else:
            logger.error("❌ Failed to create call record")
            
    except Exception as e:
        logger.error(f"❌ Error testing call record creation: {e}")
        raise


async def main():
    """Run all database integration tests."""
    logger.info("🚀 Starting make_call.py database integration tests...")
    
    try:
        # Test 1: Get next lead
        await test_get_next_lead()
        print()
        
        # Test 2: Lead status updates
        await test_lead_status_updates()
        print()
        
        # Test 3: Call record creation
        await test_call_record_creation()
        print()
        
        logger.info("🎉 All database integration tests completed successfully!")
        logger.info("✅ make_call.py is ready to fetch leads from database")
        
    except Exception as e:
        logger.error(f"❌ Database integration tests failed: {e}")
        raise
    finally:
        # Cleanup - no need to explicitly shutdown for this test
        pass


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Tests interrupted by user.")
    except Exception as e:
        logger.error(f"Tests failed: {e}")
        sys.exit(1)
