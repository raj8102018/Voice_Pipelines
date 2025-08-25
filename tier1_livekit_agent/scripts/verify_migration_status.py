#!/usr/bin/env python3
"""
Simple verification script to check multi-tenant migration status
"""

import sys
import os
import asyncio
from datetime import datetime

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from shared.database import db_manager
from shared.database.client_manager import client_manager

async def verify_migration_status():
    """Verify the current state of the multi-tenant migration"""
    print("🔍 Verifying Multi-Tenant Migration Status...")
    print("=" * 60)
    
    try:
        # Initialize database connections
        print("📡 Connecting to database...")
        await db_manager.initialize()
        
        # Check if clients table exists and has data
        print("\n📋 Checking clients table...")
        try:
            clients = db_manager.supabase_client.client.table('clients').select('*').execute()
            if clients.data:
                print(f"✅ Clients table exists with {len(clients.data)} client(s)")
                for client in clients.data:
                    print(f"   - {client['name']} ({client['domain']}) - {client['status']}")
            else:
                print("⚠️  Clients table exists but is empty")
        except Exception as e:
            print(f"❌ Error accessing clients table: {e}")
        
        # Check if client_id columns exist in existing tables
        print("\n🔗 Checking client_id columns...")
        tables_to_check = ['agents', 'leads', 'calls', 'sessions', 'conversation_messages']
        
        for table_name in tables_to_check:
            try:
                # Try to get a sample record to see the structure
                result = db_manager.supabase_client.client.table(table_name).select('*').limit(1).execute()
                if result.data:
                    columns = list(result.data[0].keys())
                    if 'client_id' in columns:
                        print(f"✅ {table_name}: client_id column exists")
                    else:
                        print(f"❌ {table_name}: client_id column missing")
                else:
                    print(f"⚠️  {table_name}: table exists but no data to check")
            except Exception as e:
                print(f"❌ Error checking {table_name}: {e}")
        
        # Check for new multi-tenant tables
        print("\n🏗️  Checking new multi-tenant tables...")
        new_tables = [
            'client_knowledge_base',
            'tool_calls', 
            'client_configurations',
            'audit_logs',
            'client_metrics'
        ]
        
        for table_name in new_tables:
            try:
                result = db_manager.supabase_client.client.table(table_name).select('*').limit(1).execute()
                print(f"✅ {table_name}: table exists and accessible")
            except Exception as e:
                print(f"❌ {table_name}: {e}")
        
        # Check for enhanced columns in calls table
        print("\n📝 Checking enhanced columns in calls table...")
        try:
            result = db_manager.supabase_client.client.table('calls').select('*').limit(1).execute()
            if result.data:
                columns = list(result.data[0].keys())
                enhanced_columns = ['full_transcript', 'conversation_summary', 'sentiment_score', 'intent_detected']
                for col in enhanced_columns:
                    if col in columns:
                        print(f"✅ {col}: column exists")
                    else:
                        print(f"❌ {col}: column missing")
            else:
                print("⚠️  Calls table exists but no data to check")
        except Exception as e:
            print(f"❌ Error checking calls table: {e}")
        
        # Check for embedding column in conversation_messages
        print("\n🧠 Checking embedding column...")
        try:
            result = db_manager.supabase_client.client.table('conversation_messages').select('*').limit(1).execute()
            if result.data:
                columns = list(result.data[0].keys())
                if 'embedding' in columns:
                    print("✅ embedding: column exists")
                else:
                    print("❌ embedding: column missing")
            else:
                print("⚠️  Conversation_messages table exists but no data to check")
        except Exception as e:
            print(f"❌ Error checking conversation_messages table: {e}")
        
        print("\n" + "=" * 60)
        print("🎯 Migration Status Summary:")
        print("   - If most items show ✅, your migration is complete!")
        print("   - If you see ❌ items, those parts may need attention")
        print("   - The verification script was confused by existing data")
        
    except Exception as e:
        print(f"❌ Error during verification: {e}")
    finally:
        # Clean up
        try:
            await db_manager.shutdown()
        except:
            pass

if __name__ == "__main__":
    asyncio.run(verify_migration_status())
