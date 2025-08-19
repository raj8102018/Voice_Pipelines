"""This module contains the voicepipeline flow"""
import asyncio
import io
import os
import sys
import wave
import numpy as np
import sounddevice as sd
from typing import AsyncIterator

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
from shared.config import config

from agents import Agent
from agents.voice import (
    AudioInput,
    SingleAgentVoiceWorkflow,
    VoicePipeline,
    VoicePipelineConfig,
    TTSModelSettings,
    STTModel,
    STTModelSettings,
    StreamedAudioInput,
    StreamedTranscriptionSession,
    TTSModel
)
from elevenlabs.client import AsyncElevenLabs

# --- 1. Configuration ---
# Load API keys from shared config
ELEVENLABS_STT_API_KEY = config.ELEVENLABS_STT_API_KEY
ELEVENLABS_TTS_API_KEY = config.ELEVENLABS_TTS_API_KEY

DEFAULT_VOICE_ID = config.ELEVENLABS_DEFAULT_VOICE_ID # A default voice for testing
SAMPLERATE = 24000 # Sample rate for both recording and playback
DURATION = 5 # Recording duration in seconds

# --- 2. Initialize ElevenLabs Clients ---
if not ELEVENLABS_STT_API_KEY:
    raise ValueError("ELEVENLABS_STT_API_KEY not found in .env file.")
stt_client = AsyncElevenLabs(api_key=ELEVENLABS_STT_API_KEY)

if not ELEVENLABS_TTS_API_KEY:
    raise ValueError("ELEVENLABS_TTS_API_KEY not found in .env file.")
tts_client = AsyncElevenLabs(api_key=ELEVENLABS_TTS_API_KEY)


# --- 3. Define the Agent ---
voice_agent = Agent(
    name="voice_agent",
    instructions="You are a voice agent that can answer questions and help with tasks. Your name in ELVIS",
    model="gpt-4o-mini"
)

# --- 4. Custom Speech-to-Text (STT) Model ---
class ElevenLabsSTT(STTModel):
    """A non-streaming STT implementation using a dedicated ElevenLabs client."""
    
    @property
    def model_name(self) -> str:
        return "scribe_v1"

    # FIX: The method signature is updated to accept all arguments passed by the VoicePipeline.
    async def transcribe(
        self,
        input: AudioInput,
        settings: STTModelSettings,
        trace_include_sensitive_data: bool = False,
        trace_include_sensitive_audio_data: bool = False,
    ) -> str:
        """Transcribes a complete audio buffer by converting it to WAV format in memory."""
        try:
            wav_io = io.BytesIO()
            with wave.open(wav_io, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)  # 16-bit audio
                wf.setframerate(SAMPLERATE) # Use consistent sample rate
                wf.writeframes(input.buffer.tobytes())
            wav_io.seek(0)
            
            # Use the dedicated STT client
            response = await stt_client.speech_to_text.convert(file=wav_io, model_id=self.model_name)
            print(f"User said: '{response.text}'")
            return response.text
        except Exception as e:
            print(f"Error during STT transcription: {e}")
            return ""

    async def create_session(self, input: StreamedAudioInput, settings: STTModelSettings, **kwargs) -> StreamedTranscriptionSession:
        """Streaming is not implemented for this simplified example."""
        raise NotImplementedError("Real-time streaming transcription is not implemented.")

# --- 5. Custom Text-to-Speech (TTS) Model ---
class ElevenLabsTTS(TTSModel):
    """A streaming TTS implementation using a dedicated ElevenLabs client."""

    @property
    def model_name(self) -> str:
        return "eleven_turbo_v2"

    async def run(self, text: str, settings: TTSModelSettings) -> AsyncIterator[bytes]:
        """Runs the TTS model and streams the audio output asynchronously."""
        if not text or not text.strip():
            return

        voice_id = settings.voice if settings and settings.voice else DEFAULT_VOICE_ID
        
        # Use the dedicated TTS client
        # FIX: Removed 'await' to potentially reduce latency before streaming begins.
        audio_stream = tts_client.text_to_speech.stream(
            text=text,
            voice_id=voice_id,
            model_id=self.model_name,
            output_format=f"pcm_{SAMPLERATE}" # Use consistent sample rate
        )
        
        async for chunk in audio_stream:
            yield chunk

# --- 6. Main Execution ---
async def main():
    """Records audio, processes it through the voice pipeline, and plays the response."""
    
    # a. Define the voice pipeline configuration
    pipeline_config = VoicePipelineConfig(
        tts_settings=TTSModelSettings(
            # The agent's instructions are the primary driver for language.
            # This setting can be used for voice selection if needed.
            voice=DEFAULT_VOICE_ID 
        )
    )

    # b. Create the voice pipeline instance
    pipeline = VoicePipeline(
        workflow=SingleAgentVoiceWorkflow(voice_agent),
        config=pipeline_config
    )
    
    # c. Set our custom STT and TTS models
    pipeline.stt_model = ElevenLabsSTT()
    pipeline.tts_model = ElevenLabsTTS()

    # d. Record audio from the microphone
    print(f"Recording for {DURATION} seconds...")
    audio_data = sd.rec(int(DURATION * SAMPLERATE), samplerate=SAMPLERATE, channels=1, dtype='int16')
    sd.wait()  # Wait until recording is finished
    print("Recording complete! Processing...")
    
    audio_input = AudioInput(buffer=audio_data.flatten())

    # e. Run the pipeline and get the result
    result = await pipeline.run(audio_input)
    
    # f. Stream the audio response and play it
    response_audio = []
    async for event in result.stream():
        if event.type == "voice_stream_event_audio":
            response_audio.append(event.data)
            
    if response_audio:
        print("Playing response...")
        full_response = np.concatenate(response_audio, axis=0)
        sd.play(full_response, SAMPLERATE)
        sd.wait()
        print("Playback complete.")
    else:
        print("No audio response was generated.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nExiting program.")
