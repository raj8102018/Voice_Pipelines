"This module records audio from the microphone and saves it to a WAV file."
ecording...")

# Record audio
audio = sd.rec(int(duration * samplerate), samplerate=samplerate, channels=1, dtype='int16')
sd.wait()  # Wait until recording is finished

print("Recording complete!")

# Save to WAV fileimport sounddevice as sd
import numpy as np
from scipy.io.wavfile import write

# Settings
duration = 5  # seconds
samplerate = 24000  # CD quality

print("R
write("output.wav", samplerate, audio)

print("Saved as output.wav")
