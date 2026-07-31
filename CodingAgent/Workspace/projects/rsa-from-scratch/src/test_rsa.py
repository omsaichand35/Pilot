#!/usr/bin/env python3
"""
Unit tests for RSA implementation from mathematical scratch.

Tests cover:
- Miller-Rabin primality test on known primes and composites
- GCD and modular inverse correctness
- RSA key generation
- PKCS#1 v1.5 padding/unpadding
- RSA encrypt/decrypt round-trip on multiple messages
"""

import unittest
import sys
import secrets
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from src.math_utils import (
    gcd,
    extended_gcd,
    mod_inverse,
    is_probable_prime,
    generate_prime,
)
from src.rsa import (
    generate_keypair,
    pkcs1_v1_5_pad,
    pkcs1_v1_5_unpad,
    encrypt,
    decrypt,
)


class TestMathUtils(unittest.TestCase):
    """Tests for mathematical primitives in math_utils.py"""

    def test_gcd_basic(self):
        """Test GCD with basic known values."""
        self.assertEqual(gcd(48, 18), 6)
        self.assertEqual(gcd(18, 48), 6)
        self.assertEqual(gcd(17, 13), 1)  # Coprime
        self.assertEqual(gcd(0, 5), 5)
        self.assertEqual(gcd(5, 0), 5)
        self.assertEqual(gcd(0, 0), 0)
        self.assertEqual(gcd(1, 1), 1)
        self.assertEqual(gcd(1, 100), 1)

    def test_gcd_large_numbers(self):
        """Test GCD with larger numbers."""
        self.assertEqual(gcd(2**100, 2**50), 2**50)
        self.assertEqual(gcd(2**100 - 1, 2**50 - 1), 2**50 - 1)
        # Fibonacci numbers have gcd = 1
        self.assertEqual(gcd(144, 89), 1)
        # Large coprime numbers
        self.assertEqual(gcd(2**1000 + 1, 2**1000 - 1), 1)
        # Known GCD
        self.assertEqual(gcd(123456789, 987654321), 9)

    def test_extended_gcd(self):
        """Test extended Euclidean algorithm."""
        # gcd(48, 18) = 6, 48*(-1) + 18*3 = 6
        g, x, y = extended_gcd(48, 18)
        self.assertEqual(g, 6)
        self.assertEqual(48 * x + 18 * y, 6)

        # gcd(17, 13) = 1
        g, x, y = extended_gcd(17, 13)
        self.assertEqual(g, 1)
        self.assertEqual(17 * x + 13 * y, 1)

        # gcd(0, 5) = 5
        g, x, y = extended_gcd(0, 5)
        self.assertEqual(g, 5)
        self.assertEqual(0 * x + 5 * y, 5)

        # gcd(120, 23) = 1
        g, x, y = extended_gcd(120, 23)
        self.assertEqual(g, 1)
        self.assertEqual(120 * x + 23 * y, 1)

        # gcd(240, 46) = 2
        g, x, y = extended_gcd(240, 46)
        self.assertEqual(g, 2)
        self.assertEqual(240 * x + 46 * y, 2)

    def test_mod_inverse_basic(self):
        """Test modular inverse with known values."""
        # 3 * 7 = 21 ≡ 1 (mod 10)
        self.assertEqual(mod_inverse(3, 10), 7)
        # 7 * 3 = 21 ≡ 1 (mod 10)
        self.assertEqual(mod_inverse(7, 10), 3)
        # 17 * 53 = 901 ≡ 1 (mod 100)
        self.assertEqual(mod_inverse(17, 100), 53)
        # 5 * 5 = 25 ≡ 1 (mod 12)
        self.assertEqual(mod_inverse(5, 12), 5)
        # 11 * 11 = 121 ≡ 1 (mod 15)
        self.assertEqual(mod_inverse(11, 15), 11)

    def test_mod_inverse_rsa_typical(self):
        """Test modular inverse with typical RSA values."""
        # Common RSA: e=65537, phi=(p-1)(q-1)
        e = 65537
        # Small example: p=61, q=53, phi=3120
        phi = 3120
        d = mod_inverse(e, phi)
        self.assertEqual((e * d) % phi, 1)
        # Known value for this example: d = 2753
        self.assertEqual(d, 2753)

    def test_mod_inverse_nonexistent(self):
        """Test that ValueError is raised when inverse doesn't exist."""
        with self.assertRaises(ValueError):
            mod_inverse(2, 4)  # gcd(2, 4) = 2 != 1
        with self.assertRaises(ValueError):
            mod_inverse(6, 9)  # gcd(6, 9) = 3 != 1

    def test_miller_rabin_known_primes(self):
        """Test Miller-Rabin on known small primes."""
        known_primes = [
            2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47,
            53, 59, 61, 67, 71, 73, 79, 83, 89, 97,
            101, 103, 107, 109, 113, 127, 131, 137, 139, 149,
            151, 157, 163, 167, 173, 179, 181, 191, 193, 197, 199,
            211, 223, 227, 229, 233, 239, 241, 251, 257, 263, 269, 271,
            277, 281, 283, 293, 307, 311, 313, 317, 331, 337, 347, 349,
            353, 359, 367, 373, 379, 383, 389, 397, 401, 409, 419, 421,
            431, 433, 439, 443, 449, 457, 461, 463, 467, 479, 487, 491, 499,
        ]
        for p in known_primes:
            with self.subTest(prime=p):
                self.assertTrue(is_probable_prime(p), f"{p} should be prime")

    def test_miller_rabin_known_composites(self):
        """Test Miller-Rabin on known composites."""
        known_composites = [
            4, 6, 8, 9, 10, 12, 14, 15, 16, 18, 20, 21, 22, 24, 25,
            26, 27, 28, 30, 32, 33, 34, 35, 36, 38, 39, 40, 42, 44,
            45, 46, 48, 49, 50, 51, 52, 54, 55, 56, 57, 58, 60,
            62, 63, 64, 65, 66, 68, 69, 70, 72, 74, 75, 76, 77, 78,
            80, 81, 82, 84, 85, 86, 87, 88, 90, 91, 92, 93, 94, 95,
            96, 98, 99, 100,
            # Carmichael numbers (should be detected as composite)
            561, 1105, 1729, 2465, 2821, 6601, 8911, 10585, 15841,
            # Large composites
            1000000000000000000,  # 10^18
            2**20,  # 1048576
            3**15,  # 14348907
        ]
        for c in known_composites:
            with self.subTest(composite=c):
                self.assertFalse(is_probable_prime(c), f"{c} should be composite")

    def test_miller_rabin_edge_cases(self):
        """Test Miller-Rabin edge cases."""
        self.assertFalse(is_probable_prime(0))
        self.assertFalse(is_probable_prime(1))
        self.assertFalse(is_probable_prime(-1))
        self.assertFalse(is_probable_prime(-5))
        self.assertTrue(is_probable_prime(2))
        self.assertTrue(is_probable_prime(3))

    def test_miller_rabin_large_known_primes(self):
        """Test Miller-Rabin on larger known primes."""
        # Some larger known primes
        large_primes = [
            2147483647,      # 2^31 - 1 (Mersenne prime)
            2305843009213693951,  # 2^61 - 1 (Mersenne prime)
            1000000007,      # Common prime in competitive programming
            1000000009,
            1000003,         # 6-digit prime
            999999937,       # Largest prime < 10^9
        ]
        for p in large_primes:
            with self.subTest(prime=p):
                self.assertTrue(is_probable_prime(p, k=20), f"{p} should be prime")

    def test_generate_prime_bit_length(self):
        """Test that generated primes have correct bit length."""
        for bits in [16, 32, 64, 128, 256]:
            with self.subTest(bits=bits):
                p = generate_prime(bits)
                self.assertEqual(p.bit_length(), bits)
                self.assertTrue(is_probable_prime(p, k=20))

    def test_generate_prime_is_odd(self):
        """Test that generated primes are odd (except 2)."""
        for _ in range(10):
            p = generate_prime(64)
            self.assertEqual(p & 1, 1, "Prime should be odd")


class TestRSAKeyGeneration(unittest.TestCase):
    """Tests for RSA key generation."""

    def test_generate_keypair_default(self):
        """Test default 1024-bit key generation."""
        n, e, d = generate_keypair(1024)
        self.assertEqual(e, 65537)
        self.assertEqual(n.bit_length(), 1024)
        self.assertGreater(d, 0)
        # Verify n = p * q (indirectly by checking encryption/decryption)
        test_msg = 12345
        encrypted = pow(test_msg, e, n)
        decrypted = pow(encrypted, d, n)
        self.assertEqual(decrypted, test_msg)

    def test_generate_keypair_various_sizes(self):
        """Test key generation at various sizes."""
        for bits in [512, 768, 1024, 2048]:
            with self.subTest(bits=bits):
                n, e, d = generate_keypair(bits)
                self.assertEqual(n.bit_length(), bits)
                self.assertEqual(e, 65537)
                # Test round-trip
                test_msg = 42
                encrypted = pow(test_msg, e, n)
                decrypted = pow(encrypted, d, n)
                self.assertEqual(decrypted, test_msg)

    def test_generate_keypair_invalid_size(self):
        """Test that invalid key sizes raise ValueError."""
        with self.assertRaises(ValueError):
            generate_keypair(256)  # Too small
        with self.assertRaises(ValueError):
            generate_keypair(1023)  # Odd

    def test_keypair_distinct_primes(self):
        """Test that generated keypair uses distinct primes."""
        n, e, d = generate_keypair(512)
        # If p == q, then n would be a perfect square
        # Check that n is not a perfect square
        sqrt_n = int(n ** 0.5)
        self.assertNotEqual(sqrt_n * sqrt_n, n)

    def test_keypair_coprime_e_phi(self):
        """Test that e is coprime with phi(n)."""
        n, e, d = generate_keypair(512)
        # We can't directly compute phi without factoring n,
        # but we can verify that encryption/decryption works
        # which implies gcd(e, phi) = 1
        for msg in [1, 2, 3, 10, 100, 1000, 65536]:
            encrypted = pow(msg, e, n)
            decrypted = pow(encrypted, d, n)
            self.assertEqual(decrypted, msg)


class TestPKCS1Padding(unittest.TestCase):
    """Tests for PKCS#1 v1.5 padding."""

    def test_pad_unpad_roundtrip(self):
        """Test padding and unpadding round-trip."""
        key_size = 1024
        messages = [
            b"",
            b"a",
            b"hello world",
            b"The quick brown fox jumps over the lazy dog",
            b"x" * 100,
            bytes(range(256)),
            "Hello, 世界! 🌍".encode('utf-8'),
        ]
        for msg in messages:
            with self.subTest(msg=msg[:20]):
                padded = pkcs1_v1_5_pad(msg, key_size)
                self.assertEqual(len(padded), key_size // 8)
                unpadded = pkcs1_v1_5_unpad(padded, key_size)
                self.assertEqual(unpadded, msg)

    def test_pad_format(self):
        """Test that padding has correct format."""
        key_size = 1024
        msg = b"test"
        padded = pkcs1_v1_5_pad(msg, key_size)
        
        # Check format: 0x00 || 0x02 || PS || 0x00 || message
        self.assertEqual(padded[0], 0x00)
        self.assertEqual(padded[1], 0x02)
        
        # Find the separator 0x00
        separator_idx = padded.index(0x00, 2)
        self.assertGreater(separator_idx, 10)  # PS at least 8 bytes
        
        # Check PS contains no zeros
        ps = padded[2:separator_idx]
        self.assertNotIn(0, ps)
        self.assertGreaterEqual(len(ps), 8)
        
        # Check message follows separator
        self.assertEqual(padded[separator_idx + 1:], msg)

    def test_pad_different_each_time(self):
        """Test that padding produces different output each time (random PS)."""
        key_size = 1024
        msg = b"test message"
        padded1 = pkcs1_v1_5_pad(msg, key_size)
        padded2 = pkcs1_v1_5_pad(msg, key_size)
        # Very unlikely to be the same due to random PS
        self.assertNotEqual(padded1, padded2)
        # But both should unpad to same message
        self.assertEqual(pkcs1_v1_5_unpad(padded1, key_size), msg)
        self.assertEqual(pkcs1_v1_5_unpad(padded2, key_size), msg)

    def test_pad_message_too_long(self):
        """Test that ValueError is raised for too-long messages."""
        key_size = 1024
        max_len = key_size // 8 - 11
        msg = b"x" * (max_len + 1)
        with self.assertRaises(ValueError):
            pkcs1_v1_5_pad(msg, key_size)

    def test_unpad_invalid_format(self):
        """Test that ValueError is raised for invalid padding."""
        key_size = 1024
        # Wrong first byte
        bad = bytearray(b"\x01\x02" + b"\xff" * 100 + b"\x00" + b"test")
        bad.extend(b"\x00" * (key_size // 8 - len(bad)))
        with self.assertRaises(ValueError):
            pkcs1_v1_5_unpad(bytes(bad), key_size)
        
        # Wrong second byte
        bad = bytearray(b"\x00\x01" + b"\xff" * 100 + b"\x00" + b"test")
        bad.extend(b"\x00" * (key_size // 8 - len(bad)))
        with self.assertRaises(ValueError):
            pkcs1_v1_5_unpad(bytes(bad), key_size)
        
        # No separator
        bad = bytearray(b"\x00\x02" + b"\xff" * (key_size // 8 - 2))
        with self.assertRaises(ValueError):
            pkcs1_v1_5_unpad(bytes(bad), key_size)
        
        # PS too short
        bad = bytearray(b"\x00\x02" + b"\xff" * 5 + b"\x00" + b"test")
        bad.extend(b"\x00" * (key_size // 8 - len(bad)))
        with self.assertRaises(ValueError):
            pkcs1_v1_5_unpad(bytes(bad), key_size)
        
        # PS contains zero
        bad = bytearray(b"\x00\x02" + b"\xff\x00\xff" + b"\xff" * 100 + b"\x00" + b"test")
        bad.extend(b"\x00" * (key_size // 8 - len(bad)))
        with self.assertRaises(ValueError):
            pkcs1_v1_5_unpad(bytes(bad), key_size)

    def test_unpad_wrong_key_size(self):
        """Test unpad with wrong key size."""
        key_size = 1024
        msg = b"test"
        padded = pkcs1_v1_5_pad(msg, key_size)
        with self.assertRaises(ValueError):
            pkcs1_v1_5_unpad(padded, 2048)


class TestRSAEncryptDecrypt(unittest.TestCase):
    """Tests for RSA encryption and decryption."""

    def setUp(self):
        """Generate a keypair for testing."""
        self.n, self.e, self.d = generate_keypair(512)  # Smaller for speed
        self.key_size = 512

    def test_encrypt_decrypt_roundtrip(self):
        """Test encryption/decryption round-trip with various messages."""
        messages = [
            b"",
            b"a",
            b"hello",
            b"Hello, World!",
            b"The quick brown fox jumps over the lazy dog",
            bytes(range(100)),
            "Unicode: αβγδε ζηθικ λμνξο πρστυ φχψω".encode('utf-8'),
            "Emoji: 🎉🔐🚀".encode('utf-8'),
        ]
        for msg in messages:
            with self.subTest(msg=msg[:20]):
                ciphertext = encrypt(msg, self.n, self.e)
                plaintext = decrypt(ciphertext, self.n, self.d)
                self.assertEqual(plaintext, msg)

    def test_encrypt_decrypt_large_message(self):
        """Test encryption/decryption of message requiring multiple blocks."""
        # 512-bit key = 64 bytes, max payload per block = 64 - 11 = 53 bytes
        # Create a message larger than 53 bytes
        msg = b"x" * 200  # Will require 4 blocks
        ciphertext = encrypt(msg, self.n, self.e)
        plaintext = decrypt(ciphertext, self.n, self.d)
        self.assertEqual(plaintext, msg)

    def test_encrypt_decrypt_exact_block_boundary(self):
        """Test messages at exact block boundaries."""
        max_payload = self.key_size // 8 - 11  # 53 bytes for 512-bit
        for size in [1, max_payload - 1, max_payload, max_payload + 1, max_payload * 2, max_payload * 2 + 1]:
            with self.subTest(size=size):
                msg = b"y" * size
                ciphertext = encrypt(msg, self.n, self.e)
                plaintext = decrypt(ciphertext, self.n, self.d)
                self.assertEqual(plaintext, msg)

    def test_encrypt_returns_bytes(self):
        """Test that encrypt returns bytes."""
        msg = b"test"
        ciphertext = encrypt(msg, self.n, self.e)
        self.assertIsInstance(ciphertext, bytes)

    def test_decrypt_returns_bytes(self):
        """Test that decrypt returns bytes."""
        msg = b"test"
        ciphertext = encrypt(msg, self.n, self.e)
        plaintext = decrypt(ciphertext, self.n, self.d)
        self.assertIsInstance(plaintext, bytes)

    def test_different_keypairs(self):
        """Test that different keypairs produce different ciphertexts."""
        msg = b"same message"
        n1, e1, d1 = generate_keypair(512)
        n2, e2, d2 = generate_keypair(512)
        
        ct1 = encrypt(msg, n1, e1)
        ct2 = encrypt(msg, n2, e2)
        
        # Ciphertexts should be different (different n, different padding)
        self.assertNotEqual(ct1, ct2)
        
        # But each should decrypt correctly with its own key
        self.assertEqual(decrypt(ct1, n1, d1), msg)
        self.assertEqual(decrypt(ct2, n2, d2), msg)

    def test_encrypt_decrypt_deterministic_with_same_padding(self):
        """Test that same message with same padding encrypts to same ciphertext."""
        # This tests the raw RSA operation (without padding randomness)
        # We can't easily test this without exposing internals, but we can
        # verify that the mathematical operation is deterministic
        msg_int = 12345
        ct1 = pow(msg_int, self.e, self.n)
        ct2 = pow(msg_int, self.e, self.n)
        self.assertEqual(ct1, ct2)
        self.assertEqual(pow(ct1, self.d, self.n), msg_int)


class TestRSAIntegration(unittest.TestCase):
    """Integration tests for the complete RSA workflow."""

    def test_full_workflow_1024_bit(self):
        """Test complete workflow with 1024-bit keys."""
        # Generate keypair
        n, e, d = generate_keypair(1024)
        self.assertEqual(n.bit_length(), 1024)
        
        # Test message
        original = (
            "RSA Asymmetric Encryption Demo\n"
            "===============================\n\n"
            "This is a test message to demonstrate RSA encryption "
            "and decryption from mathematical scratch.\n\n"
            "The implementation includes:\n"
            "- Miller-Rabin primality test for 1024-bit primes\n"
            "- Euclidean algorithm for GCD\n"
            "- Extended Euclidean algorithm for modular inverse\n"
            "- PKCS#1 v1.5 padding\n"
            "- Pure Python implementation (no crypto libraries)\n"
        ).encode('utf-8')
        
        # Encrypt
        ciphertext = encrypt(original, n, e)
        
        # Decrypt
        decrypted = decrypt(ciphertext, n, d)
        
        # Verify
        self.assertEqual(decrypted, original)

    def test_multiple_encryptions_different_ciphertexts(self):
        """Test that encrypting the same message multiple times yields different ciphertexts."""
        n, e, d = generate_keypair(512)
        msg = b"test message"
        
        ciphertexts = [encrypt(msg, n, e) for _ in range(5)]
        
        # All ciphertexts should be different (due to random padding)
        for i in range(len(ciphertexts)):
            for j in range(i + 1, len(ciphertexts)):
                self.assertNotEqual(ciphertexts[i], ciphertexts[j])
        
        # But all should decrypt to the same message
        for ct in ciphertexts:
            self.assertEqual(decrypt(ct, n, d), msg)

    def test_encrypt_decrypt_all_byte_values(self):
        """Test encryption/decryption of all possible byte values."""
        n, e, d = generate_keypair(512)
        # Create message with all byte values 0-255
        msg = bytes(range(256))
        ciphertext = encrypt(msg, n, e)
        plaintext = decrypt(ciphertext, n, d)
        self.assertEqual(plaintext, msg)

    def test_large_file_simulation(self):
        """Test encryption/decryption of a larger 'file' (multiple KB)."""
        n, e, d = generate_keypair(1024)
        # Simulate a ~10KB file
        msg = b"Block " + b"x" * 10000
        ciphertext = encrypt(msg, n, e)
        plaintext = decrypt(ciphertext, n, d)
        self.assertEqual(plaintext, msg)


class TestMathematicalProperties(unittest.TestCase):
    """Tests verifying mathematical properties of RSA."""

    def test_euler_theorem(self):
        """Test that m^(ed) ≡ m (mod n) for various messages."""
        n, e, d = generate_keypair(512)
        # Test with various messages
        for msg in [0, 1, 2, 3, 10, 100, 1000, 65536, 2**20, n - 1]:
            with self.subTest(msg=msg):
                encrypted = pow(msg, e, n)
                decrypted = pow(encrypted, d, n)
                self.assertEqual(decrypted, msg % n)

    def test_chinese_remainder_theorem_implicit(self):
        """Test that decryption works correctly (implicitly uses CRT)."""
        n, e, d = generate_keypair(512)
        # The implementation uses pow(c, d, n) which Python optimizes
        # This tests that the mathematical result is correct
        for _ in range(20):
            msg = secrets.randbelow(n)
            encrypted = pow(msg, e, n)
            decrypted = pow(encrypted, d, n)
            self.assertEqual(decrypted, msg)

    def test_public_exponent_properties(self):
        """Test that public exponent e=65537 has correct properties."""
        n, e, d = generate_keypair(512)
        self.assertEqual(e, 65537)
        # 65537 = 2^16 + 1 (Fermat prime)
        self.assertEqual(e, 2**16 + 1)
        # Should be prime
        self.assertTrue(is_probable_prime(e))

    def test_private_exponent_size(self):
        """Test that private exponent d is reasonably large."""
        n, e, d = generate_keypair(512)
        # d should be roughly the same size as n
        self.assertGreater(d.bit_length(), 256)  # At least half the bits


if __name__ == "__main__":
    # Run with verbosity
    unittest.main(verbosity=2)