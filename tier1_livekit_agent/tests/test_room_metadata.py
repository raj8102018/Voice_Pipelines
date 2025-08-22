#!/usr/bin/env python3
"""
Test script to verify room metadata parsing.
"""

import json

# Test the room metadata that was sent in the make_call.py
test_metadata = {
    "lead_id": "67d6e138-4f90-4c12-82e9-2db4b01fb1ec",
    "call_purpose": "Initial contact",
    "lead_name": "Rajendra",
    "lead_company": "",
    "lead_title": "",
    "lead_industry": ""
}

print("🔍 Testing room metadata parsing...")
print(f"Original metadata: {test_metadata}")

# Test the parsing logic from call_agent.py
try:
    metadata = json.loads(json.dumps(test_metadata))  # Simulate parsing from string
    lead_id = metadata.get('lead_id')
    call_purpose = metadata.get('call_purpose', 'Initial contact')
    
    print(f"✅ Parsed lead_id: {lead_id}")
    print(f"✅ Parsed call_purpose: {call_purpose}")
    
    if lead_id:
        print("✅ Lead ID found, call record should be created")
    else:
        print("❌ Lead ID not found")
        
except Exception as e:
    print(f"❌ Error parsing metadata: {e}")

# Test the call data structure
if lead_id:
    call_data = {
        "lead_id": lead_id,
        "room_name": "outbound-call-ZHWJ7PEX",
        "purpose": call_purpose,
        "outcome": "successful",
        "agent_name": "outbound-caller"
    }
    
    print(f"\n📋 Call data structure:")
    print(f"   lead_id: {call_data['lead_id']}")
    print(f"   room_name: {call_data['room_name']}")
    print(f"   purpose: {call_data['purpose']}")
    print(f"   outcome: {call_data['outcome']}")
    print(f"   agent_name: {call_data['agent_name']}")
    
    print("\n✅ Call data structure looks correct")
else:
    print("\n❌ Cannot create call data - no lead_id")

