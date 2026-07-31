import math
import struct

# Audio settings
SAMPLE_RATE = 44100
BITS_PER_SAMPLE = 16
NUM_CHANNELS = 1
VOLUME = 0.5

# Note frequencies (Hz)
NOTES = {
    "C4": 261.63,
    "D4": 293.66,
    "E4": 329.63,
    "F4": 349.23,
    "G4": 392.00,
    "A4": 440.00,
    "B4": 493.88,
    "C5": 523.25,
    "REST": 0
}

# Twinkle Twinkle Little Star
SONG = [
    ("C4", 0.5), ("C4", 0.5),
    ("G4", 0.5), ("G4", 0.5),
    ("A4", 0.5), ("A4", 0.5),
    ("G4", 1.0),

    ("F4", 0.5), ("F4", 0.5),
    ("E4", 0.5), ("E4", 0.5),
    ("D4", 0.5), ("D4", 0.5),
    ("C4", 1.0)
]

pcm_data = bytearray()


def append_note(freq, duration):
    samples = int(SAMPLE_RATE * duration)

    attack = int(samples * 0.02)
    release = int(samples * 0.05)

    for i in range(samples):

        # Envelope to reduce clicking
        if i < attack:
            env = i / attack
        elif i > samples - release:
            env = (samples - i) / release
        else:
            env = 1.0

        if freq == 0:
            value = 0
        else:
            t = i / SAMPLE_RATE
            value = math.sin(2 * math.pi * freq * t)

        amplitude = int(32767 * VOLUME * env * value)
        pcm_data.extend(struct.pack("<h", amplitude))


for note, duration in SONG:
    append_note(NOTES[note], duration)


data_size = len(pcm_data)
chunk_size = 36 + data_size
byte_rate = SAMPLE_RATE * NUM_CHANNELS * BITS_PER_SAMPLE // 8
block_align = NUM_CHANNELS * BITS_PER_SAMPLE // 8

with open("song.wav", "wb") as f:
    # RIFF Header
    f.write(b"RIFF")
    f.write(struct.pack("<I", chunk_size))
    f.write(b"WAVE")

    # fmt chunk
    f.write(b"fmt ")
    f.write(struct.pack("<I", 16))
    f.write(struct.pack("<H", 1))               # PCM
    f.write(struct.pack("<H", NUM_CHANNELS))
    f.write(struct.pack("<I", SAMPLE_RATE))
    f.write(struct.pack("<I", byte_rate))
    f.write(struct.pack("<H", block_align))
    f.write(struct.pack("<H", BITS_PER_SAMPLE))

    # data chunk
    f.write(b"data")
    f.write(struct.pack("<I", data_size))
    f.write(pcm_data)

print("song.wav generated successfully!")