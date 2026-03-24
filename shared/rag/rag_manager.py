#!/usr/bin/env python3
"""
Shared RAG Manager
Handles real-time knowledge retrieval for voice agents across all tiers.
This is the inference engine used during calls.
"""

import asyncio
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime

from ..database import client_manager
from ..models.client import ClientKnowledgeBase
from .vector_service import get_gemini_vector_service, GeminiVectorService

logger = logging.getLogger(__name__)

class SharedRAGManager:
    """Shared RAG manager for real-time knowledge retrieval during voice calls."""
    
    def __init__(self):
        self.client_mgr = None
        self.vector_service = None
        
    async def initialize(self):
        """Initialize the RAG manager."""
        try:
            from ..database.client_manager import ClientManager
            from ..database import db_manager
            
            # Initialize database connections directly
            await db_manager.initialize()
            
            # Create client manager with existing connections
            self.client_mgr = ClientManager()
            self.client_mgr.redis_client = db_manager.redis_client
            self.client_mgr.supabase_client = db_manager.supabase_client
            
            # Initialize vector service
            self.vector_service = await get_gemini_vector_service()
            
            logger.info("✅ Shared RAG Manager initialized with optimized vector search")
            
        except Exception as e:
            logger.error(f"❌ Failed to initialize Shared RAG Manager: {e}")
            raise
    
    async def get_client_knowledge_summary(self, client_id: str) -> Optional[str]:
        """Get the quick summary for a client (Tier 1) - loaded at session start."""
        try:
            results = await self.client_mgr.search_knowledge_base(
                client_id=client_id,
                query="quick summary",
                limit=1
            )
            
            if results:
                logger.info(f"✅ Loaded Tier 1 summary for client {client_id}")
                return results[0].content
            else:
                logger.warning(f"⚠️ No Tier 1 summary found for client {client_id}")
                return None
                
        except Exception as e:
            logger.error(f"❌ Error getting client knowledge summary: {e}")
            return None
    
    async def search_knowledge_with_rag(
        self, 
        client_id: str, 
        query: str, 
        limit: int = 3
    ) -> List[Dict[str, Any]]:
        """Enhanced RAG search with intelligent ranking for real-time inference."""
        try:
            logger.info(f"🚀 RAG Manager: search_knowledge_with_rag called with client_id: {client_id}, query: '{query[:50]}...'")
            
            # Try vector search first (fastest)
            if self.vector_service:
                logger.info(f"🚀 RAG Manager: Attempting vector search")
                vector_results = await self.search_knowledge_with_vector(
                    client_id, query, limit
                )
                if vector_results:
                    logger.info(f"🚀 Vector search returned {len(vector_results)} results")
                    return vector_results
            
            # Fallback to keyword search if vector search fails or returns no results
            logger.info("🔄 Falling back to keyword search")
            results = await self.client_mgr.search_knowledge_base(
                client_id=client_id,
                query=query,
                limit=limit * 2  # Get more results for better ranking
            )
            
            if not results:
                logger.info(f"🔍 No knowledge found for query: '{query}'")
                return []
            
            # Rank results by relevance and content type
            ranked_results = self._rank_search_results(results, query)
            
            # Return top results
            final_results = ranked_results[:limit]
            logger.info(f"🔍 Keyword search returned {len(final_results)} relevant entries for: '{query}'")
            
            return final_results
            
        except Exception as e:
            logger.error(f"❌ Error in RAG search: {e}")
            return []
    
    async def search_knowledge_with_vector(
        self, 
        client_id: str, 
        query: str, 
        limit: int = 3
    ) -> List[Dict[str, Any]]:
        """Ultra-fast vector similarity search using pgvector."""
        try:
            logger.info(f"🚀 RAG Manager: search_knowledge_with_vector called")
            
            if not self.vector_service:
                logger.warning("⚠️ Vector service not available, skipping vector search")
                return []
            
            # Generate embedding for the query
            logger.info(f"🚀 RAG Manager: Generating query embedding")
            query_embedding = await self.vector_service.generate_embedding(query)
            
            # Use direct SQL RPC for vector search
            logger.info(f"🚀 RAG Manager: About to call RPC with supabase_client: {self.client_mgr.supabase_client}")
            logger.info(f"🚀 RAG Manager: supabase_client.client: {self.client_mgr.supabase_client.client if self.client_mgr.supabase_client else 'None'}")
            
            # Connection validation and recovery
            if not self.client_mgr.supabase_client or not self.client_mgr.supabase_client.client:
                logger.warning("⚠️ RAG Manager: Supabase client is None, attempting to reinitialize...")
                try:
                    from ..database import db_manager
                    await db_manager.initialize()
                    self.client_mgr.supabase_client = db_manager.supabase_client
                    logger.info("✅ RAG Manager: Successfully reinitialized Supabase client")
                except Exception as e:
                    logger.error(f"❌ RAG Manager: Failed to reinitialize Supabase client: {e}")
                    return []
            
            # Final validation
            if not self.client_mgr.supabase_client or not self.client_mgr.supabase_client.client:
                logger.error("❌ RAG Manager: Supabase client still None after reinitialization, cannot perform vector search")
                return []
            
            vector_result = self.client_mgr.supabase_client.client.rpc(
                'match_knowledge_entries',
                {
                    'query_embedding': '[' + ','.join(map(str, query_embedding)) + ']',
                    'client_id_param': client_id,
                    'match_threshold': 0.3,  # Lower threshold to get more results
                    'match_count': limit * 2  # Get more results for better filtering
                }
            ).execute()
            
            if hasattr(vector_result, 'data') and vector_result.data:
                logger.info(f"🚀 Vector search found {len(vector_result.data)} results with similarity scores")
                
                # Filter and prioritize actual company information over test data
                filtered_results = []
                for result in vector_result.data:
                    # Skip test entries
                    if result.get('title', '').startswith('Test '):
                        continue
                    
                    # Prioritize company-related content
                    if any(keyword in result.get('title', '').lower() for keyword in ['company', 'overview', 'founder', 'pravidhi']):
                        result['priority_score'] = result.get('similarity', 0) + 0.2  # Boost priority
                    else:
                        result['priority_score'] = result.get('similarity', 0)
                    
                    filtered_results.append(result)
                
                # Sort by priority score and return top results
                filtered_results.sort(key=lambda x: x.get('priority_score', 0), reverse=True)
                final_results = filtered_results[:limit]
                
                logger.info(f"🚀 Filtered to {len(final_results)} relevant results")
                return final_results
            
            return []
            
        except Exception as e:
            logger.error(f"❌ Error in vector search: {e}")
            return []
    
    def _rank_search_results(
        self, 
        results: List[Dict[str, Any]], 
        query: str
    ) -> List[Dict[str, Any]]:
        """Rank search results by relevance and content type priority."""
        try:
            # Simple ranking algorithm optimized for voice calls
            for result in results:
                score = 0
                
                # Handle both object and dictionary formats
                if isinstance(result, dict):
                    content_type = result.get('content_type', 'unknown')
                    content = result.get('content', '')
                    title = result.get('title', '')
                    priority = result.get('priority', 1)
                else:
                    content_type = getattr(result, 'content_type', 'unknown')
                    content = getattr(result, 'content', '')
                    title = getattr(result, 'title', '')
                    priority = getattr(result, 'priority', 1)
                
                # Content type priority (optimized for voice conversations)
                if content_type == "quick_summary":
                    score += 10
                elif content_type == "faq":
                    score += 8
                elif content_type == "product":
                    score += 6
                elif content_type == "company":
                    score += 4
                elif content_type == "industry":
                    score += 3
                else:
                    score += 1
                
                # Query relevance (simple keyword matching for speed)
                query_lower = query.lower()
                content_lower = content.lower()
                title_lower = title.lower()
                
                # Title matches get higher score
                if any(word in title_lower for word in query_lower.split()):
                    score += 5
                
                # Content matches
                if any(word in content_lower for word in query_lower.split()):
                    score += 3
                
                # Priority field
                score += priority
                
                # Store score for sorting
                result['_search_score'] = score
            
            # Sort by score (highest first)
            ranked_results = sorted(results, key=lambda x: x.get('_search_score', 0), reverse=True)
            
            return ranked_results
            
        except Exception as e:
            logger.error(f"❌ Error ranking search results: {e}")
            return results
    
    async def get_comprehensive_context(
        self, 
        client_id: str, 
        user_query: str
    ) -> str:
        """Get comprehensive context for user query using enhanced RAG."""
        try:
            # Get relevant knowledge entries
            knowledge_entries = await self.search_knowledge_with_rag(client_id, user_query, limit=3)
            
            if not knowledge_entries:
                return "No specific information found for this query."
            
            # Format context for LLM (optimized for voice)
            context_parts = []
            
            for entry in knowledge_entries:
                # Handle both object and dictionary formats
                if isinstance(entry, dict):
                    title = entry.get('title', 'Unknown Title')
                    content = entry.get('content', 'No content available')
                else:
                    title = getattr(entry, 'title', 'Unknown Title')
                    content = getattr(entry, 'content', 'No content available')
                
                # Truncate content for voice context (avoid token bloat)
                content = content[:500] + "..." if len(content) > 500 else content
                context_parts.append(f"## {title}\n{content}")
            
            context = "\n\n".join(context_parts)
            
            logger.info(f"🧠 Retrieved context for query: '{user_query[:50]}...'")
            return context
            
        except Exception as e:
            logger.error(f"❌ Error getting comprehensive context: {e}")
            return "Unable to retrieve context at this time."
    
    async def get_sales_script(self, client_id: str, context: str) -> Optional[str]:
        """Get relevant sales script for specific context."""
        try:
            results = await self.client_mgr.search_knowledge_base(
                client_id=client_id,
                query=f"sales script {context}",
                limit=1
            )
            
            if results:
                # Handle both object and dictionary formats
                if isinstance(results[0], dict):
                    return results[0].get('content')
                else:
                    return results[0].content
            return None
            
        except Exception as e:
            logger.error(f"❌ Error getting sales script: {e}")
            return None
    
    async def get_faq_answer(self, client_id: str, question: str) -> Optional[str]:
        """Get FAQ answer for a specific question."""
        try:
            results = await self.client_mgr.search_knowledge_base(
                client_id=client_id,
                query=question,
                limit=1
            )
            
            if results and results[0].content_type == "faq":
                return results[0].content
            return None
            
        except Exception as e:
            logger.error(f"❌ Error getting FAQ answer: {e}")
            return None
    
    async def get_industry_insights(self, client_id: str, topic: str) -> Optional[str]:
        """Get industry insights for a specific topic."""
        try:
            results = await self.client_mgr.search_knowledge_base(
                client_id=client_id,
                query=f"industry {topic}",
                limit=1
            )
            
            if results and results[0].content_type == "industry":
                return results[0].content
            return None
            
        except Exception as e:
            logger.error(f"❌ Error getting industry insights: {e}")
            return None
    
    async def generate_embeddings_for_knowledge(
        self, 
        client_id: str
    ) -> Dict[str, Any]:
        """Generate embeddings for all knowledge entries of a client."""
        try:
            logger.info(f"🚀 Generating embeddings for client {client_id}")
            
            # For now, skip embedding generation since the required methods don't exist
            logger.info(f"⚠️ Embedding generation skipped - required methods not implemented in ClientManager")
            return {"success": True, "embeddings_generated": 0, "note": "Method not implemented"}
            
        except Exception as e:
            logger.error(f"❌ Error generating embeddings: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_rag_context(
        self, 
        client_id: str, 
        query: str, 
        limit: int = 3
    ) -> Dict[str, Any]:
        """
        Get RAG context for voice agent integration.
        This method is designed to work with LiveKit's on_user_turn_completed hook.
        Returns formatted context that can be injected into the chat context.
        """
        try:
            logger.info(f"🚀 Getting RAG context for query: '{query[:50]}...'")
            logger.info(f"🚀 RAG Manager: self type: {type(self)}")
            logger.info(f"🚀 RAG Manager: search_knowledge_with_rag type: {type(self.search_knowledge_with_rag)}")
            logger.info(f"🚀 RAG Manager: search_knowledge_with_rag callable: {callable(self.search_knowledge_with_rag)}")
            
            # Retrieve relevant context using vector search
            logger.info(f"🚀 RAG Manager: About to call search_knowledge_with_rag")
            knowledge_entries = await self.search_knowledge_with_rag(
                client_id=client_id,
                query=query,
                limit=limit
            )
            logger.info(f"🚀 RAG Manager: search_knowledge_with_rag completed, got {len(knowledge_entries) if knowledge_entries else 0} entries")
            
            if not knowledge_entries:
                logger.warning(f"⚠️ No relevant knowledge found for query: '{query}'")
                return {
                    "success": False,
                    "context": None,
                    "context_count": 0,
                    "context_used": []
                }
            
            # Format context for voice agent injection
            context_parts = []
            context_used = []
            
            for entry in knowledge_entries:
                # Handle both object and dictionary formats
                if isinstance(entry, dict):
                    title = entry.get('title', 'Unknown Title')
                    content = entry.get('content', 'No content available')
                else:
                    title = getattr(entry, 'title', 'Unknown Title')
                    content = getattr(entry, 'content', 'No content available')
                
                # Truncate content for optimal voice context
                content = content[:600] + "..." if len(content) > 600 else content
                context_parts.append(f"## {title}\n{content}")
                context_used.append(title)
            
            context = "\n\n".join(context_parts)
            
            logger.info(f"✅ RAG context retrieved successfully")
            
            return {
                "success": True,
                "context": context,
                "context_count": len(knowledge_entries),
                "context_used": context_used,
                "knowledge_entries": knowledge_entries
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting RAG context: {e}")
            return {
                "success": False,
                "context": None,
                "context_count": 0,
                "context_used": []
            }
    
    async def close(self):
        """Close the RAG manager."""
        try:
            # Don't close database connections as they're shared
            # Just clean up the client manager reference
            self.client_mgr = None
            logger.info("✅ Shared RAG Manager closed")
        except Exception as e:
            logger.error(f"❌ Error closing Shared RAG Manager: {e}")

# Utility functions for easy integration
async def create_rag_manager() -> SharedRAGManager:
    """Create and initialize a RAG manager."""
    manager = SharedRAGManager()
    await manager.initialize()
    return manager

async def get_client_context(client_id: str, user_query: str) -> str:
    """Get context for a client query using RAG (for real-time inference)."""
    manager = await create_rag_manager()
    try:
        context = await manager.get_comprehensive_context(client_id, user_query)
        return context
    finally:
        await manager.close()

async def get_initial_context(client_id: str) -> str:
    """Get initial context for agent session start (Tier 1 summary)."""
    manager = await create_rag_manager()
    try:
        initial_context = await manager.get_client_knowledge_summary(client_id)
        return initial_context or "No initial context available."
    finally:
        await manager.close()
