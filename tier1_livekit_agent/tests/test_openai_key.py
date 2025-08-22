#!/usr/bin/env python3
"""
Script to test OpenAI API key validity.
"""

import os
import asyncio
from openai import AsyncOpenAI

async def test_openai_key():
    """Test if the OpenAI API key is valid."""
    
    api_key = os.getenv('OPENAI_API_KEY')
    
    if not api_key:
        print("❌ OPENAI_API_KEY environment variable not set")
        return False
    
    print(f"🔑 Testing OpenAI API key: {api_key[:20]}...")
    
    try:
        # Create OpenAI client
        client = AsyncOpenAI(api_key=api_key)
        
        # Test with a simple completion
        response = await client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "user", "content": "Say 'Hello, this is a test!'"}
            ],
            max_tokens=50
        )
        
        print("✅ OpenAI API key is valid!")
        print(f"Response: {response.choices[0].message.content}")
        return True
        
    except Exception as e:
        print(f"❌ OpenAI API key test failed: {e}")
        return False

async def main():
    """Main function."""
    print("🚀 Testing OpenAI API Key")
    print("=" * 50)
    
    success = await test_openai_key()
    
    print("=" * 50)
    if success:
        print("✅ OpenAI API key is working!")
    else:
        print("❌ OpenAI API key needs to be fixed.")
        print("Please check:")
        print("1. The API key is correct")
        print("2. The API key has sufficient credits")
        print("3. The API key has the required permissions")

if __name__ == "__main__":
    asyncio.run(main())
