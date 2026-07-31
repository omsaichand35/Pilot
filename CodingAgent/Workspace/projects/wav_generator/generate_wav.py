#!/usr/bin/env python3
"""
Generates song.wav from scratch using math.sin
No audio libraries - pure byte-by-byte WAV construction
"""

import math
import struct


SAMPLE_RATE = 44100
BIT_DEPTH = 16
MAX_AMPLITUDE = 32767  # 2^15 - 1 for 16-bit signed
NUM_CHANNELS = 1

# Note frequencies (A4 = 440 Hz, equal temperament)
NOTE_FREQUENCIES = {
    'C4': 261.63,
    'D4': 293.66,
    'E4': 329.63,
    'F4': 349.23,
    'G4': 392.00,
    'A4': 440.00,
    'B4': 493.88,
    'C5': 523.25,
    'D5': 587.33,
    'E5': 659.25,
    'F5': 698.46,
    'G5': 783.99,
    'A5': 880.00,
    'REST': 0.0,
}

# Twinkle Twinkle Little Star
# Format: (note_name, duration_in_beats)
# 1 beat = quarter note at 120 BPM = 0.5 seconds
SONG_NOTES = [
    ('C4', 1), ('C4', 1), ('G4', 1), ('G4', 1),
    ('A4', 1), ('A4', 1), ('G4', 2),
    ('F4', 1), ('F4', 1), ('E4', 1), ('E4', 1),
    ('D4', 1), ('D4', 1), ('C4', 2),
    ('G4', 1), ('G4', 1), ('F4', 1), ('F4', 1),
    ('E4', 1), ('E4', 1), ('D4', 2),
    ('G4', 1), ('G4', 1), ('F4', 1), ('F4', 1),
    ('E4', 1), ('E4', 1), ('D4', 2),
    ('C4', 1), ('C4', 1), ('G4', 1), ('G4', 1),
    ('A4', 1), ('A4', 1), ('G4', 2),
    ('F4', 1), ('F4', 1), ('E4', 1), ('E4', 1),
    ('D4', 1), ('D4', 1), ('C4', 2),
]

BPM = 120
BEAT_DURATION = 60.0 / BPM  # seconds per beat


def generate_sine_wave(frequency: float, duration: float, sample_rate: int = SAMPLE_RATE) -> bytes:
    """Generate 16-bit PCM sine wave data for a given frequency and duration."""
    if frequency == 0.0:  # REST
        num_samples = int(duration * sample_rate)
        return b'\x00\x00' * num_samples

    num_samples = int(duration * sample_rate)
    samples = []
    for i in range(num_samples):
        t = i / sample_rate
        sample = math.sin(2 * math.pi * frequency * t) + math.cos(2 * math.pi * frequency * t)
        # Apply envelope to avoid clicks (fade in/out)
        envelope = 1.0
        fade_samples = min(100, num_samples // 10)
        if i < fade_samples:
            envelope = i / fade_samples
        elif i > num_samples - fade_samples:
            envelope = (num_samples - i) / fade_samples
        sample *= envelope * 0.5  # 0.5 to leave headroom
        pcm_value = int(sample * MAX_AMPLITUDE)
        pcm_value = max(-32768, min(32767, pcm_value))
        samples.append(struct.pack('<h', pcm_value))
    return b''.join(samples)


def build_wav_header(data_size: int, sample_rate: int = SAMPLE_RATE,
                     bit_depth: int = BIT_DEPTH, num_channels: int = NUM_CHANNELS) -> bytes:
    """Construct a valid WAV file header."""
    byte_rate = sample_rate * num_channels * bit_depth // 8
    block_align = num_channels * bit_depth // 8

    # RIFF chunk
    riff_chunk = struct.pack('<4sI4s',
        b'RIFF',
        36 + data_size,  # file size - 8
        b'WAVE'
    )

    # fmt chunk
    fmt_chunk = struct.pack('<4sIHHIIHH',
        b'fmt ',
        16,           # chunk size for PCM
        1,            # audio format (1 = PCM)
        num_channels,
        sample_rate,
        byte_rate,
        block_align,
        bit_depth
    )

    # data chunk
    data_chunk = struct.pack('<4sI',
        b'data',
        data_size
    )

    return riff_chunk + fmt_chunk + data_chunk


def main():
    print("Generating song.wav...")

    # Generate audio data for each note
    audio_data = bytearray()
    for note_name, beats in SONG_NOTES:
        frequency = NOTE_FREQUENCIES[note_name]
        duration = beats * BEAT_DURATION
        wave_data = generate_sine_wave(frequency, duration)
        audio_data.extend(wave_data)

    # Build header and write file
    header = build_wav_header(len(audio_data))
    with open('song.wav', 'wb') as f:
        f.write(header)
        f.write(audio_data)

    print(f"Done! Generated song.wav ({len(audio_data)} bytes of audio data)")
    print(f"Duration: {len(audio_data) / (SAMPLE_RATE * 2):.2f} seconds")


if __name__ == '__main__':
    main()