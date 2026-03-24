#!/usr/bin/env python3
"""
Advanced Multi-Level Caching System
Query, document, and embedding caching for ultra-fast RAG performance.
"""

import asyncio
import logging
import time
import hashlib
import json
from typing import Dict, Any, Optional, List, Union
from dataclasses import dataclass, asdict
from enum import Enum
import pickle
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class CacheLevel(Enum):
    """Cache levels in the system."""
    QUERY = "query"           # Final generated answers
    DOCUMENT = "document"     # Retrieved document lists
    EMBEDDING = "embedding"   # Vector embeddings
    METADATA = "metadata"     # Document metadata

class CacheStrategy(Enum):
    """Cache eviction strategies."""
    LRU = "lru"           # Least Recently Used
    LFU = "lfu"           # Least Frequently Used
    TTL = "ttl"           # Time To Live
    HYBRID = "hybrid"     # Combine multiple strategies

@dataclass
class CacheEntry:
    """Represents a cached item."""
    key: str
    value: Any
    level: CacheLevel
    created_at: float
    last_accessed: float
    access_count: int
    ttl: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class CacheStats:
    """Cache performance statistics."""
    total_entries: int
    hits: int
    misses: int
    hit_rate: float
    memory_usage: int
    evictions: int
    level_stats: Dict[CacheLevel, Dict[str, Any]]

class AdvancedCachingSystem:
    """Multi-level caching system for RAG performance optimization."""
    
    def __init__(
        self,
        max_memory_mb: int = 512,
        default_ttl_seconds: int = 3600,
        strategy: CacheStrategy = CacheStrategy.HYBRID
    ):
        self.max_memory_bytes = max_memory_mb * 1024 * 1024
        self.default_ttl = default_ttl_seconds
        self.strategy = strategy
        
        # Cache storage for each level
        self.caches: Dict[CacheLevel, Dict[str, CacheEntry]] = {
            CacheLevel.QUERY: {},
            CacheLevel.DOCUMENT: {},
            CacheLevel.EMBEDDING: {},
            CacheLevel.METADATA: {}
        }
        
        # Cache statistics
        self.stats = {
            CacheLevel.QUERY: {"hits": 0, "misses": 0, "evictions": 0},
            CacheLevel.DOCUMENT: {"hits": 0, "misses": 0, "evictions": 0},
            CacheLevel.EMBEDDING: {"hits": 0, "misses": 0, "evictions": 0},
            CacheLevel.METADATA: {"hits": 0, "misses": 0, "evictions": 0}
        }
        
        # Memory tracking
        self.current_memory = 0
        self.entry_sizes = {}
        
        # Background cleanup task
        self.cleanup_task = None
        
        logger.info(f"🚀 Advanced Caching System initialized with {max_memory_mb}MB limit")
    
    async def start(self):
        """Start the caching system."""
        try:
            # Start background cleanup task
            self.cleanup_task = asyncio.create_task(self._background_cleanup())
            logger.info("✅ Advanced Caching System started")
        except Exception as e:
            logger.error(f"❌ Failed to start caching system: {e}")
    
    async def stop(self):
        """Stop the caching system."""
        try:
            if self.cleanup_task:
                self.cleanup_task.cancel()
                try:
                    await self.cleanup_task
                except asyncio.CancelledError:
                    pass
            
            # Clear all caches
            for level in CacheLevel:
                self.caches[level].clear()
            
            logger.info("✅ Advanced Caching System stopped")
        except Exception as e:
            logger.error(f"❌ Error stopping caching system: {e}")
    
    async def get_query_cache(self, query: str, client_id: str) -> Optional[Any]:
        """Get cached query result."""
        try:
            cache_key = self._generate_query_key(query, client_id)
            return await self._get_cache(CacheLevel.QUERY, cache_key)
        except Exception as e:
            logger.warning(f"⚠️ Query cache retrieval failed: {e}")
            return None
    
    async def set_query_cache(
        self, 
        query: str, 
        client_id: str, 
        result: Any, 
        ttl: Optional[int] = None
    ) -> bool:
        """Cache query result."""
        try:
            cache_key = self._generate_query_key(query, client_id)
            return await self._set_cache(
                CacheLevel.QUERY, 
                cache_key, 
                result, 
                ttl or self.default_ttl
            )
        except Exception as e:
            logger.warning(f"⚠️ Query cache storage failed: {e}")
            return False
    
    async def get_document_cache(self, query: str, client_id: str) -> Optional[List[Any]]:
        """Get cached document list."""
        try:
            cache_key = self._generate_document_key(query, client_id)
            return await self._get_cache(CacheLevel.DOCUMENT, cache_key)
        except Exception as e:
            logger.warning(f"⚠️ Document cache retrieval failed: {e}")
            return None
    
    async def set_document_cache(
        self, 
        query: str, 
        client_id: str, 
        documents: List[Any], 
        ttl: Optional[int] = None
    ) -> bool:
        """Cache document list."""
        try:
            cache_key = self._generate_document_key(query, client_id)
            return await self._set_cache(
                CacheLevel.DOCUMENT, 
                cache_key, 
                documents, 
                ttl or self.default_ttl
            )
        except Exception as e:
            logger.warning(f"⚠️ Document cache storage failed: {e}")
            return False
    
    async def get_embedding_cache(self, text: str) -> Optional[List[float]]:
        """Get cached embedding."""
        try:
            cache_key = self._generate_embedding_key(text)
            return await self._get_cache(CacheLevel.EMBEDDING, cache_key)
        except Exception as e:
            logger.warning(f"⚠️ Embedding cache retrieval failed: {e}")
            return None
    
    async def set_embedding_cache(
        self, 
        text: str, 
        embedding: List[float], 
        ttl: Optional[int] = None
    ) -> bool:
        """Cache embedding."""
        try:
            cache_key = self._generate_embedding_key(text)
            return await self._set_cache(
                CacheLevel.EMBEDDING, 
                cache_key, 
                embedding, 
                ttl or (self.default_ttl * 24)  # Embeddings last longer
            )
        except Exception as e:
            logger.warning(f"⚠️ Embedding cache storage failed: {e}")
            return False
    
    async def get_metadata_cache(self, document_id: str) -> Optional[Dict[str, Any]]:
        """Get cached document metadata."""
        try:
            cache_key = self._generate_metadata_key(document_id)
            return await self._get_cache(CacheLevel.METADATA, cache_key)
        except Exception as e:
            logger.warning(f"⚠️ Metadata cache retrieval failed: {e}")
            return None
    
    async def set_metadata_cache(
        self, 
        document_id: str, 
        metadata: Dict[str, Any], 
        ttl: Optional[int] = None
    ) -> bool:
        """Cache document metadata."""
        try:
            cache_key = self._generate_metadata_key(document_id)
            return await self._set_cache(
                CacheLevel.METADATA, 
                cache_key, 
                metadata, 
                ttl or (self.default_ttl * 2)  # Metadata lasts longer
            )
        except Exception as e:
            logger.warning(f"⚠️ Metadata cache storage failed: {e}")
            return False
    
    async def _get_cache(self, level: CacheLevel, key: str) -> Optional[Any]:
        """Internal cache retrieval."""
        try:
            cache = self.caches[level]
            
            if key not in cache:
                self.stats[level]["misses"] += 1
                return None
            
            entry = cache[key]
            
            # Check TTL
            if entry.ttl and time.time() - entry.created_at > entry.ttl:
                # Expired, remove it
                await self._remove_cache_entry(level, key)
                self.stats[level]["misses"] += 1
                return None
            
            # Update access statistics
            entry.last_accessed = time.time()
            entry.access_count += 1
            self.stats[level]["hits"] += 1
            
            return entry.value
            
        except Exception as e:
            logger.error(f"❌ Cache retrieval error: {e}")
            return None
    
    async def _set_cache(
        self, 
        level: CacheLevel, 
        key: str, 
        value: Any, 
        ttl: int
    ) -> bool:
        """Internal cache storage."""
        try:
            # Check memory limit
            await self._ensure_memory_space(level)
            
            # Create cache entry
            entry = CacheEntry(
                key=key,
                value=value,
                level=level,
                created_at=time.time(),
                last_accessed=time.time(),
                access_count=1,
                ttl=ttl,
                metadata={"size_bytes": self._estimate_size(value)}
            )
            
            # Store in cache
            self.caches[level][key] = entry
            
            # Update memory tracking
            entry_size = self._estimate_size(entry)
            self.current_memory += entry_size
            self.entry_sizes[f"{level.value}:{key}"] = entry_size
            
            logger.debug(f"✅ Cached {level.value} entry: {key} ({entry_size} bytes)")
            return True
            
        except Exception as e:
            logger.error(f"❌ Cache storage error: {e}")
            return False
    
    async def _remove_cache_entry(self, level: CacheLevel, key: str):
        """Remove a cache entry."""
        try:
            if key in self.caches[level]:
                entry = self.caches[level][key]
                
                # Update memory tracking
                entry_size = self.entry_sizes.get(f"{level.value}:{key}", 0)
                self.current_memory -= entry_size
                del self.entry_sizes[f"{level.value}:{key}"]
                
                # Remove from cache
                del self.caches[level][key]
                
                # Update statistics
                self.stats[level]["evictions"] += 1
                
                logger.debug(f"🗑️ Removed cache entry: {level.value}:{key}")
                
        except Exception as e:
            logger.error(f"❌ Error removing cache entry: {e}")
    
    async def _ensure_memory_space(self, level: CacheLevel):
        """Ensure there's enough memory space for new entries."""
        try:
            while self.current_memory > self.max_memory_bytes * 0.9:  # 90% threshold
                # Need to evict some entries
                await self._evict_entries(level)
                
        except Exception as e:
            logger.error(f"❌ Error ensuring memory space: {e}")
    
    async def _evict_entries(self, level: CacheLevel):
        """Evict entries based on strategy."""
        try:
            if self.strategy == CacheStrategy.LRU:
                await self._evict_lru(level)
            elif self.strategy == CacheStrategy.LFU:
                await self._evict_lfu(level)
            elif self.strategy == CacheStrategy.TTL:
                await self._evict_expired(level)
            elif self.strategy == CacheStrategy.HYBRID:
                await self._evict_hybrid(level)
                
        except Exception as e:
            logger.error(f"❌ Error evicting entries: {e}")
    
    async def _evict_lru(self, level: CacheLevel):
        """Evict least recently used entries."""
        try:
            cache = self.caches[level]
            if not cache:
                return
            
            # Find least recently used entry
            lru_key = min(cache.keys(), key=lambda k: cache[k].last_accessed)
            await self._remove_cache_entry(level, lru_key)
            
        except Exception as e:
            logger.error(f"❌ LRU eviction failed: {e}")
    
    async def _evict_lfu(self, level: CacheLevel):
        """Evict least frequently used entries."""
        try:
            cache = self.caches[level]
            if not cache:
                return
            
            # Find least frequently used entry
            lfu_key = min(cache.keys(), key=lambda k: cache[k].access_count)
            await self._remove_cache_entry(level, lfu_key)
            
        except Exception as e:
            logger.error(f"❌ LFU eviction failed: {e}")
    
    async def _evict_expired(self, level: CacheLevel):
        """Evict expired entries."""
        try:
            cache = self.caches[level]
            current_time = time.time()
            
            expired_keys = [
                key for key, entry in cache.items()
                if entry.ttl and (current_time - entry.created_at) > entry.ttl
            ]
            
            for key in expired_keys:
                await self._remove_cache_entry(level, key)
                
        except Exception as e:
            logger.error(f"❌ TTL eviction failed: {e}")
    
    async def _evict_hybrid(self, level: CacheLevel):
        """Hybrid eviction strategy."""
        try:
            # First, remove expired entries
            await self._evict_expired(level)
            
            # If still need space, use LRU
            if self.current_memory > self.max_memory_bytes * 0.8:
                await self._evict_lru(level)
                
        except Exception as e:
            logger.error(f"❌ Hybrid eviction failed: {e}")
    
    async def _background_cleanup(self):
        """Background task for cache maintenance."""
        try:
            while True:
                await asyncio.sleep(300)  # Run every 5 minutes
                
                # Clean up expired entries
                for level in CacheLevel:
                    await self._evict_expired(level)
                
                # Log cache statistics
                if logger.isEnabledFor(logging.DEBUG):
                    stats = self.get_cache_stats()
                    logger.debug(f"📊 Cache stats: {stats.total_entries} entries, {stats.hit_rate:.2%} hit rate")
                    
        except asyncio.CancelledError:
            logger.info("🛑 Background cleanup task cancelled")
        except Exception as e:
            logger.error(f"❌ Background cleanup error: {e}")
    
    def _generate_query_key(self, query: str, client_id: str) -> str:
        """Generate cache key for query results."""
        try:
            # Normalize query
            normalized_query = query.lower().strip()
            return f"query:{client_id}:{hashlib.md5(normalized_query.encode()).hexdigest()}"
        except Exception as e:
            logger.warning(f"⚠️ Query key generation failed: {e}")
            return f"query:{client_id}:{hash(query)}"
    
    def _generate_document_key(self, query: str, client_id: str) -> str:
        """Generate cache key for document lists."""
        try:
            normalized_query = query.lower().strip()
            return f"doc:{client_id}:{hashlib.md5(normalized_query.encode()).hexdigest()}"
        except Exception as e:
            logger.warning(f"⚠️ Document key generation failed: {e}")
            return f"doc:{client_id}:{hash(query)}"
    
    def _generate_embedding_key(self, text: str) -> str:
        """Generate cache key for embeddings."""
        try:
            normalized_text = text.lower().strip()
            return f"emb:{hashlib.md5(normalized_text.encode()).hexdigest()}"
        except Exception as e:
            logger.warning(f"⚠️ Embedding key generation failed: {e}")
            return f"emb:{hash(text)}"
    
    def _generate_metadata_key(self, document_id: str) -> str:
        """Generate cache key for document metadata."""
        try:
            return f"meta:{document_id}"
        except Exception as e:
            logger.warning(f"⚠️ Metadata key generation failed: {e}")
            return f"meta:{hash(document_id)}"
    
    def _estimate_size(self, obj: Any) -> int:
        """Estimate memory size of an object."""
        try:
            # Try to serialize and get size
            serialized = pickle.dumps(obj)
            return len(serialized)
        except Exception:
            # Fallback estimation
            if isinstance(obj, str):
                return len(obj.encode('utf-8'))
            elif isinstance(obj, (list, tuple)):
                return sum(self._estimate_size(item) for item in obj)
            elif isinstance(obj, dict):
                return sum(self._estimate_size(k) + self._estimate_size(v) for k, v in obj.items())
            else:
                return 100  # Default estimate
    
    def get_cache_stats(self) -> CacheStats:
        """Get comprehensive cache statistics."""
        try:
            total_entries = sum(len(cache) for cache in self.caches.values())
            
            # Calculate hit rates
            level_stats = {}
            for level in CacheLevel:
                stats = self.stats[level]
                total_requests = stats["hits"] + stats["misses"]
                hit_rate = stats["hits"] / total_requests if total_requests > 0 else 0.0
                
                level_stats[level] = {
                    "entries": len(self.caches[level]),
                    "hits": stats["hits"],
                    "misses": stats["misses"],
                    "hit_rate": hit_rate,
                    "evictions": stats["evictions"]
                }
            
            # Overall hit rate
            total_hits = sum(stats["hits"] for stats in self.stats.values())
            total_misses = sum(stats["misses"] for stats in self.stats.values())
            overall_hit_rate = total_hits / (total_hits + total_misses) if (total_hits + total_misses) > 0 else 0.0
            
            return CacheStats(
                total_entries=total_entries,
                hits=total_hits,
                misses=total_misses,
                hit_rate=overall_hit_rate,
                memory_usage=self.current_memory,
                evictions=sum(stats["evictions"] for stats in self.stats.values()),
                level_stats=level_stats
            )
            
        except Exception as e:
            logger.error(f"❌ Error getting cache stats: {e}")
            return CacheStats(
                total_entries=0,
                hits=0,
                misses=0,
                hit_rate=0.0,
                memory_usage=0,
                evictions=0,
                level_stats={}
            )
    
    async def clear_cache(self, level: Optional[CacheLevel] = None):
        """Clear cache entries."""
        try:
            if level:
                # Clear specific level
                self.caches[level].clear()
                self.stats[level]["evictions"] += len(self.caches[level])
                logger.info(f"🗑️ Cleared {level.value} cache")
            else:
                # Clear all caches
                for level in CacheLevel:
                    self.caches[level].clear()
                    self.stats[level]["evictions"] += len(self.caches[level])
                
                # Reset memory tracking
                self.current_memory = 0
                self.entry_sizes.clear()
                
                logger.info("🗑️ Cleared all caches")
                
        except Exception as e:
            logger.error(f"❌ Error clearing cache: {e}")
    
    async def warm_cache(self, warmup_data: Dict[str, Any]):
        """Warm up cache with frequently accessed data."""
        try:
            logger.info("🔥 Warming up cache...")
            
            # Cache common queries
            if "common_queries" in warmup_data:
                for query_data in warmup_data["common_queries"]:
                    await self.set_query_cache(
                        query_data["query"],
                        query_data["client_id"],
                        query_data["result"],
                        ttl=query_data.get("ttl", self.default_ttl)
                    )
            
            # Cache document metadata
            if "document_metadata" in warmup_data:
                for doc_data in warmup_data["document_metadata"]:
                    await self.set_metadata_cache(
                        doc_data["document_id"],
                        doc_data["metadata"],
                        ttl=doc_data.get("ttl", self.default_ttl * 2)
                    )
            
            logger.info("✅ Cache warmup completed")
            
        except Exception as e:
            logger.error(f"❌ Cache warmup failed: {e}")

# Global instance
_advanced_caching = None

async def get_advanced_caching() -> AdvancedCachingSystem:
    """Get or create the global advanced caching instance."""
    global _advanced_caching
    
    if _advanced_caching is None:
        _advanced_caching = AdvancedCachingSystem()
        await _advanced_caching.start()
    
    return _advanced_caching

async def close_advanced_caching():
    """Close the global advanced caching instance."""
    global _advanced_caching
    
    if _advanced_caching:
        await _advanced_caching.stop()
        _advanced_caching = None
