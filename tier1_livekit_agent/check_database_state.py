#!/usr/bin/env python3
"""
Check the current state of all database tables after a call.
"""

import asyncio
import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from shared.database.supabase_client import supabase_client

async def check_database_state():
    """Check the current state of all database tables."""
    try:
        print("🔄 Initializing database connection...")
        await supabase_client.connect()
        
        print("\n🔍 Checking database state after call...")
        
        # Check leads table
        print("\n📋 LEADS TABLE:")
        leads_response = supabase_client.client.table("leads").select("*").execute()
        if leads_response.data:
            for lead in leads_response.data:
                print(f"   - {lead['name']} ({lead['phone']}) - Status: {lead['status']} - Client: {lead['client_id']}")
        else:
            print("   ❌ No leads found")
        
        # Check calls table
        print("\n📞 CALLS TABLE:")
        calls_response = supabase_client.client.table("calls").select("*").order("created_at", desc=True).limit(5).execute()
        if calls_response.data:
            for call in calls_response.data:
                print(f"   - Call {call['id'][:8]}... | Lead: {call['lead_id'][:8] if call['lead_id'] else 'None'} | Client: {call['client_id'][:8] if call['client_id'] else 'None'} | Outcome: {call.get('outcome', 'N/A')} | Room: {call.get('room_name', 'N/A')}")
        else:
            print("   ❌ No calls found")
        
        # Check sessions table
        print("\n🔄 SESSIONS TABLE:")
        sessions_response = supabase_client.client.table("sessions").select("*").order("created_at", desc=True).limit(5).execute()
        if sessions_response.data:
            for session in sessions_response.data:
                print(f"   - Session {session['session_id'][:8]}... | Lead: {session['lead_id'][:8] if session['lead_id'] else 'None'} | Call: {session['call_id'][:8] if session['call_id'] else 'None'} | Client: {session['client_id'][:8] if session['client_id'] else 'None'} | State: {session.get('state', 'N/A')}")
        else:
            print("   ❌ No sessions found")
        
        # Check conversation_messages table
        print("\n💬 CONVERSATION_MESSAGES TABLE:")
        try:
            messages_response = supabase_client.client.table("conversation_messages").select("*").limit(10).execute()
            if messages_response.data:
                for msg in messages_response.data:
                    print(f"   - {msg['role']}: {msg['content'][:50]}... | Call: {msg['call_id'][:8] if msg['call_id'] else 'None'} | Client: {msg['client_id'][:8] if msg['client_id'] else 'None'}")
            else:
                print("   ❌ No conversation messages found")
        except Exception as e:
            print(f"   ❌ Error accessing conversation_messages: {e}")
        
        # Check client_metrics table
        print("\n📊 CLIENT_METRICS TABLE:")
        metrics_response = supabase_client.client.table("client_metrics").select("*").order("metric_date", desc=True).limit(5).execute()
        if metrics_response.data:
            for metric in metrics_response.data:
                print(f"   - Date: {metric['metric_date']} | Client: {metric['client_id'][:8]} | Calls: {metric.get('total_calls', 0)} | Success: {metric.get('successful_calls', 0)} | Leads: {metric.get('leads_generated', 0)} | Conversions: {metric.get('conversions', 0)}")
        else:
            print("   ❌ No client metrics found")
        
        # Check audit_logs table
        print("\n📝 AUDIT_LOGS TABLE:")
        audit_response = supabase_client.client.table("audit_logs").select("*").order("created_at", desc=True).limit(5).execute()
        if audit_response.data:
            for audit in audit_response.data:
                print(f"   - {audit['action']} | Entity: {audit['entity_type']} | Client: {audit['client_id'][:8]} | User: {audit.get('user_email', 'N/A')}")
        else:
            print("   ❌ No audit logs found")
        
    except Exception as e:
        print(f"❌ Error checking database state: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(check_database_state())
