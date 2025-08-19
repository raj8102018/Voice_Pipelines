"""
Shared ElevenLabs STT implementation for the voice agent platform.

This module provides a unified STT implementation that can be used
across all tiers of the voice agent platform.
"""

import io
import wave
import logging
from typing import Optional
from elevenlabs.client import AsyncElevenLabs
from ..config import config

logger = logging.getLogger(__name__)


class ElevenLabsSTT:
    """ElevenLabs Speech-to-Text implementation."""
    
    def __init__(self, api_key: Optional[str] = None, model_id: str = "scribe_v1"):
        """Initialize ElevenLabs STT."""
        self.api_key = api_key or config.ELEVENLABS_STT_API_KEY
        self.model_id = model_id
        
        if not self.api_key:
            raise ValueError("ElevenLabs STT API key is required")
        
        self.client = AsyncElevenLabs(api_key=self.api_key)
    
    async def transcribe_audio(self, audio_data: bytes, sample_rate: int = 24000) -> str:
        """Transcribe audio data to text."""
        try:
            # Convert audio data to WAV format
            wav_io = io.BytesIO()
            with wave.open(wav_io, 'wb') as wf:
                wf.setnchannels(1)  # Mono
                wf.setsampwidth(2)  # 16-bit
                wf.setframerate(sample_rate)
                wf.writeframes(audio_data)
            
            wav_io.seek(0)
            
            # Transcribe using ElevenLabs
            response = await self.client.speech_to_text.convert(
                file=wav_io,
                model_id=self.model_id
            )
            
            logger.debug(f"Transcribed audio: '{response.text}'")
            return response.text
            
        except Exception as e:
            logger.error(f"Error during STT transcription: {e}")
            return ""
    
    async def transcribe_file(self, file_path: str) -> str:
        """Transcribe audio from file."""
        try:
            with open(file_path, 'rb') as f:
                audio_data = f.read()
            
            return await self.transcribe_audio(audio_data)
            
        except Exception as e:
            logger.error(f"Error transcribing file {file_path}: {e}")
            return ""










