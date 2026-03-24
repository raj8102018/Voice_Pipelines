"""
Shared infrastructure package for the voice agent platform.

This package contains common code used by all tiers:
- Configuration management
- Database clients (Redis, Supabase)
- Data models
- Voice processing modules (STT/TTS)
- Knowledge processing and RAG management
"""

__version__ = "1.0.0"

# Knowledge processing and RAG modules
from . import rag

__all__ = [
    "rag",
]






