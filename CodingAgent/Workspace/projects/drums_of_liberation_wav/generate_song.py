import math
import struct
import sys

SAMPLE_RATE = 44100
BIT_DEPTH = 16
CHANNELS = 1
MAX_AMPLITUDE = 32767

A4_FREQ = 440.0
A4_MIDI = 69

NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

def note_to_freq(note_name: str, octave: int) -> float:
    """Convert note name (e.g., 'D', 'F#') and octave to frequency in Hz."""
    note_name = note_name.upper()
    if note_name not in NOTE_NAMES:
        raise ValueError(f"Invalid note name: {note_name}")
    semitone_index = NOTE_NAMES.index(note_name)
    midi_note = (octave + 1) * 12 + semitone_index
    return A4_FREQ * (2 ** ((midi_note - A4_MIDI) / 12.0))

def parse_note(note_str: str) -> float:
    """Parse note string like 'D4' or 'F#5' into frequency."""
    if len(note_str) == 2:
        name, octave_str = note_str[0], note_str[1]
    elif len(note_str) == 3:
        name, octave_str = note_str[:2], note_str[2]
    else:
        raise ValueError(f"Invalid note format: {note_str}")
    return note_to_freq(name, int(octave_str))

MELODY = [
    ('D5', 0.15), ('D5', 0.15), ('D5', 0.30), ('D5', 0.15), ('D5', 0.15), ('D5', 0.30),
    ('D5', 0.15), ('D5', 0.15), ('D5', 0.30), ('D5', 0.15), ('D5', 0.15), ('D5', 0.30),
    ('F5', 0.15), ('F5', 0.15), ('F5', 0.30), ('F5', 0.15), ('F5', 0.15), ('F5', 0.30),
    ('G5', 0.15), ('G5', 0.15), ('G5', 0.30), ('G5', 0.15), ('G5', 0.15), ('G5', 0.30),
    ('A#5', 0.15), ('A#5', 0.15), ('A#5', 0.30), ('A#5', 0.15), ('A#5', 0.15), ('A#5', 0.30),
    ('G5', 0.15), ('G5', 0.15), ('G5', 0.30), ('F5', 0.15), ('F5', 0.15), ('F5', 0.30),
    ('D5', 0.15), ('D5', 0.15), ('D5', 0.30), ('D5', 0.15), ('D5', 0.15), ('D5', 0.30),
    ('D5', 0.15), ('D5', 0.15), ('D5', 0.30), ('D5', 0.15), ('D5', 0.15), ('D5', 0.30),
    ('F5', 0.15), ('F5', 0.15), ('F5', 0.30), ('F5', 0.15), ('F5', 0.15), ('F5', 0.30),
    ('G5', 0.15), ('G5', 0.15), ('G5', 0.30), ('G5', 0.15), ('G5', 0.15), ('G5', 0.30),
    ('A#5', 0.15), ('A#5', 0.15), ('A#5', 0.30), ('A#5', 0.15), ('A#5', 0.15), ('A#5', 0.30),
    ('G5', 0.15), ('G5', 0.15), ('G5', 0.30), ('F5', 0.15), ('F5', 0.15), ('F5', 0.30),
    ('D5', 0.15), ('D5', 0.15), ('D5', 0.30), ('D5', 0.15), ('D5', 0.15), ('D5', 0.30),
    ('D5', 0.15), ('D5', 0.15), ('D5', 0.30), ('D5', 0.15), ('D5', 0.15), ('D5', 0.30),
    ('F5', 0.15), ('F5', 0.15), ('F5', 0.30), ('F5', 0.15), ('F5', 0.15), ('F5', 0.30),
    ('G5', 0.15), ('G5', 0.15), ('G5', 0.30), ('G5', 0.15), ('G5', 0.15), ('G5', 0.30),
    ('A#5', 0.15), ('A#5', 0.15), ('A#5', 0.30), ('A#5', 0.15), ('A#5', 0.15), ('A#5', 0.30),
    ('G5', 0.15), ('G5', 0.15), ('G5', 0.30), ('F5', 0.15), ('F5', 0.15), ('F5', 0.30),
    ('D5', 0.50), ('D5', 0.50), ('D5', 1.00),
]

def generate_tone(freq: float, duration: float, sample_rate: int = SAMPLE_RATE) -> list:
    """Generate sine wave samples for a given frequency and duration with envelope."""
    num_samples = int(duration * sample_rate)
    samples = []
    attack_time = 0.005
    release_time = 0.01
    attack_samples = int(attack_time * sample_rate)
    release_samples = int(release_time * sample_rate)
    
    for i in range(num_samples):
        t = i / sample_rate
        raw = math.sin(2 * math.pi * freq * t)
        
        if i < attack_samples:
            envelope = i / attack_samples
        elif i >= num_samples - release_samples:
            envelope = (num_samples - i) / release_samples
        else:
            envelope = 1.0
        
        sample = raw * envelope
        samples.append(sample)
    return samples

def write_wav(filename: str, samples: list, sample_rate: int = SAMPLE_RATE, bit_depth: int = BIT_DEPTH, channels: int = CHANNELS):
    """Write samples to a WAV file with proper headers."""
    num_samples = len(samples)
    bytes_per_sample = bit_depth // 8
    block_align = channels * bytes_per_sample
    byte_rate = sample_rate * block_align
    data_size = num_samples * block_align
    fmt_chunk_size = 16
    riff_chunk_size = 4 + (8 + fmt_chunk_size) + (8 + data_size)
    
    with open(filename, 'wb') as f:
        f.write(b'RIFF')
        f.write(struct.pack('<I', riff_chunk_size))
        f.write(b'WAVE')
        
        f.write(b'fmt ')
        f.write(struct.pack('<I', fmt_chunk_size))
        f.write(struct.pack('<H', 1))
        f.write(struct.pack('<H', channels))
        f.write(struct.pack('<I', sample_rate))
        f.write(struct.pack('<I', byte_rate))
        f.write(struct.pack('<H', block_align))
        f.write(struct.pack('<H', bit_depth))
        
        f.write(b'data')
        f.write(struct.pack('<I', data_size))
        
        for sample in samples:
            clamped = max(-1.0, min(1.0, sample))
            int_sample = int(clamped * MAX_AMPLITUDE)
            f.write(struct.pack('<h', int_sample))

def main():
    print("Generating Drums of Liberation melody...")
    all_samples = []
    
    for i, (note_str, duration) in enumerate(MELODY):
        freq = parse_note(note_str)
        tone_samples = generate_tone(freq, duration)
        all_samples.extend(tone_samples)
        if (i + 1) % 12 == 0:
            print(f"  Generated {i + 1}/{len(MELODY)} notes...")
    
    print(f"Total samples: {len(all_samples)}")
    print(f"Duration: {len(all_samples) / SAMPLE_RATE:.2f} seconds")
    
    write_wav('song.wav', all_samples)
    print("Written to song.wav")

if __name__ == '__main__':
    main()
