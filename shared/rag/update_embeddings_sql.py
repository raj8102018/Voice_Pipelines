#!/usr/bin/env python3
"""
Script to update the database with generated embeddings using direct SQL.
"""

import asyncio
import sys
from pathlib import Path

# Add the project root to the path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

async def update_embeddings_in_database():
    """Update the database with generated embeddings."""
    print("🚀 Updating Database with Generated Embeddings")
    print("=" * 60)
    
    try:
        from shared.database import client_manager
        from shared.rag.vector_service import get_gemini_vector_service
        
        # Initialize services
        client_mgr = client_manager
        await client_mgr.initialize()
        
        vector_service = await get_gemini_vector_service()
        
        print("✅ Services initialized")
        
        # Get all clients
        clients = await client_mgr.list_active_clients()
        print(f"📋 Found {len(clients)} clients")
        
        total_updated = 0
        
        for client in clients:
            print(f"\n🔧 Processing client: {client.company_name}")
            
            # Get all knowledge entries for this client
            knowledge_entries = await client_mgr.search_knowledge_base(
                client_id=client.id,
                query="",  # Empty query to get all entries
                limit=100
            )
            
            if not knowledge_entries:
                print(f"   ⚠️ No knowledge entries found")
                continue
            
            print(f"   📚 Found {len(knowledge_entries)} knowledge entries")
            
            # Update embeddings for entries
            updated_count = 0
            
            for entry in knowledge_entries:
                try:
                    # Check if entry already has embedding
                    if hasattr(entry, 'embedding') and entry.embedding:
                        print(f"   ✅ Entry '{entry.title}' already has embedding")
                        continue
                    
                    # Generate embedding for the content
                    print(f"   🔄 Generating and storing embedding for: {entry.title}")
                    
                    embedding = await vector_service.generate_embedding(entry.content)
                    
                    if embedding:
                        # Update the database using direct SQL
                        success = update_entry_embedding(
                            client_mgr.supabase_client.client,
                            entry.id,
                            embedding
                        )
                        
                        if success:
                            print(f"   ✅ Stored embedding ({len(embedding)} dimensions)")
                            updated_count += 1
                        else:
                            print(f"   ❌ Failed to store embedding")
                    else:
                        print(f"   ❌ Failed to generate embedding")
                        
                except Exception as e:
                    print(f"   ❌ Error processing entry: {e}")
                    continue
            
            print(f"   🎯 Updated {updated_count} entries with embeddings")
            total_updated += updated_count
        
        print(f"\n🎉 Database update completed!")
        print(f"   Total entries updated: {total_updated}")
        print(f"   Clients processed: {len(clients)}")
        
        await client_mgr.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

def update_entry_embedding(supabase_client, entry_id: str, embedding: list) -> bool:
    """Update a knowledge entry with its embedding using direct SQL."""
    try:
        # Convert embedding list to string format for SQL
        embedding_str = '[' + ','.join(map(str, embedding)) + ']'
        
        # Use the update_knowledge_embedding function we created in SQL
        result = supabase_client.rpc(
            'update_knowledge_embedding',
            {
                'entry_id': entry_id,
                'new_embedding': embedding_str
            }
        ).execute()
        
        return True
        
    except Exception as e:
        print(f"   ❌ SQL update error: {e}")
        return False

def main():
    """Main function."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        loop.run_until_complete(update_embeddings_in_database())
    finally:
        loop.close()

if __name__ == "__main__":
    main()







