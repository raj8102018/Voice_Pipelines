#!/usr/bin/env python3
"""
Comprehensive database schema audit to identify all tables and check for redundancy
"""

import sys
import os
import asyncio
from datetime import datetime

# Add the parent directory to the path to import shared modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from shared.database import db_manager

async def audit_database_schema():
    """Audit the complete database schema to identify all tables and check for redundancy"""
    print("🔍 Comprehensive Database Schema Audit")
    print("=" * 70)
    
    try:
        # Initialize database connections
        print("📡 Connecting to database...")
        await db_manager.initialize()
        
        # Get all tables in the public schema
        print("\n📋 Discovering all tables in public schema...")
        try:
            # Query information_schema to get all tables
            result = db_manager.supabase_client.client.rpc(
                'exec_sql', 
                {'sql': "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' ORDER BY table_name;"}
            ).execute()
            
            if hasattr(result, 'data') and result.data:
                all_tables = [row['table_name'] for row in result.data]
            else:
                # Fallback: try to get tables by attempting to access them
                all_tables = []
                known_tables = [
                    'agents', 'audit_logs', 'calls', 'client_configurations', 
                    'client_knowledge_base', 'client_metrics', 'clients', 
                    'consent_logs', 'conversation_messages', 'leads', 'sessions', 'tool_calls'
                ]
                for table in known_tables:
                    try:
                        test_result = db_manager.supabase_client.client.table(table).select('*').limit(1).execute()
                        all_tables.append(table)
                    except:
                        pass
        except Exception as e:
            print(f"⚠️  Could not query information_schema: {e}")
            # Fallback to known tables
            all_tables = [
                'agents', 'audit_logs', 'calls', 'client_configurations', 
                'client_knowledge_base', 'client_metrics', 'clients', 
                'consent_logs', 'conversation_messages', 'leads', 'sessions', 'tool_calls'
            ]
        
        print(f"📊 Found {len(all_tables)} tables in public schema")
        
        # Categorize tables
        print("\n🏗️  Table Analysis:")
        print("-" * 50)
        
        # Core multi-tenant tables (essential)
        core_tables = {
            'clients': 'Core multi-tenancy foundation',
            'agents': 'Agent management with client association',
            'leads': 'Lead management with client association',
            'calls': 'Call records with enhanced analytics',
            'sessions': 'Session tracking with client association',
            'conversation_messages': 'Message storage with vector embeddings'
        }
        
        # New multi-tenant feature tables
        feature_tables = {
            'client_knowledge_base': 'RAG support and knowledge management',
            'tool_calls': 'Tool usage tracking and observability',
            'client_configurations': 'Feature flags and integrations',
            'audit_logs': 'Compliance and audit trail',
            'client_metrics': 'Performance analytics per client'
        }
        
        # Legacy/utility tables
        utility_tables = {
            'consent_logs': 'Consent tracking for compliance'
        }
        
        # Check each table
        essential_tables = []
        feature_tables_found = []
        utility_tables_found = []
        unknown_tables = []
        
        for table in all_tables:
            if table in core_tables:
                essential_tables.append(table)
                print(f"✅ {table:25} - {core_tables[table]}")
            elif table in feature_tables:
                feature_tables_found.append(table)
                print(f"🚀 {table:25} - {feature_tables[table]}")
            elif table in utility_tables:
                utility_tables_found.append(table)
                print(f"🔧 {table:25} - {utility_tables[table]}")
            else:
                unknown_tables.append(table)
                print(f"❓ {table:25} - UNKNOWN PURPOSE")
        
        # Summary
        print("\n" + "=" * 70)
        print("📊 SCHEMA AUDIT SUMMARY:")
        print(f"   Essential Tables: {len(essential_tables)} ✅")
        print(f"   Feature Tables:  {len(feature_tables_found)} 🚀")
        print(f"   Utility Tables:  {len(utility_tables_found)} 🔧")
        print(f"   Unknown Tables:  {len(unknown_tables)} ❓")
        
        if unknown_tables:
            print(f"\n⚠️  UNKNOWN TABLES DETECTED:")
            for table in unknown_tables:
                print(f"   - {table}")
            print("   These tables may be redundant or from previous versions.")
        
        # Check for any missing essential tables
        missing_core = set(core_tables.keys()) - set(essential_tables)
        if missing_core:
            print(f"\n❌ MISSING ESSENTIAL TABLES:")
            for table in missing_core:
                print(f"   - {table}")
        
        # Check for any missing feature tables
        missing_features = set(feature_tables.keys()) - set(feature_tables_found)
        if missing_features:
            print(f"\n⚠️  MISSING FEATURE TABLES:")
            for table in missing_features:
                print(f"   - {table}")
        
        print("\n🎯 RECOMMENDATIONS:")
        if not unknown_tables and not missing_core:
            print("   ✅ Your schema is clean and complete!")
        if unknown_tables:
            print("   🧹 Consider removing unknown tables if they're not needed")
        if missing_core:
            print("   🔧 Missing core tables need to be created")
        
    except Exception as e:
        print(f"❌ Error during audit: {e}")
    finally:
        # Clean up
        try:
            await db_manager.shutdown()
        except:
            pass

if __name__ == "__main__":
    asyncio.run(audit_database_schema())
