"""
Mathematical primitives for RSA implementation.

This module provides:
- Miller-Rabin primality test for large numbers (1024-bit)
- Greatest Common Divisor (GCD) via Euclidean algorithm
- Extended Euclidean Algorithm for modular inverse
- Secure random prime generation using secrets module
"""

import secrets
import math
from typing import Tuple


def gcd(a: int, b: int) -> int:
    """
    Compute the Greatest Common Divisor of a and b using Euclidean algorithm.

    Args:
        a: First integer
        b: Second integer

    Returns:
        The greatest common divisor of a and b
    """
    while b != 0:
        a, b = b, a % b
    return a


def extended_gcd(a: int, b: int) -> Tuple[int, int, int]:
    """
    Extended Euclidean Algorithm.

    Returns (g, x, y) such that a*x + b*y = g = gcd(a, b)

    Args:
        a: First integer
        b: Second integer

    Returns:
        Tuple of (gcd, x, y) where x and y are Bézout coefficients
    """
    if a == 0:
        return b, 0, 1

    g, x1, y1 = extended_gcd(b % a, a)
    x = y1 - (b // a) * x1
    y = x1
    return g, x, y


def mod_inverse(e: int, phi: int) -> int:
    """
    Compute the modular multiplicative inverse of e modulo phi.

    Returns d such that (e * d) % phi == 1

    Args:
        e: The integer to find inverse for (typically public exponent)
        phi: The modulus (typically φ(n) = (p-1)(q-1))

    Returns:
        The modular inverse d

    Raises:
        ValueError: If modular inverse does not exist (e and phi not coprime)
    """
    g, x, _ = extended_gcd(e, phi)
    if g != 1:
        raise ValueError(f"Modular inverse does not exist: gcd({e}, {phi}) = {g}")
    return x % phi


def is_probable_prime(n: int, k: int = 40) -> bool:
    """
    Miller-Rabin primality test.

    Determines if n is probably prime with probability of error < 4^(-k).
    For 1024-bit numbers, k=40 gives error probability < 2^-80.

    Args:
        n: The number to test for primality (must be > 2)
        k: Number of test rounds (default 40 for cryptographic security)

    Returns:
        True if n is probably prime, False if definitely composite
    """
    if n < 2:
        return False
    if n == 2 or n == 3:
        return True
    if n % 2 == 0:
        return False

    # Write n-1 as d * 2^s with d odd
    s = 0
    d = n - 1
    while d % 2 == 0:
        d //= 2
        s += 1

    # Perform k rounds of testing
    for _ in range(k):
        # Choose random a in [2, n-2]
        a = secrets.randbelow(n - 3) + 2

        # Compute x = a^d mod n
        x = pow(a, d, n)

        if x == 1 or x == n - 1:
            continue

        # Repeat s-1 times: x = x^2 mod n
        for _ in range(s - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            # If we never got x == n-1, n is composite
            return False

    return True


def generate_prime(bits: int) -> int:
    """
    Generate a random prime number of specified bit length.

    Args:
        bits: Number of bits for the prime (e.g., 512 for 1024-bit modulus)

    Returns:
        A probable prime number of the specified bit length
    """
    if bits < 2:
        raise ValueError("Prime bit length must be at least 2")

    while True:
        # Generate random odd number of specified bit length
        # Ensure the highest bit is 1 to get the correct bit length
        # Ensure the lowest bit is 1 to make it odd
        candidate = secrets.randbits(bits)
        candidate |= (1 << (bits - 1)) | 1

        if is_probable_prime(candidate):
            return candidate
