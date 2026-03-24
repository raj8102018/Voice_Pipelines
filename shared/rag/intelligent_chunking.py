#!/usr/bin/env python3
"""
Intelligent Chunking System
Content-aware document chunking with hierarchical structure and metadata preservation.
"""

import asyncio
import logging
import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import hashlib

logger = logging.getLogger(__name__)

class ChunkingStrategy(Enum):
    """Chunking strategies for different content types."""
    SEMANTIC = "semantic"      # Split by meaning/semantic boundaries
    STRUCTURAL = "structural"  # Split by document structure (headers, sections)
    HYBRID = "hybrid"         # Combine semantic and structural
    FIXED_SIZE = "fixed_size" # Fixed character count (fallback)

@dataclass
class DocumentChunk:
    """Represents a chunk of document content."""
    id: str
    content: str
    chunk_type: str
    sequence_number: int
    parent_document_id: str
    parent_section: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    embedding: Optional[List[float]] = None
    chunk_size: int = 0
    overlap_size: int = 0

@dataclass
class ChunkingResult:
    """Result of document chunking process."""
    chunks: List[DocumentChunk]
    total_chunks: int
    chunking_strategy: ChunkingStrategy
    metadata: Dict[str, Any]
    processing_time: float

class IntelligentChunkingSystem:
    """Intelligent document chunking with multiple strategies."""
    
    def __init__(self):
        self.default_chunk_size = 1000
        self.default_overlap = 200
        self.min_chunk_size = 200
        self.max_chunk_size = 2000
        
    async def chunk_document(
        self,
        content: str,
        document_id: str,
        content_type: str = "general",
        strategy: ChunkingStrategy = ChunkingStrategy.HYBRID,
        custom_params: Optional[Dict[str, Any]] = None
    ) -> ChunkingResult:
        """
        Chunk a document using the specified strategy.
        
        Args:
            content: Document content to chunk
            document_id: Unique identifier for the document
            content_type: Type of content (pdf, markdown, text, etc.)
            strategy: Chunking strategy to use
            custom_params: Custom parameters for chunking
        """
        start_time = asyncio.get_event_loop().time()
        
        try:
            # Preprocess content
            cleaned_content = self._preprocess_content(content, content_type)
            
            # Apply chunking strategy
            if strategy == ChunkingStrategy.SEMANTIC:
                chunks = await self._semantic_chunking(cleaned_content, document_id, custom_params)
            elif strategy == ChunkingStrategy.STRUCTURAL:
                chunks = await self._structural_chunking(cleaned_content, document_id, content_type, custom_params)
            elif strategy == ChunkingStrategy.HYBRID:
                chunks = await self._hybrid_chunking(cleaned_content, document_id, content_type, custom_params)
            else:
                chunks = await self._fixed_size_chunking(cleaned_content, document_id, custom_params)
            
            # Post-process chunks
            processed_chunks = await self._post_process_chunks(chunks, content_type)
            
            # Generate metadata
            metadata = self._generate_chunking_metadata(
                content, processed_chunks, strategy, content_type
            )
            
            processing_time = (asyncio.get_event_loop().time() - start_time) * 1000
            
            result = ChunkingResult(
                chunks=processed_chunks,
                total_chunks=len(processed_chunks),
                chunking_strategy=strategy,
                metadata=metadata,
                processing_time=processing_time
            )
            
            logger.info(f"✅ Document chunked into {len(processed_chunks)} chunks using {strategy.value} strategy in {processing_time:.1f}ms")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error chunking document: {e}")
            # Fallback to basic chunking
            return await self._fallback_chunking(content, document_id)
    
    def _preprocess_content(self, content: str, content_type: str) -> str:
        """Preprocess content based on type."""
        try:
            if not content:
                return ""
            
            # Remove excessive whitespace
            content = re.sub(r'\s+', ' ', content.strip())
            
            # Handle different content types
            if content_type == "pdf":
                # Clean up PDF artifacts
                content = re.sub(r'[^\w\s\.\,\;\:\!\?\-\(\)\[\]\{\}]', ' ', content)
            elif content_type == "markdown":
                # Preserve markdown structure
                content = re.sub(r'\n{3,}', '\n\n', content)
            elif content_type == "html":
                # Remove HTML tags
                content = re.sub(r'<[^>]+>', '', content)
            
            return content
            
        except Exception as e:
            logger.warning(f"⚠️ Content preprocessing failed: {e}")
            return content
    
    async def _semantic_chunking(
        self, 
        content: str, 
        document_id: str, 
        custom_params: Optional[Dict[str, Any]]
    ) -> List[DocumentChunk]:
        """Semantic chunking based on meaning and context."""
        try:
            # Get chunking parameters
            chunk_size = custom_params.get('chunk_size', self.default_chunk_size) if custom_params else self.default_chunk_size
            overlap = custom_params.get('overlap', self.default_overlap) if custom_params else self.default_overlap
            
            # Split by sentences first
            sentences = self._split_into_sentences(content)
            
            chunks = []
            current_chunk = ""
            chunk_number = 0
            
            for sentence in sentences:
                # Check if adding this sentence would exceed chunk size
                if len(current_chunk) + len(sentence) > chunk_size and current_chunk:
                    # Create chunk
                    chunk = self._create_chunk(
                        current_chunk, document_id, chunk_number, "semantic"
                    )
                    chunks.append(chunk)
                    
                    # Start new chunk with overlap
                    overlap_text = current_chunk[-overlap:] if overlap > 0 else ""
                    current_chunk = overlap_text + sentence
                    chunk_number += 1
                else:
                    current_chunk += sentence
            
            # Add final chunk
            if current_chunk:
                chunk = self._create_chunk(
                    current_chunk, document_id, chunk_number, "semantic"
                )
                chunks.append(chunk)
            
            return chunks
            
        except Exception as e:
            logger.error(f"❌ Semantic chunking failed: {e}")
            return []
    
    async def _structural_chunking(
        self, 
        content: str, 
        document_id: str, 
        content_type: str, 
        custom_params: Optional[Dict[str, Any]]
    ) -> List[DocumentChunk]:
        """Structural chunking based on document structure."""
        try:
            chunks = []
            chunk_number = 0
            
            if content_type == "markdown":
                chunks = await self._chunk_markdown(content, document_id, chunk_number)
            elif content_type == "pdf":
                chunks = await self._chunk_pdf_structure(content, document_id, chunk_number)
            else:
                # Fallback to paragraph-based chunking
                chunks = await self._chunk_by_paragraphs(content, document_id, chunk_number)
            
            return chunks
            
        except Exception as e:
            logger.error(f"❌ Structural chunking failed: {e}")
            return []
    
    async def _chunk_markdown(self, content: str, document_id: str, start_chunk_number: int) -> List[DocumentChunk]:
        """Chunk markdown content by headers and sections."""
        try:
            chunks = []
            chunk_number = start_chunk_number
            
            # Split by markdown headers
            header_pattern = r'^(#{1,6})\s+(.+)$'
            sections = re.split(header_pattern, content, flags=re.MULTILINE)
            
            current_section = ""
            current_header = ""
            
            for i, section in enumerate(sections):
                if section.startswith('#'):
                    # This is a header
                    if current_section and current_header:
                        # Create chunk for previous section
                        chunk = self._create_chunk(
                            current_section, 
                            document_id, 
                            chunk_number, 
                            "structural",
                            parent_section=current_header
                        )
                        chunks.append(chunk)
                        chunk_number += 1
                    
                    current_header = section
                    current_section = ""
                else:
                    current_section += section
            
            # Add final section
            if current_section and current_header:
                chunk = self._create_chunk(
                    current_section, 
                    document_id, 
                    chunk_number, 
                    "structural",
                    parent_section=current_header
                )
                chunks.append(chunk)
            
            return chunks
            
        except Exception as e:
            logger.error(f"❌ Markdown chunking failed: {e}")
            return []
    
    async def _chunk_pdf_structure(self, content: str, document_id: str, start_chunk_number: int) -> List[DocumentChunk]:
        """Chunk PDF content by structural elements."""
        try:
            chunks = []
            chunk_number = start_chunk_number
            
            # Split by common PDF structural patterns
            # Look for section breaks, numbered lists, etc.
            structural_patterns = [
                r'\n\d+\.\s+',  # Numbered lists
                r'\n[A-Z][^a-z]*\n',  # All caps headers
                r'\n\s*\n\s*\n',  # Multiple line breaks
            ]
            
            # Simple approach: split by double line breaks
            sections = re.split(r'\n\s*\n\s*\n', content)
            
            for i, section in enumerate(sections):
                if section.strip():
                    chunk = self._create_chunk(
                        section.strip(), 
                        document_id, 
                        chunk_number, 
                        "structural",
                        parent_section=f"section_{i+1}"
                    )
                    chunks.append(chunk)
                    chunk_number += 1
            
            return chunks
            
        except Exception as e:
            logger.error(f"❌ PDF structural chunking failed: {e}")
            return []
    
    async def _chunk_by_paragraphs(self, content: str, document_id: str, start_chunk_number: int) -> List[DocumentChunk]:
        """Chunk content by paragraphs."""
        try:
            chunks = []
            chunk_number = start_chunk_number
            
            # Split by paragraph breaks
            paragraphs = re.split(r'\n\s*\n', content)
            
            for i, paragraph in enumerate(paragraphs):
                if paragraph.strip():
                    chunk = self._create_chunk(
                        paragraph.strip(), 
                        document_id, 
                        chunk_number, 
                        "structural",
                        parent_section=f"paragraph_{i+1}"
                    )
                    chunks.append(chunk)
                    chunk_number += 1
            
            return chunks
            
        except Exception as e:
            logger.error(f"❌ Paragraph chunking failed: {e}")
            return []
    
    async def _hybrid_chunking(
        self, 
        content: str, 
        document_id: str, 
        content_type: str, 
        custom_params: Optional[Dict[str, Any]]
    ) -> List[DocumentChunk]:
        """Hybrid chunking combining multiple strategies."""
        try:
            # First try structural chunking
            structural_chunks = await self._structural_chunking(content, document_id, content_type, custom_params)
            
            # If structural chunks are too large, apply semantic chunking to them
            final_chunks = []
            chunk_number = 0
            
            for structural_chunk in structural_chunks:
                if len(structural_chunk.content) > self.max_chunk_size:
                    # Apply semantic chunking to this structural chunk
                    semantic_chunks = await self._semantic_chunking(
                        structural_chunk.content, 
                        document_id, 
                        custom_params
                    )
                    
                    # Update chunk numbers and metadata
                    for semantic_chunk in semantic_chunks:
                        semantic_chunk.sequence_number = chunk_number
                        semantic_chunk.parent_section = structural_chunk.parent_section
                        semantic_chunk.metadata = semantic_chunk.metadata or {}
                        semantic_chunk.metadata["original_chunk_id"] = structural_chunk.id
                        final_chunks.append(semantic_chunk)
                        chunk_number += 1
                else:
                    # Keep structural chunk as is
                    structural_chunk.sequence_number = chunk_number
                    final_chunks.append(structural_chunk)
                    chunk_number += 1
            
            return final_chunks
            
        except Exception as e:
            logger.error(f"❌ Hybrid chunking failed: {e}")
            return []
    
    async def _fixed_size_chunking(
        self, 
        content: str, 
        document_id: str, 
        custom_params: Optional[Dict[str, Any]]
    ) -> List[DocumentChunk]:
        """Fixed-size chunking as fallback."""
        try:
            chunk_size = custom_params.get('chunk_size', self.default_chunk_size) if custom_params else self.default_chunk_size
            overlap = custom_params.get('overlap', self.default_overlap) if custom_params else self.default_overlap
            
            chunks = []
            chunk_number = 0
            
            for i in range(0, len(content), chunk_size - overlap):
                chunk_content = content[i:i + chunk_size]
                if chunk_content.strip():
                    chunk = self._create_chunk(
                        chunk_content, 
                        document_id, 
                        chunk_number, 
                        "fixed_size"
                    )
                    chunks.append(chunk)
                    chunk_number += 1
            
            return chunks
            
        except Exception as e:
            logger.error(f"❌ Fixed-size chunking failed: {e}")
            return []
    
    async def _fallback_chunking(self, content: str, document_id: str) -> ChunkingResult:
        """Fallback chunking when main strategies fail."""
        try:
            # Simple split by sentences
            sentences = self._split_into_sentences(content)
            
            chunks = []
            chunk_number = 0
            current_chunk = ""
            
            for sentence in sentences:
                if len(current_chunk) + len(sentence) > self.default_chunk_size and current_chunk:
                    chunk = self._create_chunk(
                        current_chunk, document_id, chunk_number, "fallback"
                    )
                    chunks.append(chunk)
                    current_chunk = sentence
                    chunk_number += 1
                else:
                    current_chunk += sentence
            
            # Add final chunk
            if current_chunk:
                chunk = self._create_chunk(
                    current_chunk, document_id, chunk_number, "fallback"
                )
                chunks.append(chunk)
            
            return ChunkingResult(
                chunks=chunks,
                total_chunks=len(chunks),
                chunking_strategy=ChunkingStrategy.FIXED_SIZE,
                metadata={"fallback": True, "error": "Main chunking strategies failed"},
                processing_time=0.0
            )
            
        except Exception as e:
            logger.error(f"❌ Fallback chunking also failed: {e}")
            # Last resort: single chunk
            chunk = self._create_chunk(content, document_id, 0, "emergency")
            return ChunkingResult(
                chunks=[chunk],
                total_chunks=1,
                chunking_strategy=ChunkingStrategy.FIXED_SIZE,
                metadata={"fallback": True, "emergency": True, "error": str(e)},
                processing_time=0.0
            )
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """Split text into sentences using regex."""
        try:
            # Simple sentence splitting
            sentence_pattern = r'[.!?]+'
            sentences = re.split(sentence_pattern, text)
            
            # Clean up sentences
            cleaned_sentences = []
            for sentence in sentences:
                sentence = sentence.strip()
                if sentence and len(sentence) > 10:  # Minimum sentence length
                    cleaned_sentences.append(sentence)
            
            return cleaned_sentences
            
        except Exception as e:
            logger.warning(f"⚠️ Sentence splitting failed: {e}")
            return [text]
    
    def _create_chunk(
        self, 
        content: str, 
        document_id: str, 
        chunk_number: int, 
        chunk_type: str,
        parent_section: Optional[str] = None
    ) -> DocumentChunk:
        """Create a DocumentChunk with proper metadata."""
        try:
            # Generate unique chunk ID
            chunk_id = self._generate_chunk_id(document_id, chunk_number, content)
            
            # Calculate chunk size
            chunk_size = len(content)
            
            # Create metadata
            metadata = {
                "chunk_type": chunk_type,
                "created_at": asyncio.get_event_loop().time(),
                "word_count": len(content.split()),
                "character_count": chunk_size,
                "chunk_number": chunk_number
            }
            
            return DocumentChunk(
                id=chunk_id,
                content=content,
                chunk_type=chunk_type,
                sequence_number=chunk_number,
                parent_document_id=document_id,
                parent_section=parent_section,
                metadata=metadata,
                chunk_size=chunk_size,
                overlap_size=0  # Will be calculated during post-processing
            )
            
        except Exception as e:
            logger.error(f"❌ Error creating chunk: {e}")
            # Return minimal chunk
            return DocumentChunk(
                id=f"{document_id}_chunk_{chunk_number}",
                content=content,
                chunk_type=chunk_type,
                sequence_number=chunk_number,
                parent_document_id=document_id,
                chunk_size=len(content)
            )
    
    def _generate_chunk_id(self, document_id: str, chunk_number: int, content: str) -> str:
        """Generate a unique chunk ID."""
        try:
            # Create a hash of the content for uniqueness
            content_hash = hashlib.md5(content.encode()).hexdigest()[:8]
            return f"{document_id}_chunk_{chunk_number}_{content_hash}"
        except Exception as e:
            logger.warning(f"⚠️ Hash generation failed: {e}")
            return f"{document_id}_chunk_{chunk_number}"
    
    async def _post_process_chunks(self, chunks: List[DocumentChunk], content_type: str) -> List[DocumentChunk]:
        """Post-process chunks for quality and consistency."""
        try:
            processed_chunks = []
            
            for i, chunk in enumerate(chunks):
                # Skip chunks that are too small
                if len(chunk.content) < self.min_chunk_size:
                    continue
                
                # Calculate overlap with previous chunk
                if i > 0:
                    prev_chunk = chunks[i-1]
                    overlap = self._calculate_overlap(prev_chunk.content, chunk.content)
                    chunk.overlap_size = overlap
                
                # Clean chunk content
                chunk.content = self._clean_chunk_content(chunk.content, content_type)
                
                # Update metadata
                chunk.metadata = chunk.metadata or {}
                chunk.metadata["processed"] = True
                chunk.metadata["quality_score"] = self._calculate_quality_score(chunk)
                
                processed_chunks.append(chunk)
            
            return processed_chunks
            
        except Exception as e:
            logger.error(f"❌ Post-processing failed: {e}")
            return chunks
    
    def _calculate_overlap(self, prev_content: str, current_content: str) -> int:
        """Calculate overlap between consecutive chunks."""
        try:
            # Simple overlap calculation: find common ending/beginning
            prev_words = prev_content.split()[-10:]  # Last 10 words
            current_words = current_content.split()[:10]  # First 10 words
            
            overlap_count = 0
            for i, word in enumerate(prev_words):
                if i < len(current_words) and word == current_words[i]:
                    overlap_count += 1
                else:
                    break
            
            return overlap_count
            
        except Exception as e:
            logger.warning(f"⚠️ Overlap calculation failed: {e}")
            return 0
    
    def _clean_chunk_content(self, content: str, content_type: str) -> str:
        """Clean chunk content for consistency."""
        try:
            # Remove excessive whitespace
            content = re.sub(r'\s+', ' ', content.strip())
            
            # Remove leading/trailing punctuation
            content = re.sub(r'^[^\w\s]+', '', content)
            content = re.sub(r'[^\w\s]+$', '', content)
            
            return content
            
        except Exception as e:
            logger.warning(f"⚠️ Content cleaning failed: {e}")
            return content
    
    def _calculate_quality_score(self, chunk: DocumentChunk) -> float:
        """Calculate quality score for a chunk."""
        try:
            score = 0.0
            
            # Size score (optimal size gets higher score)
            if self.min_chunk_size <= chunk.chunk_size <= self.max_chunk_size:
                score += 0.4
            elif chunk.chunk_size < self.min_chunk_size:
                score += 0.1
            else:
                score += 0.2
            
            # Content quality indicators
            if chunk.content and len(chunk.content.strip()) > 0:
                score += 0.3
            
            # Metadata completeness
            if chunk.metadata and len(chunk.metadata) > 3:
                score += 0.2
            
            # Parent section information
            if chunk.parent_section:
                score += 0.1
            
            return min(score, 1.0)
            
        except Exception as e:
            logger.warning(f"⚠️ Quality score calculation failed: {e}")
            return 0.5
    
    def _generate_chunking_metadata(
        self, 
        original_content: str, 
        chunks: List[DocumentChunk], 
        strategy: ChunkingStrategy, 
        content_type: str
    ) -> Dict[str, Any]:
        """Generate comprehensive metadata about the chunking process."""
        try:
            total_content_length = len(original_content)
            total_chunks = len(chunks)
            
            if total_chunks == 0:
                return {"error": "No chunks generated"}
            
            # Calculate statistics
            chunk_sizes = [chunk.chunk_size for chunk in chunks]
            avg_chunk_size = sum(chunk_sizes) / len(chunk_sizes)
            min_chunk_size = min(chunk_sizes)
            max_chunk_size = max(chunk_sizes)
            
            # Calculate overlap statistics
            overlap_sizes = [chunk.overlap_size for chunk in chunks if chunk.overlap_size > 0]
            avg_overlap = sum(overlap_sizes) / len(overlap_sizes) if overlap_sizes else 0
            
            # Quality statistics
            quality_scores = [chunk.metadata.get("quality_score", 0) for chunk in chunks if chunk.metadata]
            avg_quality = sum(quality_scores) / len(quality_scores) if quality_scores else 0
            
            return {
                "original_content_length": total_content_length,
                "total_chunks": total_chunks,
                "chunking_strategy": strategy.value,
                "content_type": content_type,
                "chunk_size_stats": {
                    "average": round(avg_chunk_size, 2),
                    "minimum": min_chunk_size,
                    "maximum": max_chunk_size,
                    "total": sum(chunk_sizes)
                },
                "overlap_stats": {
                    "average": round(avg_overlap, 2),
                    "chunks_with_overlap": len(overlap_sizes)
                },
                "quality_stats": {
                    "average_score": round(avg_quality, 3),
                    "high_quality_chunks": len([s for s in quality_scores if s > 0.7])
                },
                "chunk_types": {
                    chunk_type: len([c for c in chunks if c.chunk_type == chunk_type])
                    for chunk_type in set(c.chunk_type for c in chunks)
                }
            }
            
        except Exception as e:
            logger.error(f"❌ Metadata generation failed: {e}")
            return {"error": f"Metadata generation failed: {str(e)}"}

# Global instance
_intelligent_chunking = None

def get_intelligent_chunking() -> IntelligentChunkingSystem:
    """Get the global intelligent chunking instance."""
    global _intelligent_chunking
    
    if _intelligent_chunking is None:
        _intelligent_chunking = IntelligentChunkingSystem()
    
    return _intelligent_chunking
