#!/usr/bin/env python3
"""
Test RAG integration with the voice agent.
This script tests the RAG context injection without starting a full LiveKit session.
"""

import asyncio
import sys
import os
from pathlib import Path

# Add the project root to the path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

async def test_rag_integration():
    """Test RAG integration with the voice agent."""
    print("🧪 Testing RAG Integration with Voice Agent")
    print("=" * 60)
    
    try:
        from call_agent import OutboundCaller
        from shared.rag.rag_manager import create_rag_manager
        
        # Test client ID (use Pravidhi AI for testing)
        test_client_id = "210aba2d-63d5-451d-99fb-3445f2afcb65"  # Pravidhi AI client ID
        
        print(f"📋 Testing with client ID: {test_client_id}")
        
        # Create agent instance
        agent = OutboundCaller(lead_context=None)
        agent.client_id = test_client_id
        
        print("✅ Agent created successfully")
        
        # Test RAG initialization
        print("\n🔧 Testing RAG initialization...")
        await agent.initialize_rag()
        
        if agent.rag_manager:
            print("✅ RAG manager initialized successfully")
        else:
            print("❌ RAG manager initialization failed")
            return
        
        # Test RAG context injection
        print("\n🔍 Testing RAG context injection...")
        
        # Simulate user messages
        test_queries = [
            "What services does your company offer?",
            "How can AI agents help my business?",
            "What makes you different from competitors?",
            "Can you explain multi-agent systems?",
            "How do you automate business processes?"
        ]
        
        for i, query in enumerate(test_queries, 1):
            print(f"\n--- Test Query {i} ---")
            print(f"User: {query}")
            
            # Create a mock chat context
            from livekit.agents import ChatContext, ChatMessage
            
            turn_ctx = ChatContext()
            new_message = ChatMessage(role="user", content=[query])  # Content must be a list
            
            # Test the RAG context injection
            try:
                await agent.on_user_turn_completed(turn_ctx, new_message)
                
                # Check if context was injected
                context_messages = [msg for msg in turn_ctx.messages if msg.role == "assistant" and "Company knowledge base context" in msg.content]
                
                if context_messages:
                    print(f"✅ RAG context injected successfully")
                    print(f"📊 Context length: {len(context_messages[0].content)} characters")
                    print(f"📝 Context preview: {context_messages[0].content[:200]}...")
                else:
                    print(f"ℹ️ No RAG context found for this query")
                    
            except Exception as e:
                print(f"❌ Error during RAG context injection: {e}")
                import traceback
                traceback.print_exc()
        
        # Test RAG cleanup
        print("\n🧹 Testing RAG cleanup...")
        await agent.cleanup_rag()
        print("✅ RAG cleanup completed")
        
        print(f"\n🎯 RAG integration testing completed successfully!")
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()

def main():
    """Main function."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        loop.run_until_complete(test_rag_integration())
    finally:
        loop.close()

if __name__ == "__main__":
    main()







