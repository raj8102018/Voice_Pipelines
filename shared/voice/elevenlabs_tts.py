"""
Shared ElevenLabs TTS implementation for the voice agent platform.

This module provides a unified TTS implementation that can be used
across all tiers of the voice agent platform.
"""

import logging
from typing import Optional, AsyncIterator
from elevenlabs.client import AsyncElevenLabs
from ..config import config

logger = logging.getLogger(__name__)


class ElevenLabsTTS:
    """ElevenLabs Text-to-Speech implementation."""
    
    def __init__(self, api_key: Optional[str] = None, model_id: str = "eleven_turbo_v2"):
        """Initialize ElevenLabs TTS."""
        self.api_key = api_key or config.ELEVENLABS_TTS_API_KEY
        self.model_id = model_id
        self.default_voice_id = config.ELEVENLABS_DEFAULT_VOICE_ID
        
        if not self.api_key:
            raise ValueError("ElevenLabs TTS API key is required")
        
        self.client = AsyncElevenLabs(api_key=self.api_key)
    
    async def synthesize_text(
        self, 
        text: str, 
        voice_id: Optional[str] = None,
        sample_rate: int = 24000
    ) -> AsyncIterator[bytes]:
        """Synthesize text to speech and stream audio chunks."""
        if not text or not text.strip():
            return
        
        voice_id = voice_id or self.default_voice_id
        
        try:
            # Stream audio from ElevenLabs
            audio_stream = self.client.text_to_speech.stream(
                text=text,
                voice_id=voice_id,
                model_id=self.model_id,
                output_format=f"pcm_{sample_rate}"
            )
            
            async for chunk in audio_stream:
                if chunk:
                    yield chunk
                    
        except Exception as e:
            logger.error(f"Error during TTS synthesis: {e}")
    
    async def synthesize_to_file(
        self, 
        text: str, 
        output_path: str,
        voice_id: Optional[str] = None
    ) -> bool:
        """Synthesize text to speech and save to file."""
        try:
            audio_chunks = []
            async for chunk in self.synthesize_text(text, voice_id):
                audio_chunks.append(chunk)
            
            if audio_chunks:
                with open(output_path, 'wb') as f:
                    for chunk in audio_chunks:
                        f.write(chunk)
                
                logger.debug(f"Saved TTS audio to {output_path}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error saving TTS to file {output_path}: {e}")
            return False
    
    def get_available_voices(self) -> list:
        """Get list of available voices."""
        try:
            voices = self.client.voices.get_all()
            return [{"id": voice.voice_id, "name": voice.name} for voice in voices.voices]
        except Exception as e:
            logger.error(f"Error getting available voices: {e}")
            return []










