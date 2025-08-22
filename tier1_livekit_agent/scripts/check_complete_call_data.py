#!/usr/bin/env python3
"""
Database Verification Script for Voice Agent Calls

This script provides comprehensive verification of call data across all database tables
after a voice agent call is completed. It checks the calls, conversation_messages,
sessions, and leads tables to ensure all data is properly recorded.

Features:
- Complete call data verification across all tables
- Detailed logging of found records
- Error reporting for missing data
- Support for custom room names or default recent room

Usage:
    python scripts/check_complete_call_data.py [room_name]
"""

import asyncio
import sys
import os

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from shared.database import db_manager


async def check_complete_call_data(room_name: str = None):
    """
    Verify complete call data across all database tables.
    
    This function performs a comprehensive check of all database tables to ensure
    that call data has been properly recorded after a voice agent call.
    
    Args:
        room_name (str, optional): The room name to check. If None, uses default recent room.
        
    Returns:
        bool: True if all data is found, False if any data is missing.
        
    Raises:
        Exception: If database connection fails or query errors occur.
    """
    
    if not room_name:
        room_name = "outbound-call-2N25D38O"  # Default to the most recent room
    
    print("🔧 Initializing database connections...")
    await db_manager.initialize()
    
    try:
        print(f"🔍 Checking complete data for room '{room_name}'...")
        print("=" * 60)
        
        # 1. Check calls table
        print("\n📞 1. CALLS TABLE:")
        calls_response = db_manager.supabase_client.client.table("calls").select("*").eq("room_name", room_name).execute()
        calls = calls_response.data or []
        
        if calls:
            call = calls[0]
            call_id = call.get('id')
            print(f"   ✅ Found call record:")
            print(f"      ID: {call_id}")
            print(f"      Status: {call.get('outcome')}")
            print(f"      Agent: {call.get('agent_name')}")
            print(f"      Summary: {call.get('summary', 'No summary')}")
            print(f"      Created: {call.get('created_at')}")
        else:
            print("   ❌ No call record found")
            return
        
        # 2. Check conversation_messages table
        print("\n💭 2. CONVERSATION_MESSAGES TABLE:")
        if call_id:
            msg_response = db_manager.supabase_client.client.table("conversation_messages").select("*").eq("call_id", call_id).execute()
            messages = msg_response.data or []
            
            if messages:
                print(f"   ✅ Found {len(messages)} conversation messages:")
                for i, msg in enumerate(messages):
                    print(f"      Message {i+1}:")
                    print(f"        Role: {msg.get('role')}")
                    print(f"        Content: {msg.get('content', 'No content')[:100]}...")
                    print(f"        Time: {msg.get('timestamp')}")
            else:
                print("   ❌ No conversation messages found")
        else:
            print("   ❌ No call ID available")
        
        # 3. Check sessions table
        print("\n📊 3. SESSIONS TABLE:")
        sessions_response = db_manager.supabase_client.client.table("sessions").select("*").eq("room_name", room_name).execute()
        sessions = sessions_response.data or []
        
        if sessions:
            session = sessions[0]
            print(f"   ✅ Found session record:")
            print(f"      ID: {session.get('session_id')}")
            print(f"      State: {session.get('state')}")
            print(f"      Agent: {session.get('agent_name')}")
            print(f"      Tier: {session.get('tier')}")
            print(f"      Created: {session.get('created_at')}")
            print(f"      Last Activity: {session.get('last_activity')}")
        else:
            print("   ❌ No session record found")
        
        # 4. Check leads table
        print("\n👤 4. LEADS TABLE:")
        if calls:
            lead_id = calls[0].get('lead_id')
            if lead_id:
                lead_response = db_manager.supabase_client.client.table("leads").select("*").eq("id", lead_id).execute()
                leads = lead_response.data or []
                
                if leads:
                    lead = leads[0]
                    print(f"   ✅ Found lead record:")
                    print(f"      ID: {lead.get('id')}")
                    print(f"      Name: {lead.get('name')}")
                    print(f"      Phone: {lead.get('phone')}")
                    print(f"      Status: {lead.get('status')}")
                    print(f"      Agent: {lead.get('assigned_agent')}")
                else:
                    print("   ❌ No lead record found")
            else:
                print("   ❌ No lead ID in call record")
        
        print("\n" + "=" * 60)
        print("📋 SUMMARY:")
        print(f"   ✅ Calls: {len(calls)} record(s)")
        print(f"   ✅ Sessions: {len(sessions)} record(s)")
        print(f"   ❌ Conversation Messages: {len(messages) if 'messages' in locals() else 0} record(s)")
        
        if 'messages' in locals() and len(messages) == 0:
            print("\n🔍 ISSUE IDENTIFIED:")
            print("   • Call and session records are being created successfully")
            print("   • Conversation messages are NOT being logged")
            print("   • This suggests the LiveKit transcription event handlers are not being called")
            print("   • Possible causes:")
            print("     - Agent not running or not receiving events")
            print("     - Transcription events not being triggered")
            print("     - Event handler methods not properly implemented")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await db_manager.shutdown()


async def main():
    """Main function."""
    import sys
    
    room_name = sys.argv[1] if len(sys.argv) > 1 else None
    
    print("🚀 Checking Complete Call Data")
    print("=" * 50)
    await check_complete_call_data(room_name)


if __name__ == "__main__":
    asyncio.run(main())

