#!/usr/bin/env python3
"""
Vector Service for Gemini Embeddings + pgvector
Handles embedding generation and vector similarity search using Google's API.
"""

import asyncio
import logging
import os
from typing import List, Optional, Dict, Any
import google.generativeai as genai

logger = logging.getLogger(__name__)

class GeminiVectorService:
    """Service for generating and managing vector embeddings using Gemini."""
    
    def __init__(self):
        self.gemini_api_key = os.getenv("GEMINI_API_KEY")
        if not self.gemini_api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")
        
        # Configure Gemini
        genai.configure(api_key=self.gemini_api_key)
        
        # Use gemini-embedding-001 model (768 dimensions)
        self.embedding_model = "gemini-embedding-001"
        self.embedding_dimensions = 768  # Will be updated after first embedding
        
        logger.info(f"🚀 Initialized Gemini Vector Service with {self.embedding_model}")
    
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a text string using Gemini."""
        try:
            # Clean text for optimal embedding
            cleaned_text = self._clean_text_for_embedding(text)
            
            # Generate embedding using Gemini
            response = await asyncio.to_thread(
                genai.embed_content,
                model=self.embedding_model,
                content=cleaned_text,
                task_type="RETRIEVAL_QUERY"  # For search queries
            )
            
            embedding = response["embedding"]
            
            # Slice embedding to 768 dimensions for optimal performance
            # Gemini's MRL design allows safe dimension reduction
            optimal_dimensions = 768
            if len(embedding) > optimal_dimensions:
                embedding = embedding[:optimal_dimensions]
                logger.info(f"✂️ Sliced embedding from {len(embedding) + (len(embedding) - optimal_dimensions)} to {optimal_dimensions} dimensions")
            
            # Update dimensions if this is the first embedding
            if self.embedding_dimensions != len(embedding):
                self.embedding_dimensions = len(embedding)
                logger.info(f"🔄 Updated embedding dimensions to {self.embedding_dimensions}")
            
            logger.debug(f"✅ Generated embedding: {len(embedding)} dimensions")
            return embedding
            
        except Exception as e:
            logger.error(f"❌ Error generating embedding: {e}")
            raise
    
    async def generate_embeddings_batch(self, texts: List[str], task_type: str = "RETRIEVAL_DOCUMENT") -> List[List[float]]:
        """Generate embeddings for multiple texts efficiently."""
        try:
            # Clean texts
            cleaned_texts = [self._clean_text_for_embedding(text) for text in texts]
            
            # Generate embeddings in batch
            response = await asyncio.to_thread(
                genai.embed_content,
                model=self.embedding_model,
                content=cleaned_texts,
                task_type=task_type  # RETRIEVAL_DOCUMENT for stored content
            )
            
            embeddings = response["embedding"]
            
            # Slice all embeddings to 768 dimensions for optimal performance
            optimal_dimensions = 768
            sliced_embeddings = []
            
            for i, embedding in enumerate(embeddings):
                if len(embedding) > optimal_dimensions:
                    sliced_embedding = embedding[:optimal_dimensions]
                    sliced_embeddings.append(sliced_embedding)
                else:
                    sliced_embeddings.append(embedding)
            
            logger.info(f"✅ Generated {len(sliced_embeddings)} embeddings in batch (sliced to {optimal_dimensions} dimensions)")
            return sliced_embeddings
            
        except Exception as e:
            logger.error(f"❌ Error generating batch embeddings: {e}")
            raise
    
    async def generate_document_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings specifically for documents to be stored."""
        return await self.generate_embeddings_batch(texts, "RETRIEVAL_DOCUMENT")
    
    async def generate_query_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings specifically for search queries."""
        return await self.generate_embeddings_batch(texts, "RETRIEVAL_QUERY")
    
    def _clean_text_for_embedding(self, text: str) -> str:
        """Clean text for optimal embedding generation."""
        if not text:
            return ""
        
        # Remove extra whitespace
        cleaned = " ".join(text.split())
        
        # Truncate to reasonable length (Gemini handles up to 2048 tokens)
        max_length = 1500  # Conservative limit for embeddings
        if len(cleaned) > max_length:
            cleaned = cleaned[:max_length] + "..."
        
        return cleaned
    
    def get_embedding_dimensions(self) -> int:
        """Get the number of dimensions for embeddings."""
        return self.embedding_dimensions
    
    async def test_embedding_generation(self) -> bool:
        """Test if embedding generation is working."""
        try:
            test_text = "This is a test for embedding generation."
            embedding = await self.generate_embedding(test_text)
            
            if len(embedding) == self.embedding_dimensions:
                logger.info("✅ Embedding generation test successful")
                return True
            else:
                logger.error(f"❌ Expected {self.embedding_dimensions} dimensions, got {len(embedding)}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Embedding generation test failed: {e}")
            return False

# Global instance for easy access
_gemini_vector_service = None

async def get_gemini_vector_service() -> GeminiVectorService:
    """Get or create the global Gemini vector service instance."""
    global _gemini_vector_service
    
    if _gemini_vector_service is None:
        _gemini_vector_service = GeminiVectorService()
    
    return _gemini_vector_service

async def close_gemini_vector_service():
    """Close the global Gemini vector service instance."""
    global _gemini_vector_service
    _gemini_vector_service = None
