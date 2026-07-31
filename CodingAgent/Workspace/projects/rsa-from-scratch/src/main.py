#!/usr/bin/env python3
"""
RSA Demo: Generate keypair, encrypt text file, decrypt and verify.

This script demonstrates the complete RSA workflow:
1. Generate 1024-bit RSA keypair using Miller-Rabin primes
2. Read plaintext from file
3. Encrypt using PKCS#1 v1.5 padding
4. Write ciphertext to file
5. Decrypt and verify identical content
6. Print key sizes and timing statistics
"""

import os
import time
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from .rsa import (
    generate_keypair,
    encrypt,
    decrypt,
    pkcs1_v1_5_pad,
    pkcs1_v1_5_unpad,
)


def create_sample_plaintext(filepath: Path, content: str = None) -> None:
    """Create a sample plaintext file for demonstration."""
    if content is None:
        content = "RSA Demo: Short test message that easily fits in 117 bytes."
    
    filepath.write_text(content, encoding='utf-8')
    print(f"Created plaintext file: {filepath} ({len(content)} chars, {len(content.encode('utf-8'))} bytes)")


def format_bytes(size: int) -> str:
    """Format byte size in human-readable form."""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} TB"


def format_time(seconds: float) -> str:
    """Format time in human-readable form."""
    if seconds < 0.001:
        return f"{seconds * 1_000_000:.2f} µs"
    elif seconds < 1:
        return f"{seconds * 1000:.2f} ms"
    else:
        return f"{seconds:.3f} s"


def print_key_info(n: int, e: int, d: int) -> None:
    """Print key information."""
    n_bits = n.bit_length()
    n_bytes = (n_bits + 7) // 8
    
    print("\n" + "=" * 60)
    print("KEY PAIR INFORMATION")
    print("=" * 60)
    print(f"Modulus (n) bit length:  {n_bits} bits")
    print(f"Modulus (n) byte length: {n_bytes} bytes")
    print(f"Public exponent (e):     {e} (0x{e:X})")
    print(f"Private exponent (d) bit length: {d.bit_length()} bits")
    print(f"Max plaintext per block: {n_bytes - 11} bytes (PKCS#1 v1.5)")
    print("=" * 60)


def main():
    """Main demonstration function."""
    print("=" * 60)
    print("RSA ASYMMETRIC ENCRYPTION DEMO (FROM MATHEMATICAL SCRATCH)")
    print("=" * 60)
    
    # File paths
    base_dir = Path(__file__).parent.parent
    plaintext_file = base_dir / "plaintext.txt"
    ciphertext_file = base_dir / "ciphertext.bin"
    decrypted_file = base_dir / "decrypted.txt"
    
    # Create sample plaintext if it doesn't exist
    if not plaintext_file.exists():
        create_sample_plaintext(plaintext_file)
    
    # Read plaintext
    print(f"\nReading plaintext from: {plaintext_file}")
    plaintext = plaintext_file.read_bytes()
    print(f"Plaintext size: {format_bytes(len(plaintext))} ({len(plaintext)} bytes)")
    
    # Generate keypair
    print("\nGenerating 1024-bit RSA keypair...")
    print("This may take a few seconds (Miller-Rabin prime generation)...")
    
    start_time = time.perf_counter()
    n, e, d = generate_keypair(1024)
    keygen_time = time.perf_counter() - start_time
    
    print(f"Key generation completed in {format_time(keygen_time)}")
    print_key_info(n, e, d)
    
    # Encrypt
    print("\nEncrypting plaintext...")
    start_time = time.perf_counter()
    ciphertext = encrypt(plaintext, (n, e))
    encrypt_time = time.perf_counter() - start_time
    
    print(f"Encryption completed in {format_time(encrypt_time)}")
    print(f"Ciphertext size: {format_bytes(len(ciphertext))} ({len(ciphertext)} bytes)")
    
    # Write ciphertext
    ciphertext_file.write_bytes(ciphertext)
    print(f"Ciphertext written to: {ciphertext_file}")
    
    # Decrypt
    print("\nDecrypting ciphertext...")
    start_time = time.perf_counter()
    decrypted = decrypt(ciphertext, (n, e, d))
    decrypt_time = time.perf_counter() - start_time
    
    print(f"Decryption completed in {format_time(decrypt_time)}")
    print(f"Decrypted size: {format_bytes(len(decrypted))} ({len(decrypted)} bytes)")
    
    # Write decrypted output
    decrypted_file.write_bytes(decrypted)
    print(f"Decrypted text written to: {decrypted_file}")
    
    # Verify
    print("\n" + "=" * 60)
    print("VERIFICATION")
    print("=" * 60)
    
    if decrypted == plaintext:
        print("[SUCCESS] Decrypted content matches original plaintext exactly!")
        print("[SUCCESS] RSA encryption/decryption round-trip verified.")
    else:
        print("[FAILURE] Decrypted content does NOT match original!")
        print(f"  Original length:  {len(plaintext)} bytes")
        print(f"  Decrypted length: {len(decrypted)} bytes")
        # Show first difference
        for i, (a, b) in enumerate(zip(plaintext, decrypted)):
            if a != b:
                print(f"  First difference at byte {i}: 0x{a:02x} vs 0x{b:02x}")
                break
        else:
            if len(plaintext) != len(decrypted):
                print(f"  Length mismatch: {len(plaintext)} vs {len(decrypted)}")
        sys.exit(1)
    
    # Print timing summary
    print("\n" + "=" * 60)
    print("TIMING SUMMARY")
    print("=" * 60)
    print(f"Key generation:  {format_time(keygen_time)}")
    print(f"Encryption:      {format_time(encrypt_time)}")
    print(f"Decryption:      {format_time(decrypt_time)}")
    print(f"Total:           {format_time(keygen_time + encrypt_time + decrypt_time)}")
    print("=" * 60)
    
    # Print key details for reference
    print(f"\nPublic Key (n, e):")
    print(f"  n = {n}")
    print(f"  e = {e}")
    print(f"\nPrivate Key (d):")
    print(f"  d = {d}")
    
    print("\nDemo completed successfully!")


if __name__ == "__main__":
    main()