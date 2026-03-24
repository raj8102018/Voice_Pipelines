#!/usr/bin/env python3
"""
Vector Search Setup and Testing Tool
Sets up pgvector, generates embeddings, and tests vector search functionality.
"""

import asyncio
import sys
import os
import argparse
from pathlib import Path

# Add the project root to the path for imports
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

# Now import from the shared package
from shared.rag.rag_manager import create_rag_manager
from shared.database import client_manager

async def setup_vector_search():
    """Set up vector search for all clients."""
    print("🚀 Vector Search Setup Tool")
    print("=" * 50)
    
    try:
        # Initialize RAG manager
        rag_manager = await create_rag_manager()
        
        # Get all clients
        client_mgr = client_manager
        await client_mgr.initialize()
        
        clients = await client_mgr.list_active_clients()
        
        if not clients:
            print("❌ No clients found. Please create a client first.")
            return
        
        print(f"📋 Found {len(clients)} clients")
        
        total_embeddings = 0
        for client in clients:
            print(f"\n🔧 Processing client: {client.company_name}")
            
            # Generate embeddings for this client's knowledge
            result = await rag_manager.generate_embeddings_for_knowledge(client.id)
            
            if result["success"]:
                embeddings_generated = result["embeddings_generated"]
                total_embeddings += embeddings_generated
                
                if embeddings_generated > 0:
                    print(f"✅ Generated {embeddings_generated} embeddings")
                else:
                    print(f"✅ All knowledge entries already have embeddings")
            else:
                print(f"❌ Failed to generate embeddings: {result.get('error', 'Unknown error')}")
        
        print(f"\n🎉 Vector search setup completed!")
        print(f"   Total embeddings generated: {total_embeddings}")
        print(f"   Clients processed: {len(clients)}")
        
        await client_mgr.close()
        await rag_manager.close()
        
    except Exception as e:
        print(f"❌ Error during vector search setup: {e}")
        import traceback
        traceback.print_exc()

async def test_vector_search(client_id: str = None):
    """Test vector search functionality."""
    print("🧪 Vector Search Testing Tool")
    print("=" * 50)
    
    try:
        # Initialize RAG manager
        rag_manager = await create_rag_manager()
        
        # Get client
        client_mgr = client_manager
        await client_mgr.initialize()
        
        if client_id:
            clients = [c for c in await client_mgr.list_active_clients() if c.id == client_id]
            if not clients:
                print(f"❌ Client {client_id} not found")
                return
        else:
            clients = await client_mgr.list_active_clients()
            if not clients:
                print("❌ No clients found")
                return
        
        client = clients[0]
        print(f"📋 Testing with client: {client.company_name}")
        
        # Test queries
        test_queries = [
            "What services do you offer?",
            "How can I get support?",
            "What is your company about?",
            "Tell me about your products",
            "What makes you different from competitors?"
        ]
        
        print(f"\n🔍 Testing vector search with {len(test_queries)} queries...")
        
        for i, query in enumerate(test_queries, 1):
            print(f"\nQuery {i}: '{query}'")
            
            # Test vector search
            start_time = asyncio.get_event_loop().time()
            results = await rag_manager.search_knowledge_with_rag(client.id, query, limit=3)
            end_time = asyncio.get_event_loop().time()
            
            latency = (end_time - start_time) * 1000  # Convert to milliseconds
            
            if results:
                print(f"✅ Found {len(results)} results in {latency:.1f}ms")
                for j, result in enumerate(results[:2], 1):  # Show top 2 results
                    content_preview = result.content[:100] + "..." if len(result.content) > 100 else result.content
                    print(f"   {j}. {result.title}: {content_preview}")
            else:
                print(f"❌ No results found in {latency:.1f}ms")
        
        print(f"\n🎯 Vector search testing completed!")
        
        await client_mgr.close()
        await rag_manager.close()
        
    except Exception as e:
        print(f"❌ Error during vector search testing: {e}")
        import traceback
        traceback.print_exc()

async def check_vector_status():
    """Check the status of vector search setup."""
    print("📊 Vector Search Status Check")
    print("=" * 50)
    
    try:
        # Initialize client manager
        client_mgr = client_manager
        await client_mgr.initialize()
        
        clients = await client_mgr.list_active_clients()
        
        if not clients:
            print("❌ No clients found")
            return
        
        print(f"📋 Found {len(clients)} clients")
        
        for client in clients:
            print(f"\n🔍 Client: {client.company_name}")
            
            # Check embedding statistics
            stats = await client_mgr.get_embedding_stats(client.id)
            
            if stats:
                print(f"   Total entries: {stats[0]['total_entries']}")
                print(f"   With embeddings: {stats[0]['entries_with_embeddings']}")
                print(f"   Without embeddings: {stats[0]['entries_without_embeddings']}")
                
                # Calculate percentage
                total = stats[0]['total_entries']
                with_embeddings = stats[0]['entries_with_embeddings']
                
                if total > 0:
                    percentage = (with_embeddings / total) * 100
                    print(f"   Completion: {percentage:.1f}%")
                    
                    if percentage == 100:
                        print("   ✅ Vector search ready!")
                    elif percentage > 0:
                        print("   🔄 Partially ready")
                    else:
                        print("   ❌ Not ready")
                else:
                    print("   ⚠️ No knowledge entries found")
            else:
                print("   ❌ Could not retrieve statistics")
        
        await client_mgr.close()
        
    except Exception as e:
        print(f"❌ Error checking vector status: {e}")
        import traceback
        traceback.print_exc()

def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(description="Vector Search Setup and Testing Tool")
    
    parser.add_argument("--setup", action="store_true", help="Set up vector search for all clients")
    parser.add_argument("--test", help="Test vector search with specific client ID")
    parser.add_argument("--status", action="store_true", help="Check vector search status")
    
    args = parser.parse_args()
    
    if args.setup:
        asyncio.run(setup_vector_search())
    elif args.test:
        asyncio.run(test_vector_search(args.test))
    elif args.status:
        asyncio.run(check_vector_status())
    else:
        print("🚀 Vector Search Setup and Testing Tool")
        print("=" * 50)
        print()
        print("Usage:")
        print("  Setup vector search:")
        print("    python setup_vector_search.py --setup")
        print()
        print("  Test vector search:")
        print("    python setup_vector_search.py --test <client-id>")
        print()
        print("  Check status:")
        print("    python setup_vector_search.py --status")
        print()
        print("Examples:")
        print("  python setup_vector_search.py --setup")
        print("  python setup_vector_search.py --test 123e4567-e89b-12d3-a456-426614174000")
        print("  python setup_vector_search.py --status")

if __name__ == "__main__":
    main()
