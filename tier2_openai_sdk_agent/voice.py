"""this module contains an example of using voice  i.e single agent voice workflow"""
from agents.voice import SingleAgentVoiceWorkflow, VoicePipeline
import numpy as np
import sounddevice as sd
from scipy.io.wavfile import read
from scipy.signal import resample
from agents.voice import AudioInput
from agents import Agent, Runner

agent = Agent(
    name="Spanish",
    handoff_description="A spanish speaking agent.",
    instructions= "You're speaking to a human, so be polite and concise. respond in Spanish.",
    model="gpt-4o-mini",
)

async def main():
    pipeline = VoicePipeline(workflow=SingleAgentVoiceWorkflow(agent))
    samplerate, audio_data = read("output.wav")
    if audio_data.ndim > 1:
        audio_data = audio_data[:, 0] 

    if samplerate != 24000:
        print(f"Resampling from {samplerate} Hz to 24000 Hz...")
        duration = audio_data.shape[0] / samplerate
        target_length = int(24000 * duration)
        audio_data = resample(audio_data, target_length).astype(np.int16)
    else:
        audio_data = audio_data.astype(np.int16)
    
    audio_input = AudioInput(buffer=audio_data)

    result = await pipeline.run(audio_input)

    # Create an audio player using `sounddevice`
    player = sd.OutputStream(samplerate=24000, channels=1, dtype=np.int16)
    player.start()

    # Play the audio stream as it comes in
    async for event in result.stream():
        if event.type == "voice_stream_event_audio":
            player.write(event.data)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())