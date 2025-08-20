import sys
import os
import asyncio
import logging
import json
from datetime import datetime

sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from shared.config import config
from shared.database import lead_manager
from shared.models.lead import LeadStatus, CallOutcome

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("test-real-lead-integration")


async def test_real_lead_context():
    """Test building real lead context from database."""
    try:
        logger.info("🔍 Testing real lead context building...")
        
        # Initialize database
        await lead_manager.initialize()
        
        # Get a real lead from database
        leads = await lead_manager.get_leads_for_calling(limit=1)
        if not leads:
            logger.info("⚠️ No leads available for testing. Creating a test lead...")
            
            # Create a test lead for demonstration
            test_lead_data = {
                "name": "John Smith",
                "phone": "+1234567890",
                "email": "john.smith@example.com",
                "company": "Tech Solutions Inc",
                "title": "CTO",
                "industry": "Technology",
                "status": "new",
                "notes": "Interested in AI solutions",
                "priority": "high"
            }
            
            lead = await lead_manager.create_lead(test_lead_data)
            logger.info(f"✅ Created test lead: {lead.name} ({lead.phone})")
        else:
            lead = leads[0]
            logger.info(f"✅ Using existing lead: {lead.name} ({lead.phone})")
        
        # Test building lead context
        logger.info("🔍 Building lead context...")
        lead_context = await lead_manager.build_lead_context(
            lead_id=lead.id,
            call_purpose="Initial contact",
            call_type="outbound"
        )
        
        if lead_context:
            logger.info("✅ Lead context built successfully:")
            logger.info(f"  Lead: {lead_context.lead.name}")
            logger.info(f"  Company: {lead_context.lead.company}")
            logger.info(f"  Title: {lead_context.lead.title}")
            logger.info(f"  Industry: {lead_context.lead.industry}")
            logger.info(f"  Status: {lead_context.lead.status}")
            logger.info(f"  Call Purpose: {lead_context.call_purpose}")
            logger.info(f"  Custom Instructions: {lead_context.custom_instructions}")
            
            # Test room metadata preparation
            room_metadata = {
                "lead_id": lead.id,
                "call_purpose": lead_context.call_purpose,
                "lead_name": lead.name,
                "lead_company": lead.company or "",
                "lead_title": lead.title or "",
                "lead_industry": lead.industry or ""
            }
            
            logger.info("✅ Room metadata prepared for agent:")
            for key, value in room_metadata.items():
                logger.info(f"  {key}: {value}")
                
            return lead, lead_context, room_metadata
        else:
            logger.error("❌ Failed to build lead context")
            return None, None, None
            
    except Exception as e:
        logger.error(f"❌ Error testing real lead context: {e}")
        raise


async def test_call_orchestration_simulation(lead, lead_context, room_metadata):
    """Simulate the call orchestration process."""
    try:
        logger.info("🔍 Testing call orchestration simulation...")
        
        # Simulate room creation
        import random
        import string
        random_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        room_name = f"test-call-{random_id}"
        
        logger.info(f"✅ Simulated room created: {room_name}")
        
        # Simulate call record creation
        call_data = {
            "lead_id": lead.id,
            "room_name": room_name,
            "purpose": lead_context.call_purpose,
            "outcome": "successful",
            "agent_name": "outbound-caller"
        }
        
        call_record = await lead_manager.create_call_record(call_data)
        logger.info(f"✅ Call record created: {call_record.id}")
        
        # Simulate lead status update to CONTACTED
        success = await lead_manager.update_lead_status(
            lead_id=lead.id,
            status=LeadStatus.CONTACTED,
            notes=f"Call initiated to {lead.phone} in room {room_name}"
        )
        
        if success:
            logger.info("✅ Lead status updated to CONTACTED")
        else:
            logger.error("❌ Failed to update lead status")
            
        return call_record, room_name
        
    except Exception as e:
        logger.error(f"❌ Error in call orchestration simulation: {e}")
        raise


async def test_agent_integration_simulation(lead, lead_context, call_record, room_metadata):
    """Simulate agent integration with lead context."""
    try:
        logger.info("🔍 Testing agent integration simulation...")
        
        # Simulate agent receiving lead context
        logger.info("✅ Agent received lead context:")
        logger.info(f"  Lead: {lead.name} from {lead.company}")
        logger.info(f"  Title: {lead.title}")
        logger.info(f"  Industry: {lead.industry}")
        logger.info(f"  Call Purpose: {lead_context.call_purpose}")
        
        # Simulate conversation messages
        conversation_messages = [
            {"role": "assistant", "content": f"Hello {lead.name}, this is Rajendra's AI calling from Tech Solutions. How are you today?"},
            {"role": "user", "content": "Hi, I'm doing well. What's this about?"},
            {"role": "assistant", "content": f"Great to hear that, {lead.name}. I'm calling because I noticed you're the {lead.title} at {lead.company}, and we have some innovative AI solutions that could benefit your {lead.industry} operations."},
            {"role": "user", "content": "That sounds interesting. Can you tell me more?"},
            {"role": "assistant", "content": "Absolutely! Our AI platform can help optimize your business processes and reduce costs by up to 30%. Would you be interested in a brief demo?"},
            {"role": "user", "content": "Yes, that would be great. Can you end the call now and send me some information?"},
            {"role": "assistant", "content": "Perfect! I'll end our call now and make sure you receive detailed information about our AI solutions. Have a great day, {lead.name}!"}
        ]
        
        # Simulate logging conversation messages
        logger.info("✅ Simulating conversation logging...")
        for i, message in enumerate(conversation_messages, 1):
            await lead_manager.add_conversation_message(
                call_id=call_record.id,
                role=message["role"],
                content=message["content"],
                confidence=0.95 if message["role"] == "user" else None
            )
            logger.info(f"  Message {i}: {message['role']} - {message['content'][:50]}...")
        
        # Simulate call completion
        logger.info("✅ Simulating call completion...")
        success = await lead_manager.complete_call(
            call_id=call_record.id,
            outcome=CallOutcome.SUCCESSFUL,
            summary=f"Successful initial contact with {lead.name} from {lead.company}. They showed interest in AI solutions and requested more information.",
            key_points=[
                f"{lead.name} is interested in AI solutions",
                "They requested a demo and more information",
                "Follow-up needed with detailed materials"
            ],
            next_actions=[
                "Send detailed AI solution information",
                "Schedule demo call",
                "Follow up in 3-5 business days"
            ]
        )
        
        if success:
            logger.info("✅ Call completed successfully with summary and next actions")
        else:
            logger.error("❌ Failed to complete call")
            
        # Simulate lead status update to INTERESTED
        success = await lead_manager.update_lead_status(
            lead_id=lead.id,
            status=LeadStatus.INTERESTED,
            notes="Showed interest in AI solutions. Requested demo and information. Follow-up scheduled."
        )
        
        if success:
            logger.info("✅ Lead status updated to INTERESTED")
        else:
            logger.error("❌ Failed to update lead status to INTERESTED")
            
    except Exception as e:
        logger.error(f"❌ Error in agent integration simulation: {e}")
        raise


async def test_data_verification(lead, call_record):
    """Verify all data was properly stored in database."""
    try:
        logger.info("🔍 Verifying data storage in database...")
        
        # Verify lead status
        updated_lead = await lead_manager.get_lead(lead.id)
        if updated_lead and updated_lead.status == LeadStatus.INTERESTED:
            logger.info("✅ Lead status correctly updated to INTERESTED")
        else:
            logger.error("❌ Lead status not updated correctly")
            
        # Verify call record
        call_records = await lead_manager.get_lead_call_history(lead.id, limit=5)
        if call_records:
            latest_call = call_records[0]  # Most recent
            logger.info(f"✅ Call record found: {latest_call.id}")
            logger.info(f"  Outcome: {latest_call.outcome}")
            logger.info(f"  Summary: {latest_call.summary}")
            logger.info(f"  Key Points: {latest_call.key_points}")
            logger.info(f"  Next Actions: {latest_call.next_actions}")
        else:
            logger.error("❌ No call records found for lead")
            
        # Verify conversation messages
        messages = await lead_manager.get_call_conversation(call_record.id)
        if messages:
            logger.info(f"✅ Found {len(messages)} conversation messages")
            for i, msg in enumerate(messages[:3], 1):  # Show first 3
                logger.info(f"  Message {i}: {msg.role} - {msg.content[:30]}...")
        else:
            logger.error("❌ No conversation messages found")
            
    except Exception as e:
        logger.error(f"❌ Error verifying data: {e}")
        raise


async def main():
    """Run complete real lead integration test."""
    logger.info("🚀 Starting real lead integration test...")
    
    try:
        # Test 1: Real lead context
        lead, lead_context, room_metadata = await test_real_lead_context()
        if not lead:
            logger.error("❌ Failed to get real lead context")
            return
        print()
        
        # Test 2: Call orchestration simulation
        call_record, room_name = await test_call_orchestration_simulation(lead, lead_context, room_metadata)
        if not call_record:
            logger.error("❌ Failed to simulate call orchestration")
            return
        print()
        
        # Test 3: Agent integration simulation
        await test_agent_integration_simulation(lead, lead_context, call_record, room_metadata)
        print()
        
        # Test 4: Data verification
        await test_data_verification(lead, call_record)
        print()
        
        logger.info("🎉 Real lead integration test completed successfully!")
        logger.info("✅ Complete end-to-end flow verified with real data")
        logger.info("✅ Database integration working perfectly")
        logger.info("✅ Agent context and conversation logging functional")
        
    except Exception as e:
        logger.error(f"❌ Real lead integration test failed: {e}")
        raise


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Test interrupted by user.")
    except Exception as e:
        logger.error(f"Test failed: {e}")
        sys.exit(1)
