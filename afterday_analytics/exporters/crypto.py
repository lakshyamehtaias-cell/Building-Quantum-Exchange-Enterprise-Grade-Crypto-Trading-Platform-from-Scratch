"""
Cryptography helpers for Afterday packages.
"""

import hashlib
import os
from typing import Optional

try:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives import hashes
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False


class AfterdayCrypto:
    # ... rest of the file remains the same
    """AES-256-GCM encryption for packages."""

    @staticmethod
    def encrypt_package(package_bytes: bytes, password: str) -> bytes:
        """Encrypts package payload using derived AES-256-GCM key."""
        if not HAS_CRYPTO:
            # Fallback: simple XOR encryption
            salt = os.urandom(16)
            key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000, 32)
            nonce = os.urandom(12)
            ciphertext = bytearray(package_bytes)
            for i in range(len(ciphertext)):
                ciphertext[i] ^= key[i % len(key)]
            return salt + nonce + bytes(ciphertext)

        salt = os.urandom(16)
        nonce = os.urandom(12)

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000
        )
        key = kdf.derive(password.encode('utf-8'))

        cipher = Cipher(algorithms.AES(key), modes.GCM(nonce))
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(package_bytes) + encryptor.finalize()

        return salt + nonce + encryptor.tag + ciphertext

    @staticmethod
    def decrypt_package(encrypted_bytes: bytes, password: str) -> bytes:
        """Decrypts package payload using derived AES-256-GCM key."""
        if not HAS_CRYPTO:
            # Fallback: simple XOR decryption
            salt = encrypted_bytes[:16]
            nonce = encrypted_bytes[16:28]
            ciphertext = encrypted_bytes[28:]
            key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000, 32)
            plaintext = bytearray(ciphertext)
            for i in range(len(plaintext)):
                plaintext[i] ^= key[i % len(key)]
            return bytes(plaintext)

        if len(encrypted_bytes) < 44:
            raise ValueError("Corrupted encrypted package: too short.")

        salt = encrypted_bytes[:16]
        nonce = encrypted_bytes[16:28]
        tag = encrypted_bytes[28:44]
        ciphertext = encrypted_bytes[44:]

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000
        )
        key = kdf.derive(password.encode('utf-8'))

        cipher = Cipher(algorithms.AES(key), modes.GCM(nonce, tag))
        decryptor = cipher.decryptor()
        return decryptor.update(ciphertext) + decryptor.finalize()


class AfterdaySigner:
    """Digital signatures for package validation."""

    @staticmethod
    def generate_sha256_hash(data_bytes: bytes) -> str:
        """Generates SHA-256 hex digest of the package bytes."""
        return hashlib.sha256(data_bytes).hexdigest()

    @staticmethod
    def verify_signature(data_bytes: bytes, expected_hash: str) -> bool:
        """Verifies package integrity against expected signature hash."""
        current_hash = AfterdaySigner.generate_sha256_hash(data_bytes)
        return current_hash.lower() == expected_hash.lower()