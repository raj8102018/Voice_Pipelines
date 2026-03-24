#!/usr/bin/env python3
"""
Simple test script to test the vector service functionality.
"""

import asyncio
import os
import sys
from pathlib import Path

# Add the project root to the path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

async def test_vector_service():
    """Test the vector service."""
    print("🧪 Testing Vector Service...")
    print("=" * 50)
    
    try:
        # Test basic import
        from shared.rag import GeminiVectorService
        print("✅ GeminiVectorService imported successfully")
        
        # Test initialization
        vector_service = GeminiVectorService()
        print("✅ GeminiVectorService initialized successfully")
        
        # Test embedding generation
        test_text = "This is a test query for embedding generation."
        print(f"🔍 Testing with text: '{test_text}'")
        
        embedding = await vector_service.generate_embedding(test_text)
        print(f"✅ Embedding generated successfully")
        print(f"   Dimensions: {len(embedding)}")
        print(f"   First few values: {embedding[:5]}")
        
        # Test batch embedding
        test_texts = [
            "First test document",
            "Second test document", 
            "Third test document"
        ]
        print(f"\n🔍 Testing batch embedding with {len(test_texts)} texts...")
        
        batch_embeddings = await vector_service.generate_document_embeddings(test_texts)
        print(f"✅ Batch embeddings generated successfully")
        print(f"   Number of embeddings: {len(batch_embeddings)}")
        print(f"   Each embedding dimensions: {len(batch_embeddings[0])}")
        
        print("\n🎉 Vector service test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Error testing vector service: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main test function."""
    print("🚀 Vector Service Test")
    print("=" * 50)
    
    # Check environment variables
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        print(f"✅ GEMINI_API_KEY found: {gemini_key[:10]}...")
    else:
        print("❌ GEMINI_API_KEY not found in environment")
        return 1
    
    # Run async test
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    try:
        success = loop.run_until_complete(test_vector_service())
        return 0 if success else 1
    finally:
        loop.close()

if __name__ == "__main__":
    sys.exit(main())







