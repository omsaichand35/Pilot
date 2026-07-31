#!/usr/bin/env python3
"""
Generate a random strong password of 16 characters containing
uppercase, lowercase, numbers, and special characters.
"""

import secrets
import string
import sys


def generate_password(length: int = 16) -> str:
    """
    Generate a cryptographically secure password of specified length
    guaranteeing at least one character from each required class.
    """
    if length < 4:
        raise ValueError("Password length must be at least 4 to include all character classes")

    uppercase = string.ascii_uppercase
    lowercase = string.ascii_lowercase
    digits = string.digits
    special = string.punctuation

    all_chars = uppercase + lowercase + digits + special

    password_chars = [
        secrets.choice(uppercase),
        secrets.choice(lowercase),
        secrets.choice(digits),
        secrets.choice(special),
    ]

    for _ in range(length - 4):
        password_chars.append(secrets.choice(all_chars))

    secrets.SystemRandom().shuffle(password_chars)

    return ''.join(password_chars)


def main() -> int:
    try:
        password = generate_password(16)
        print(password)
        return 0
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
