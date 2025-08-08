# tts_generator.py

import os
import asyncio
# from dotenv import load_dotenv
import wave
import numpy as np
import sounddevice as sd
from typing import AsyncIterator
from dotenv import load_dotenv
load_dotenv()

# Use the AsyncElevenLabs client for asynchronous operations
from elevenlabs.client import AsyncElevenLabs
from agents.voice.model import TTSModel, TTSModelSettings

# Load environment variables from a .env file
# load_dotenv()

# --- Configuration ---
# Make sure your .env file has ELEVENLABS_API_KEY="your_key_here"
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_TTS_API_KEY")
DEFAULT_VOICE_ID = "y1adqrqs4jNaANXsIZnD"  # A default voice for testing

# 1. Initialize the ASYNCHRONOUS ElevenLabs client
# It's good practice to check if the key exists.
if not ELEVENLABS_API_KEY:
    raise ValueError("ELEVENLABS_API_KEY not found in environment variables. Please set it in your .env file.")

elevenlabs_client = AsyncElevenLabs(api_key=ELEVENLABS_API_KEY)


class ElevenLabsTTSModel(TTSModel):
    """A custom, asynchronous TTSModel implementation for ElevenLabs,
    compatible with the OpenAI Agent SDK's VoicePipeline."""

    def __init__(self, model_id: str = "eleven_turbo_v2"):
        """Initializes the ElevenLabs TTS model.
        
        Args:
            model_id: The ElevenLabs model to use for synthesis.
        """
        self._model_id = model_id

    @property
    def model_name(self) -> str:
        """Returns the model identifier for this TTS instance."""
        return self._model_id

    # 2. The 'run' method must be an 'async def' and correctly handle the async generator pattern.
    async def run(self, text: str, settings: TTSModelSettings) -> AsyncIterator[bytes]:
        """
        Runs the ElevenLabs TTS model and streams the audio output asynchronously.
        
        Args:
            text: The text to convert to speech.
            settings: The settings to use for the TTS model, including the voice.
        
        Returns:
            An async iterator of audio data chunks in bytes.
        """
        # 3. Correctly handle the case of empty text for an async generator.
        # If the text is empty, we simply do nothing, and the generator will
        # finish without yielding any items.
        if text and text.strip():
            # Use the voice from settings, or fall back to a default.
            voice_id = settings.voice if settings and settings.voice else DEFAULT_VOICE_ID

            # 4. 'await' the asynchronous stream method
            audio_stream = elevenlabs_client.text_to_speech.stream(
                text=text,
                voice_id=voice_id,
                model_id=self.model_name,
                # For telephony with Twilio, you'll eventually need a format like 'pcm_8000'.
                # For local playback, 'pcm_24000' is a good choice.
                output_format="pcm_24000"
            )

            # 5. Use 'async for' to iterate over the asynchronous stream
            async for chunk in audio_stream:
                yield chunk


# --- Example Usage ---
# This part demonstrates how to use the class independently for testing.

async def example_run():
    """An example function to test the ElevenLabsTTSModel."""
    print("--- Testing ElevenLabsTTSModel ---")
    tts_model = ElevenLabsTTSModel()

    # Define settings for the test run
    test_settings = TTSModelSettings(voice=DEFAULT_VOICE_ID)
    test_text = "Hello, this is raj."

    print(f"Synthesizing text: '{test_text}'")

    audio_chunks = []
    # Use 'async for' to consume the asynchronous generator
    async for chunk in tts_model.run(test_text, settings=test_settings):
        if chunk:
            print(f"Received audio chunk of size: {len(chunk)}")
            audio_chunks.append(chunk)

    print(f"\nFinished streaming. Total chunks received: {len(audio_chunks)}")
    if not audio_chunks:
        print("No audio was generated. Please check your API key and that the input text was not empty.")
    # In a real application, these chunks would be played using a library like
    # 'sounddevice' or sent over a websocket to a client.
    # Save the audio chunks to a WAV file
    output_file = "output_audio.wav"
    with wave.open(output_file, 'wb') as wf:
        # Set WAV parameters
        sample_rate = 24000  # 24 kHz sample rate
        channels = 1  # Mono audio (single channel)
        sampwidth = 2  # PCM 16-bit audio

        wf.setnchannels(channels)
        wf.setsampwidth(sampwidth)
        wf.setframerate(sample_rate)

        # Write the audio chunks to the file
        for chunk in audio_chunks:
            # Convert bytes to numpy array
            audio_data = np.frombuffer(chunk, dtype=np.int16)

            # Write the numpy array to the WAV file
            wf.writeframes(audio_data.tobytes())

    print(f"Audio saved to {output_file}")


if __name__ == "__main__":
    # To run this test, ensure you have the required packages:
    # pip install "openai-agents[voice]" python-dotenv elevenlabs
    try:
        asyncio.run(example_run())
    except Exception as e:
        print(f"\nAn error occurred: {e}")
