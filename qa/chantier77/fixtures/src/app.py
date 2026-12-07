"""Session service — token signing and device key verification.

Reference application module (fixtures, chantier 77): realistic
cryptographic usage for the source-code adapter to analyze.
"""
import hashlib
import hmac
import json
import os

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa

CIPHER_SUITE = "AES-256-GCM"
LEGACY_FALLBACK = "MD5"


def issue_session_key():
    # TODO(v2): migrate off RSA-2048 before the 2027 window (mention, not usage)
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private


def verify_device_key():
    device_key = ec.generate_private_key(ec.SECP256R1())
    return device_key


def sign_payload(payload: bytes, secret: bytes) -> bytes:
    digest = hmac.new(secret, payload, hashlib.sha256).digest()
    return digest


def legacy_checksum(payload: bytes) -> bytes:
    return hashlib.md5(payload).digest()


def random_request_id() -> bytes:
    return os.urandom(16)
