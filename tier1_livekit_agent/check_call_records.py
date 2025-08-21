#!/usr/bin/env python3
"""
Script to check call records in the database.
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import db_manager, lead_manager


async def check_call_records():
    """Check call records in the database."""
    
    print("🔧 Initializing database connections...")
    await db_manager.initialize()
    await lead_manager.initialize()
    
    try:
        if db_manager.supabase_client and db_manager.supabase_client.client:
            print("🔍 Checking call records...")
            
            # Get all call records
            response = db_manager.supabase_client.client.table("calls").select("*").order("created_at", desc=True).execute()
            calls = response.data or []
            
            print(f"\n📋 Found {len(calls)} call records:")
            
            for call in calls:
                lead_id = call.get('lead_id')
                room_name = call.get('room_name')
                call_type = call.get('call_type', 'unknown')
                outcome = call.get('outcome', 'unknown')
                started_at = call.get('started_at', 'unknown')
                ended_at = call.get('ended_at', 'unknown')
                duration = call.get('duration_seconds', 'unknown')
                agent_name = call.get('agent_name', 'unknown')
                
                print(f"   📞 Call ID: {call.get('id', 'unknown')}")
                print(f"      Lead ID: {lead_id}")
                print(f"      Room: {room_name}")
                print(f"      Type: {call_type}")
                print(f"      Outcome: {outcome}")
                print(f"      Agent: {agent_name}")
                print(f"      Started: {started_at}")
                print(f"      Ended: {ended_at}")
                print(f"      Duration: {duration} seconds")
                print(f"      Summary: {call.get('summary', 'No summary')}")
                print()
            
            # Get conversation messages
            print("🔍 Checking conversation messages...")
            msg_response = db_manager.supabase_client.client.table("conversation_messages").select("*").order("timestamp", desc=True).execute()
            messages = msg_response.data or []
            
            print(f"\n💬 Found {len(messages)} conversation messages:")
            
            for msg in messages[:10]:  # Show last 10 messages
                call_id = msg.get('call_id', 'unknown')
                role = msg.get('role', 'unknown')
                content = msg.get('content', 'No content')
                timestamp = msg.get('timestamp', 'unknown')
                
                print(f"   💭 Call: {call_id}")
                print(f"      Role: {role}")
                print(f"      Content: {content[:100]}{'...' if len(content) > 100 else ''}")
                print(f"      Time: {timestamp}")
                print()
        
    except Exception as e:
        print(f"❌ Error checking call records: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await db_manager.shutdown()


async def main():
    """Main function to check call records."""
    
    print("🚀 Checking Call Records and Conversation Messages")
    print("=" * 60)
    
    await check_call_records()


if __name__ == "__main__":
    asyncio.run(main())
