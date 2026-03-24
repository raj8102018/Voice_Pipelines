#!/usr/bin/env python3
"""
Advanced Retrieval Core
Multi-layered retrieval process with hybrid search, re-ranking, and query transformations.
"""

import asyncio
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import time
from enum import Enum

from .vector_service import get_gemini_vector_service
from ..database import client_manager
from ..models.client import ClientKnowledgeBase

logger = logging.getLogger(__name__)

class SearchType(Enum):
    """Types of search strategies."""
    VECTOR = "vector"
    KEYWORD = "keyword"
    HYBRID = "hybrid"
    SEMANTIC = "semantic"

@dataclass
class SearchResult:
    """Enhanced search result with metadata."""
    id: str
    title: str
    content: str
    content_type: str
    tags: List[str]
    priority: int
    similarity_score: float
    search_type: SearchType
    chunk_id: Optional[str] = None
    document_id: Optional[str] = None
    section: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class QueryContext:
    """Enhanced query context with transformations."""
    original_query: str
    expanded_query: str
    sub_queries: List[str]
    search_intent: str
    filters: Dict[str, Any]
    search_strategy: SearchType

class AdvancedRetrievalCore:
    """Advanced retrieval core with multi-layered search strategies."""
    
    def __init__(self):
        self.vector_service = None
        self.client_mgr = None
        self.cache = {}  # Simple in-memory cache (replace with Redis in production)
        
    async def initialize(self):
        """Initialize the retrieval core."""
        try:
            self.vector_service = await get_gemini_vector_service()
            self.client_mgr = client_manager.ClientManager()
            await self.client_mgr.initialize()
            logger.info("✅ Advanced Retrieval Core initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Advanced Retrieval Core: {e}")
            raise
    
    async def search_with_advanced_rag(
        self,
        client_id: str,
        query: str,
        limit: int = 5,
        search_strategy: SearchType = SearchType.HYBRID,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[SearchResult]:
        """
        Advanced RAG search with multiple retrieval strategies.
        
        Args:
            client_id: Client identifier
            query: User query
            limit: Maximum number of results
            search_strategy: Search strategy to use
            filters: Metadata filters (e.g., content_type, tags, date_range)
        """
        start_time = time.time()
        
        try:
            # Step 1: Query Transformation
            query_context = await self._transform_query(query, filters)
            logger.info(f"🔍 Query transformed: '{query}' → '{query_context.expanded_query}'")
            
            # Step 2: Multi-Stage Retrieval
            if search_strategy == SearchType.HYBRID:
                results = await self._hybrid_search(client_id, query_context, limit * 3)
            elif search_strategy == SearchType.VECTOR:
                results = await self._vector_search(client_id, query_context, limit * 2)
            elif search_strategy == SearchType.KEYWORD:
                results = await self._keyword_search(client_id, query_context, limit * 2)
            else:
                results = await self._semantic_search(client_id, query_context, limit * 2)
            
            # Step 3: Re-ranking
            if results:
                results = await self._re_rank_results(results, query_context, limit)
            
            # Step 4: Result Enhancement
            enhanced_results = await self._enhance_results(results, query_context)
            
            latency = (time.time() - start_time) * 1000
            logger.info(f"🚀 Advanced RAG search completed in {latency:.1f}ms with {len(enhanced_results)} results")
            
            return enhanced_results[:limit]
            
        except Exception as e:
            logger.error(f"❌ Error in advanced RAG search: {e}")
            return []
    
    async def _transform_query(self, query: str, filters: Optional[Dict[str, Any]]) -> QueryContext:
        """Transform and enhance the user query."""
        try:
            # Query expansion using LLM
            expanded_query = await self._expand_query(query)
            
            # Generate sub-queries for complex questions
            sub_queries = await self._generate_sub_queries(query)
            
            # Determine search intent
            search_intent = await self._classify_search_intent(query)
            
            # Build filters
            query_filters = filters or {}
            
            return QueryContext(
                original_query=query,
                expanded_query=expanded_query,
                sub_queries=sub_queries,
                search_intent=search_intent,
                filters=query_filters,
                search_strategy=SearchType.HYBRID
            )
            
        except Exception as e:
            logger.error(f"❌ Error transforming query: {e}")
            # Fallback to original query
            return QueryContext(
                original_query=query,
                expanded_query=query,
                sub_queries=[query],
                search_intent="general",
                filters=filters or {},
                search_strategy=SearchType.HYBRID
            )
    
    async def _expand_query(self, query: str) -> str:
        """Expand query with synonyms and related terms."""
        try:
            # Use Gemini to expand the query
            prompt = f"""
            Expand this search query with relevant synonyms and related terms to improve search results.
            Keep the original meaning but add terms that might appear in relevant documents.
            
            Original query: "{query}"
            
            Expanded query:"""
            
            # For now, return the original query (implement LLM call later)
            # expanded = await self._call_llm(prompt)
            return query
            
        except Exception as e:
            logger.warning(f"⚠️ Query expansion failed: {e}")
            return query
    
    async def _generate_sub_queries(self, query: str) -> List[str]:
        """Break complex queries into sub-queries."""
        try:
            # Simple heuristic: split on common conjunctions
            conjunctions = [" and ", " or ", " but ", " however ", " also "]
            sub_queries = [query]
            
            for conj in conjunctions:
                if conj in query.lower():
                    parts = query.split(conj)
                    sub_queries.extend([part.strip() for part in parts if part.strip()])
                    break
            
            return sub_queries[:3]  # Limit to 3 sub-queries
            
        except Exception as e:
            logger.warning(f"⚠️ Sub-query generation failed: {e}")
            return [query]
    
    async def _classify_search_intent(self, query: str) -> str:
        """Classify the search intent."""
        try:
            query_lower = query.lower()
            
            if any(word in query_lower for word in ["how", "what", "why", "when", "where"]):
                return "question"
            elif any(word in query_lower for word in ["product", "service", "feature"]):
                return "product"
            elif any(word in query_lower for word in ["support", "help", "issue", "problem"]):
                return "support"
            elif any(word in query_lower for word in ["company", "about", "team"]):
                return "company"
            else:
                return "general"
                
        except Exception as e:
            logger.warning(f"⚠️ Intent classification failed: {e}")
            return "general"
    
    async def _hybrid_search(
        self, 
        client_id: str, 
        query_context: QueryContext, 
        limit: int
    ) -> List[SearchResult]:
        """Hybrid search combining vector and keyword approaches."""
        try:
            # Parallel execution of different search strategies
            vector_task = self._vector_search(client_id, query_context, limit // 2)
            keyword_task = self._keyword_search(client_id, query_context, limit // 2)
            
            vector_results, keyword_results = await asyncio.gather(
                vector_task, keyword_task, return_exceptions=True
            )
            
            # Handle exceptions
            if isinstance(vector_results, Exception):
                logger.warning(f"⚠️ Vector search failed: {vector_results}")
                vector_results = []
            if isinstance(keyword_results, Exception):
                logger.warning(f"⚠️ Keyword search failed: {keyword_results}")
                keyword_results = []
            
            # Combine and deduplicate results
            all_results = vector_results + keyword_results
            unique_results = self._deduplicate_results(all_results)
            
            logger.info(f"🔍 Hybrid search: {len(vector_results)} vector + {len(keyword_results)} keyword = {len(unique_results)} unique")
            
            return unique_results
            
        except Exception as e:
            logger.error(f"❌ Error in hybrid search: {e}")
            return []
    
    async def _vector_search(
        self, 
        client_id: str, 
        query_context: QueryContext, 
        limit: int
    ) -> List[SearchResult]:
        """Vector similarity search with metadata filtering."""
        try:
            # Generate query embedding
            query_embedding = await self.vector_service.generate_embedding(query_context.expanded_query)
            
            # Apply metadata filters if available
            filters = query_context.filters
            metadata_filter = ""
            if filters:
                filter_conditions = []
                if "content_type" in filters:
                    filter_conditions.append(f"content_type = '{filters['content_type']}'")
                if "tags" in filters:
                    tags_str = "', '".join(filters["tags"])
                    filter_conditions.append(f"tags && ARRAY['{tags_str}']")
                
                if filter_conditions:
                    metadata_filter = " AND " + " AND ".join(filter_conditions)
            
            # Use pgvector function with metadata filtering
            vector_results = await self.client_mgr.vector_similarity_search(
                client_id=client_id,
                query_embedding=query_embedding,
                match_threshold=0.6,  # Lower threshold for hybrid search
                match_count=limit,
                metadata_filter=metadata_filter
            )
            
            # Convert to SearchResult objects
            results = []
            for result in vector_results:
                search_result = SearchResult(
                    id=result.id,
                    title=result.title,
                    content=result.content,
                    content_type=result.content_type,
                    tags=result.tags or [],
                    priority=result.priority,
                    similarity_score=result.similarity,
                    search_type=SearchType.VECTOR,
                    metadata={"source": "vector_search"}
                )
                results.append(search_result)
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Error in vector search: {e}")
            return []
    
    async def _keyword_search(
        self, 
        client_id: str, 
        query_context: QueryContext, 
        limit: int
    ) -> List[SearchResult]:
        """Enhanced keyword search with BM25-like scoring."""
        try:
            # Use the existing keyword search but enhance it
            keyword_results = await self.client_mgr.search_knowledge_base(
                client_id=client_id,
                query=query_context.expanded_query,
                limit=limit * 2  # Get more for better ranking
            )
            
            # Convert to SearchResult objects with keyword scoring
            results = []
            for result in keyword_results:
                # Calculate keyword relevance score
                keyword_score = self._calculate_keyword_score(
                    result.content, 
                    query_context.original_query
                )
                
                search_result = SearchResult(
                    id=result.id,
                    title=result.title,
                    content=result.content,
                    content_type=result.content_type,
                    tags=result.tags or [],
                    priority=result.priority,
                    similarity_score=keyword_score,
                    search_type=SearchType.KEYWORD,
                    metadata={"source": "keyword_search", "keyword_score": keyword_score}
                )
                results.append(search_result)
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Error in keyword search: {e}")
            return []
    
    async def _semantic_search(
        self, 
        client_id: str, 
        query_context: QueryContext, 
        limit: int
    ) -> List[SearchResult]:
        """Semantic search using advanced language understanding."""
        try:
            # This would use a more sophisticated semantic model
            # For now, fall back to hybrid search
            return await self._hybrid_search(client_id, query_context, limit)
            
        except Exception as e:
            logger.error(f"❌ Error in semantic search: {e}")
            return []
    
    def _calculate_keyword_score(self, content: str, query: str) -> float:
        """Calculate keyword relevance score using TF-IDF-like approach."""
        try:
            content_lower = content.lower()
            query_words = query.lower().split()
            
            score = 0.0
            content_length = len(content.split())
            
            for word in query_words:
                if len(word) < 3:  # Skip very short words
                    continue
                
                # Count occurrences
                word_count = content_lower.count(word)
                if word_count > 0:
                    # TF-IDF-like scoring
                    tf = word_count / content_length
                    score += tf * 10  # Boost keyword matches
                
                # Title bonus
                if word in content_lower[:100]:  # First 100 chars (likely title)
                    score += 5
            
            return min(score, 1.0)  # Normalize to 0-1
            
        except Exception as e:
            logger.warning(f"⚠️ Keyword scoring failed: {e}")
            return 0.5
    
    async def _re_rank_results(
        self, 
        results: List[SearchResult], 
        query_context: QueryContext, 
        limit: int
    ) -> List[SearchResult]:
        """Re-rank results using cross-encoder approach."""
        try:
            # Enhanced ranking algorithm
            for result in results:
                # Base score from similarity
                base_score = result.similarity_score
                
                # Content type priority
                type_boost = self._get_content_type_boost(result.content_type)
                
                # Intent alignment
                intent_boost = self._get_intent_alignment_boost(result, query_context.search_intent)
                
                # Freshness boost (if metadata has date)
                freshness_boost = self._get_freshness_boost(result.metadata)
                
                # Priority field
                priority_boost = result.priority / 10.0
                
                # Calculate final score
                final_score = (
                    base_score * 0.4 +
                    type_boost * 0.2 +
                    intent_boost * 0.2 +
                    freshness_boost * 0.1 +
                    priority_boost * 0.1
                )
                
                result.similarity_score = final_score
            
            # Sort by final score
            results.sort(key=lambda x: x.similarity_score, reverse=True)
            
            logger.info(f"🔄 Re-ranked {len(results)} results")
            return results
            
        except Exception as e:
            logger.error(f"❌ Error in re-ranking: {e}")
            return results
    
    def _get_content_type_boost(self, content_type: str) -> float:
        """Get boost score for content type."""
        boosts = {
            "quick_summary": 1.0,
            "faq": 0.9,
            "product": 0.8,
            "company": 0.7,
            "industry": 0.6,
            "general": 0.5
        }
        return boosts.get(content_type, 0.5)
    
    def _get_intent_alignment_boost(self, result: SearchResult, search_intent: str) -> float:
        """Get boost for intent alignment."""
        intent_keywords = {
            "question": ["how", "what", "why", "when", "where"],
            "product": ["product", "service", "feature", "solution"],
            "support": ["support", "help", "issue", "problem", "troubleshoot"],
            "company": ["company", "about", "team", "mission", "vision"]
        }
        
        if search_intent not in intent_keywords:
            return 0.5
        
        content_lower = result.content.lower()
        title_lower = result.title.lower()
        
        # Check if result content aligns with search intent
        intent_words = intent_keywords[search_intent]
        alignment_count = sum(1 for word in intent_words if word in content_lower or word in title_lower)
        
        return min(alignment_count * 0.2, 1.0)
    
    def _get_freshness_boost(self, metadata: Optional[Dict[str, Any]]) -> float:
        """Get boost for content freshness."""
        if not metadata or "date" not in metadata:
            return 0.5
        
        # Simple freshness boost (implement date logic later)
        return 0.5
    
    def _deduplicate_results(self, results: List[SearchResult]) -> List[SearchResult]:
        """Remove duplicate results based on content similarity."""
        try:
            unique_results = []
            seen_content = set()
            
            for result in results:
                # Create a content fingerprint
                content_fingerprint = f"{result.title}:{result.content[:100]}"
                
                if content_fingerprint not in seen_content:
                    seen_content.add(content_fingerprint)
                    unique_results.append(result)
            
            return unique_results
            
        except Exception as e:
            logger.warning(f"⚠️ Deduplication failed: {e}")
            return results
    
    async def _enhance_results(
        self, 
        results: List[SearchResult], 
        query_context: QueryContext
    ) -> List[SearchResult]:
        """Enhance results with additional context and metadata."""
        try:
            for result in results:
                # Add chunk context if available
                if hasattr(result, 'chunk_id') and result.chunk_id:
                    # Get surrounding chunks for context
                    surrounding_context = await self._get_surrounding_context(
                        result.chunk_id, result.document_id
                    )
                    if surrounding_context:
                        result.metadata = result.metadata or {}
                        result.metadata["surrounding_context"] = surrounding_context
                
                # Add relevance explanation
                result.metadata = result.metadata or {}
                result.metadata["relevance_explanation"] = self._explain_relevance(
                    result, query_context
                )
            
            return results
            
        except Exception as e:
            logger.warning(f"⚠️ Result enhancement failed: {e}")
            return results
    
    async def _get_surrounding_context(
        self, 
        chunk_id: str, 
        document_id: str
    ) -> Optional[str]:
        """Get surrounding context for a chunk."""
        try:
            # This would fetch surrounding chunks from the database
            # For now, return None
            return None
            
        except Exception as e:
            logger.warning(f"⚠️ Failed to get surrounding context: {e}")
            return None
    
    def _explain_relevance(self, result: SearchResult, query_context: QueryContext) -> str:
        """Explain why this result is relevant."""
        try:
            explanations = []
            
            if result.search_type == SearchType.VECTOR:
                explanations.append(f"Semantically similar to query (score: {result.similarity_score:.2f})")
            
            if result.search_type == SearchType.KEYWORD:
                explanations.append("Contains relevant keywords")
            
            if result.content_type == "quick_summary":
                explanations.append("High-priority summary content")
            
            if result.priority > 5:
                explanations.append("High-priority content")
            
            return "; ".join(explanations) if explanations else "Relevant based on search algorithm"
            
        except Exception as e:
            logger.warning(f"⚠️ Relevance explanation failed: {e}")
            return "Relevant content"
    
    async def close(self):
        """Close the retrieval core."""
        try:
            if self.client_mgr:
                await self.client_mgr.close()
            logger.info("✅ Advanced Retrieval Core closed")
        except Exception as e:
            logger.error(f"❌ Error closing Advanced Retrieval Core: {e}")

# Global instance
_advanced_retrieval_core = None

async def get_advanced_retrieval_core() -> AdvancedRetrievalCore:
    """Get or create the global advanced retrieval core instance."""
    global _advanced_retrieval_core
    
    if _advanced_retrieval_core is None:
        _advanced_retrieval_core = AdvancedRetrievalCore()
        await _advanced_retrieval_core.initialize()
    
    return _advanced_retrieval_core

async def close_advanced_retrieval_core():
    """Close the global advanced retrieval core instance."""
    global _advanced_retrieval_core
    
    if _advanced_retrieval_core:
        await _advanced_retrieval_core.close()
        _advanced_retrieval_core = None
