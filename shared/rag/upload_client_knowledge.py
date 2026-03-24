#!/usr/bin/env python3
"""
Client Knowledge Upload Tool
Upload and process PDF documents to populate client knowledge bases.
This is a shared tool independent of voice agent tiers.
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
from shared.rag.knowledge_processor import upload_pdf_and_populate_knowledge
from shared.database import client_manager

async def upload_client_knowledge(pdf_path: str, company_name: str, client_id: str = None):
    """Upload and process PDF for client knowledge base."""
    print("📚 Client Knowledge Upload Tool")
    print("=" * 50)
    
    try:
        # Validate PDF file
        if not os.path.exists(pdf_path):
            print(f"❌ PDF file not found: {pdf_path}")
            return False
        
        if not pdf_path.lower().endswith('.pdf'):
            print(f"❌ File must be a PDF: {pdf_path}")
            return False
        
        print(f"📄 Found PDF file: {pdf_path}")
        
        # If client_id not provided, get from company name
        if not client_id:
            print(f"🔍 Looking up client by company name: {company_name}")
            
            client_mgr = client_manager
            await client_mgr.initialize()
            
            # Search for client by company name
            clients = await client_mgr.list_active_clients()
            matching_client = None
            
            for client in clients:
                if client.company_name.lower() == company_name.lower():
                    matching_client = client
                    break
            
            if not matching_client:
                print(f"❌ No client found with company name: {company_name}")
                print("\nAvailable clients:")
                for client in clients:
                    print(f"  - {client.company_name} (ID: {client.id})")
                return False
            
            client_id = matching_client.id
            print(f"✅ Found client: {matching_client.company_name} (ID: {client_id})")
            await client_mgr.close()
        
        # Process PDF and populate knowledge base
        print(f"\n🚀 Starting PDF processing for {company_name}...")
        result = await upload_pdf_and_populate_knowledge(
            pdf_path=pdf_path,
            company_name=company_name,
            client_id=client_id
        )
        
        if result["success"]:
            print(f"✅ Knowledge base population completed successfully!")
            print(f"   Company: {result['company_name']}")
            print(f"   Total entries stored: {result['total_entries_stored']}")
            print(f"   Processing time: {result['processing_time']}")
            
            # Show Tier 1 summary
            print(f"\n📝 Tier 1 Summary Generated:")
            print("-" * 40)
            summary = result['tier1_summary']
            print(summary[:300] + "..." if len(summary) > 300 else summary)
            
            print(f"\n🎉 Knowledge base is now ready for voice agents!")
            print(f"   - Tier 1 summary loaded at session start")
            print(f"   - Tier 2 knowledge available via RAG during calls")
            
            return True
            
        else:
            print(f"❌ Knowledge base population failed: {result.get('error', 'Unknown error')}")
            return False
        
    except Exception as e:
        print(f"❌ Error during knowledge upload: {e}")
        import traceback
        traceback.print_exc()
        return False

async def list_clients():
    """List all available clients."""
    print("📋 Available Clients")
    print("=" * 30)
    
    try:
        client_mgr = client_manager
        await client_mgr.initialize()
        
        clients = await client_mgr.list_active_clients()
        
        if not clients:
            print("❌ No clients found.")
            return
        
        for i, client in enumerate(clients, 1):
            print(f"{i}. {client.company_name}")
            print(f"   ID: {client.id}")
            print(f"   Domain: {client.domain}")
            print(f"   Status: {client.status}")
            print()
        
        await client_mgr.close()
        
    except Exception as e:
        print(f"❌ Error listing clients: {e}")

async def check_knowledge_base(client_id: str):
    """Check existing knowledge base for a client."""
    print(f"🔍 Checking Knowledge Base for Client {client_id}")
    print("=" * 50)
    
    try:
        client_mgr = client_manager
        await client_mgr.initialize()
        
        # Get client info
        clients = await client_mgr.list_active_clients()
        client = None
        
        for c in clients:
            if c.id == client_id:
                client = c
                break
        
        if not client:
            print(f"❌ Client not found: {client_id}")
            return
        
        print(f"📋 Client: {client.company_name}")
        
        # Search for knowledge entries
        results = await client_mgr.search_knowledge_base(
            client_id=client_id,
            query="",  # Empty query to get all entries
            limit=100
        )
        
        if not results:
            print("❌ No knowledge entries found.")
            return
        
        print(f"✅ Found {len(results)} knowledge entries:")
        print()
        
        # Group by content type
        by_type = {}
        for entry in results:
            content_type = entry.content_type
            if content_type not in by_type:
                by_type[content_type] = []
            by_type[content_type].append(entry)
        
        for content_type, entries in by_type.items():
            print(f"📚 {content_type.upper()} ({len(entries)} entries):")
            for entry in entries:
                print(f"   - {entry.title}")
                if entry.content_type == "quick_summary":
                    print(f"     {entry.content[:100]}...")
            print()
        
        await client_mgr.close()
        
    except Exception as e:
        print(f"❌ Error checking knowledge base: {e}")

def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(description="Upload client knowledge from PDF documents")
    
    parser.add_argument("--pdf", help="Path to PDF file")
    parser.add_argument("--company", help="Company name")
    parser.add_argument("--client-id", help="Client ID (optional, will lookup by company name)")
    parser.add_argument("--list-clients", action="store_true", help="List all available clients")
    parser.add_argument("--check", help="Check knowledge base for client ID")
    
    args = parser.parse_args()
    
    if args.list_clients:
        asyncio.run(list_clients())
    elif args.check:
        asyncio.run(check_knowledge_base(args.check))
    elif args.pdf and args.company:
        success = asyncio.run(upload_client_knowledge(
            pdf_path=args.pdf,
            company_name=args.company,
            client_id=args.client_id
        ))
        sys.exit(0 if success else 1)
    else:
        print("📚 Client Knowledge Upload Tool")
        print("=" * 50)
        print()
        print("Usage:")
        print("  Upload PDF:")
        print("    python upload_client_knowledge.py --pdf path/to/file.pdf --company 'Company Name'")
        print()
        print("  List clients:")
        print("    python upload_client_knowledge.py --list-clients")
        print()
        print("  Check knowledge base:")
        print("    python upload_client_knowledge.py --check <client-id>")
        print()
        print("Examples:")
        print("  python upload_client_knowledge.py --pdf business_doc.pdf --company 'TechCorp Solutions'")
        print("  python upload_client_knowledge.py --list-clients")
        print("  python upload_client_knowledge.py --check 123e4567-e89b-12d3-a456-426614174000")

if __name__ == "__main__":
    main()
