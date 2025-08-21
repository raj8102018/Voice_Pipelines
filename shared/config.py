"""
Centralized configuration management for the voice agent platform.

This module provides a unified way to manage configuration across all tiers,
including API keys, database connections, and environment-specific settings.
"""

import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Centralized configuration for the voice agent platform."""
    
    # =============================================================================
    # SHARED INFRASTRUCTURE CONFIGURATION
    # =============================================================================
    
    # Redis Configuration
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_PASSWORD: Optional[str] = os.getenv("REDIS_PASSWORD")
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    
    # Supabase Configuration
    SUPABASE_URL: Optional[str] = os.getenv("SUPABASE_URL")
    SUPABASE_KEY: Optional[str] = os.getenv("SUPABASE_KEY")
    SUPABASE_DB_URL: Optional[str] = os.getenv("SUPABASE_DB_URL")
    
    # =============================================================================
    # TIER 1: LIVEKIT AGENT CONFIGURATION
    # =============================================================================
    
    # LiveKit Configuration
    LIVEKIT_URL: str = os.getenv("LIVEKIT_URL", "")
    LIVEKIT_API_KEY: str = os.getenv("LIVEKIT_API_KEY", "")
    LIVEKIT_API_SECRET: str = os.getenv("LIVEKIT_API_SECRET", "")
    
    # SIP Configuration
    SIP_OUTBOUND_TRUNK_ID: Optional[str] = os.getenv("SIP_OUTBOUND_TRUNK_ID")
    SIP_INBOUND_TRUNK_ID: Optional[str] = os.getenv("SIP_INBOUND_TRUNK_ID")
    
    # =============================================================================
    # TIER 2: OPENAI SDK AGENT CONFIGURATION
    # =============================================================================
    
    # OpenAI Configuration
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    
    # ElevenLabs Configuration
    ELEVENLABS_STT_API_KEY: Optional[str] = os.getenv("ELEVENLABS_STT_API_KEY")
    ELEVENLABS_TTS_API_KEY: Optional[str] = os.getenv("ELEVENLABS_TTS_API_KEY")
    ELEVENLABS_DEFAULT_VOICE_ID: str = os.getenv("ELEVENLABS_DEFAULT_VOICE_ID", "y1adqrqs4jNaANXsIZnD")
    
    # Twilio Configuration
    TWILIO_ACCOUNT_SID: Optional[str] = os.getenv("TWILIO_ACCOUNT_SID")
    TWILIO_AUTH_TOKEN: Optional[str] = os.getenv("TWILIO_AUTH_TOKEN")
    TWILIO_PHONE_NUMBER: Optional[str] = os.getenv("TWILIO_PHONE_NUMBER")
    TWILIO_TRUNK_DOMAIN: Optional[str] = os.getenv("TWILIO_TRUNK_DOMAIN")
    
    # =============================================================================
    # TIER 3: REALTIME API CONFIGURATION
    # =============================================================================
    
    # Tier 3 specific configuration
    TIER3_AGENT_NAME: str = os.getenv("TIER3_AGENT_NAME", "tier3-realtime-agent")
    TIER3_OPENAI_MODEL: str = os.getenv("TIER3_OPENAI_MODEL", "gpt-4o-realtime-preview")
    TIER3_OPENAI_VOICE: str = os.getenv("TIER3_OPENAI_VOICE", "coral")
    
    # =============================================================================
    # APPLICATION CONFIGURATION
    # =============================================================================
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT: str = os.getenv("LOG_FORMAT", "%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    
    # Environment
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"
    
    # Performance
    AGENT_INIT_TIMEOUT: int = int(os.getenv("AGENT_INIT_TIMEOUT", "180"))
    PARTICIPANT_TIMEOUT: int = int(os.getenv("PARTICIPANT_TIMEOUT", "30"))
    
    # CORS and Security
    ALLOWED_ORIGINS: str = os.getenv("ALLOWED_ORIGINS", "*")
    TRUSTED_HOSTS: str = os.getenv("TRUSTED_HOSTS", "*")
    
    # Phone number to dial for outbound calls (used by make_call.py)
    PHONE_NUMBER_TO_DIAL: Optional[str] = os.getenv("PHONE_NUMBER_TO_DIAL")
    
    # =============================================================================
    # VALIDATION METHODS
    # =============================================================================
    
    @classmethod
    def validate_tier1_config(cls) -> list[str]:
        """Validate Tier 1 (LiveKit) configuration."""
        missing = []
        
        if not cls.LIVEKIT_URL:
            missing.append("LIVEKIT_URL")
        if not cls.LIVEKIT_API_KEY:
            missing.append("LIVEKIT_API_KEY")
        if not cls.LIVEKIT_API_SECRET:
            missing.append("LIVEKIT_API_SECRET")
        if not cls.OPENAI_API_KEY:
            missing.append("OPENAI_API_KEY")
            
        return missing
    
    @classmethod
    def validate_tier2_config(cls) -> list[str]:
        """Validate Tier 2 (OpenAI SDK) configuration."""
        missing = []
        
        if not cls.OPENAI_API_KEY:
            missing.append("OPENAI_API_KEY")
        if not cls.ELEVENLABS_STT_API_KEY:
            missing.append("ELEVENLABS_STT_API_KEY")
        if not cls.ELEVENLABS_TTS_API_KEY:
            missing.append("ELEVENLABS_TTS_API_KEY")
        if not cls.TWILIO_ACCOUNT_SID:
            missing.append("TWILIO_ACCOUNT_SID")
        if not cls.TWILIO_AUTH_TOKEN:
            missing.append("TWILIO_AUTH_TOKEN")
            
        return missing
    
    @classmethod
    def validate_tier3_config(cls) -> list[str]:
        """Validate Tier 3 (Realtime API) configuration."""
        missing = []
        
        if not cls.LIVEKIT_URL:
            missing.append("LIVEKIT_URL")
        if not cls.LIVEKIT_API_KEY:
            missing.append("LIVEKIT_API_KEY")
        if not cls.LIVEKIT_API_SECRET:
            missing.append("LIVEKIT_API_SECRET")
        if not cls.OPENAI_API_KEY:
            missing.append("OPENAI_API_KEY")
        if not cls.SIP_OUTBOUND_TRUNK_ID:
            missing.append("SIP_OUTBOUND_TRUNK_ID")
            
        return missing
    
    @classmethod
    def validate_shared_infrastructure(cls) -> list[str]:
        """Validate shared infrastructure configuration."""
        missing = []
        
        # Redis is optional but recommended
        if not cls.REDIS_HOST:
            missing.append("REDIS_HOST")
        if not cls.REDIS_PORT:
            missing.append("REDIS_PORT")
            
        # Supabase is optional but recommended for production
        if cls.ENVIRONMENT == "production":
            if not cls.SUPABASE_URL:
                missing.append("SUPABASE_URL")
            if not cls.SUPABASE_KEY:
                missing.append("SUPABASE_KEY")
                
        return missing


# Global config instance
config = Config()






