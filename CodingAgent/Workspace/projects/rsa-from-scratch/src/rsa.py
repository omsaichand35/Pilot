"""
RSA Asymmetric Encryption Implementation from Mathematical Scratch.

This module provides:
- RSA key pair generation (1024-bit primes via Miller-Rabin)
- PKCS#1 v1.5 padding for encryption
- Encryption and decryption functions
"""

import secrets
import math
from typing import Tuple, Union

from src.math_utils import (
    gcd,
    mod_inverse,
    is_probable_prime,
)


def generate_prime(bits: int) -> int:
    """
    Generate a random prime number of specified bit length.

    Args:
        bits: Number of bits for the prime (e.g., 512 for 1024-bit modulus)

    Returns:
        A probable prime number of the specified bit length
    """
    while True:
        # Generate random odd number of specified bit length
        # Ensure the highest bit is 1 to get the correct bit length
        # Ensure the lowest bit is 1 to make it odd
        candidate = secrets.randbits(bits)
        candidate |= (1 << (bits - 1)) | 1

        if is_probable_prime(candidate):
            return candidate


def generate_keypair(bits: int = 1024) -> Tuple[int, int, int]:
    """
    Generate an RSA key pair.

    Args:
        bits: Total bit length of the modulus n (default 1024)

    Returns:
        Tuple of (n, e, d) where:
        - n: modulus (public)
        - e: public exponent (typically 65537)
        - d: private exponent
    """
    if bits < 512:
        raise ValueError("Key size must be at least 512 bits")
    if bits % 2 != 0:
        raise ValueError("Key size must be even")

    # Each prime should be half the bit length
    prime_bits = bits // 2

    # Public exponent (commonly 65537 = 2^16 + 1)
    e = 65537

    while True:
        # Generate two distinct primes p and q
        p = generate_prime(prime_bits)
        q = generate_prime(prime_bits)

        # Ensure p != q
        if p == q:
            continue

        # Compute modulus n = p * q
        n = p * q

        # Compute Euler's totient φ(n) = (p-1)(q-1)
        phi = (p - 1) * (q - 1)

        # Verify e is coprime with φ(n)
        if gcd(e, phi) != 1:
            continue

        # Compute private exponent d = e^(-1) mod φ(n)
        d = mod_inverse(e, phi)

        # Verify the key pair works
        # Test encryption/decryption of a small value
        test_msg = 42
        encrypted = pow(test_msg, e, n)
        decrypted = pow(encrypted, d, n)
        if decrypted == test_msg:
            return (n, e, d)


def pkcs1_v1_5_pad(message: bytes, key_size: int) -> bytes:
    """
    Apply PKCS#1 v1.5 padding to message for encryption.

    Padding format: 0x00 || 0x02 || PS || 0x00 || message
    where PS is at least 8 non-zero random bytes.

    Args:
        message: The message bytes to pad
        key_size: Size of the RSA modulus in bits

    Returns:
        Padded message bytes of length key_size // 8

    Raises:
        ValueError: If message is too long for the key size
    """
    key_bytes = (key_size + 7) // 8
    max_message_len = key_bytes - 11  # 0x00, 0x02, 0x00, plus at least 8 bytes PS

    if len(message) > max_message_len:
        raise ValueError(
            f"Message too long: {len(message)} bytes, max is {max_message_len} bytes "
            f"for {key_size}-bit key"
        )

    # Generate padding string PS: at least 8 non-zero random bytes
    ps_len = key_bytes - 3 - len(message)  # 0x00, 0x02, 0x00 = 3 bytes overhead
    ps = secrets.token_bytes(ps_len)
    # Ensure no zero bytes in PS (PKCS#1 v1.5 requirement)
    ps = bytes(b if b != 0 else 1 for b in ps)

    # Construct padded message: 0x00 || 0x02 || PS || 0x00 || message
    padded = b'\x00\x02' + ps + b'\x00' + message
    return padded


def pkcs1_v1_5_unpad(padded: bytes, key_size: int) -> bytes:
    """
    Remove PKCS#1 v1.5 padding from decrypted message.

    Args:
        padded: The padded message bytes
        key_size: Size of the RSA modulus in bits

    Returns:
        Original message bytes

    Raises:
        ValueError: If padding format is invalid
    """
    key_bytes = (key_size + 7) // 8

    if len(padded) != key_bytes:
        raise ValueError(f"Invalid padded length: expected {key_bytes}, got {len(padded)}")

    # Check first two bytes: 0x00 0x02
    if padded[0] != 0x00 or padded[1] != 0x02:
        raise ValueError("Invalid PKCS#1 v1.5 padding: missing 0x00 0x02 header")

    # Find the separator 0x00
    try:
        separator_idx = padded.index(0x00, 2)
    except ValueError:
        raise ValueError("Invalid PKCS#1 v1.5 padding: no separator found")

    # PS must be at least 8 bytes
    ps_len = separator_idx - 2
    if ps_len < 8:
        raise ValueError(f"Invalid PKCS#1 v1.5 padding: PS too short ({ps_len} bytes)")

    # Verify PS contains no zero bytes
    if b'\x00' in padded[2:separator_idx]:
        raise ValueError("Invalid PKCS#1 v1.5 padding: PS contains zero byte")

    # Return message after separator
    return padded[separator_idx + 1:]


def encrypt(message: Union[str, bytes], public_key: Tuple[int, int]) -> bytes:
    """
    Encrypt a message using RSA with PKCS#1 v1.5 padding.

    Args:
        message: Plaintext message as string or bytes
        public_key: Tuple of (n, e) - modulus and public exponent

    Returns:
        Ciphertext as bytes
    """
    n, e = public_key
    key_size = n.bit_length()

    # Convert message to bytes if string
    if isinstance(message, str):
        message = message.encode('utf-8')

    # Apply PKCS#1 v1.5 padding
    padded = pkcs1_v1_5_pad(message, key_size)

    # Convert padded bytes to integer
    m = int.from_bytes(padded, 'big')

    # Ensure message is less than modulus
    if m >= n:
        raise ValueError("Padded message too large for modulus")

    # Encrypt: c = m^e mod n
    c = pow(m, e, n)

    # Convert ciphertext to bytes (fixed length = (key_size + 7) // 8)
    ciphertext = c.to_bytes((key_size + 7) // 8, 'big')
    return ciphertext


def decrypt(ciphertext: bytes, private_key: Tuple[int, int, int]) -> bytes:
    """
    Decrypt a ciphertext using RSA with PKCS#1 v1.5 padding removal.

    Args:
        ciphertext: Ciphertext bytes
        private_key: Tuple of (n, e, d) - modulus, public exponent, private exponent

    Returns:
        Decrypted plaintext as bytes
    """
    n, e, d = private_key
    key_size = n.bit_length()

    # Convert ciphertext to integer
    c = int.from_bytes(ciphertext, 'big')

    # Ensure ciphertext is less than modulus
    if c >= n:
        raise ValueError("Ciphertext too large for modulus")

    # Decrypt: m = c^d mod n
    m = pow(c, d, n)

    # Convert to bytes (fixed length = (key_size + 7) // 8)
    padded = m.to_bytes((key_size + 7) // 8, 'big')

    # Remove PKCS#1 v1.5 padding
    message = pkcs1_v1_5_unpad(padded, key_size)
    return message


def encrypt_file(input_path: str, output_path: str, public_key: Tuple[int, int]) -> None:
    """
    Encrypt a file using RSA.

    Note: RSA can only encrypt data smaller than the key size.
    For larger files, use hybrid encryption (RSA + AES).
    This function is for demonstration with small files only.

    Args:
        input_path: Path to plaintext file
        output_path: Path to write ciphertext
        public_key: Tuple of (n, e)
    """
    with open(input_path, 'rb') as f:
        plaintext = f.read()

    ciphertext = encrypt(plaintext, public_key)

    with open(output_path, 'wb') as f:
        f.write(ciphertext)


def decrypt_file(input_path: str, output_path: str, private_key: Tuple[int, int, int]) -> None:
    """
    Decrypt a file using RSA.

    Args:
        input_path: Path to ciphertext file
        output_path: Path to write plaintext
        private_key: Tuple of (n, e, d)
    """
    with open(input_path, 'rb') as f:
        ciphertext = f.read()

    plaintext = decrypt(ciphertext, private_key)

    with open(output_path, 'wb') as f:
        f.write(plaintext)


if __name__ == "__main__":
    # Quick self-test
    print("Testing RSA implementation...")
    n, e, d = generate_keypair(512)  # Smaller for quick test
    print(f"Generated keypair: n={n.bit_length()} bits, e={e}, d={d.bit_length()} bits")

    test_msg = b"Hello, RSA from scratch!"
    ciphertext = encrypt(test_msg, (n, e))
    print(f"Encrypted: {len(ciphertext)} bytes")

    decrypted = decrypt(ciphertext, (n, e, d))
    print(f"Decrypted: {decrypted}")

    assert decrypted == test_msg, "Round-trip failed!"
    print("Self-test passed!")