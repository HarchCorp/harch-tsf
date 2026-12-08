"""Tricky cases — FP/FN control fixture (chantier 78, founder axis #2).

Every construct here is an edge case for the contextual analysis:
mentions in comments are never usage findings; string literals are
declared configuration values; real API calls are always found; bare
identifiers/properties are not findings. The exact per-line assertions
live in tests/test_cbom.py (test_fpfn_tricky_python / _javascript).
"""
import hashlib, json

# TODO(future): migrate RSA-2048 and 3DES off the legacy path (mention only)
# see also: sha256 usage policy at https://internal/sha256-policy

CIPHERS = "AES-256-GCM"
LEGACY = "MD5"


def digest_stream(stream):
    # rsa.generate_private_key appears only in this comment — never a finding
    h = hashlib.sha256()
    return h.hexdigest()


def reference_not_call():
    fn = hashlib.sha384
    return fn


def sha3_variant(data):
    return hashlib.sha3_256(data).digest()


def bare_identifier_not_a_finding(sha256_count):
    return sha256_count + 1


def escaped_string_literal():
    return "fallback sha1 for v1 clients"


def comment_after_code(secret, payload):
    tag = hmac.new(secret, payload, hashlib.sha512)  # switch to sha3 one day
    return tag


import json as jsonlib  # non-crypto import — no finding
