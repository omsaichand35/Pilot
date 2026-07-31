# WAV Generator

Run `python generate_wav.py` to create `song.wav` - a recognizable tune synthesized from pure math.

## Output

The script generates a 24-second WAV file playing "Twinkle Twinkle Little Star" using sine wave synthesis:
- Sample rate: 44.1 kHz
- Bit depth: 16-bit PCM
- Channels: Mono
- Duration: 24 seconds

No audio libraries used - pure Python `math.sin` and `struct.pack` for byte-by-byte WAV construction.