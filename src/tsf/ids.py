"""Deterministic identifiers (chantier 74).

All ids are content/time derived, lowercase, prefixed and collision-safe
under the contract patterns:
  obs_*  observations   (8-32 hex)
  ev_*   evidence       (8-32 hex)
  run_*  discovery runs (6-24 hex)
  org_*  organizations  (4-16 hex)
  eng_*  engagements    (4-16 hex)

Determinism: ids derive from a hash of (kind, subject/purpose, salt).
The salt defaults to a random token so identical payloads get distinct
ids across calls — EXCEPT content-addressed evidence ids, where the
sha256 of the artifact bytes is the identity (same bytes, same id).
"""
import hashlib
import secrets


def _hex(kind, payload, n):
    h = hashlib.sha256(("%s\x00%s" % (kind, payload)).encode("utf-8")).hexdigest()
    return "%s_%s" % (kind, h[:n])


def new_observation_id(subject):
    """Deterministic-in-subject, random-in-time observation id."""
    return _hex("obs", "%s\x00%s" % (subject, secrets.token_hex(8)), 12)


def new_evidence_id(sha256):
    """Content-addressed: same artifact bytes -> same evidence id."""
    return _hex("ev", sha256, 12)


def new_run_id(engagement_id):
    return _hex("run", "%s\x00%s" % (engagement_id, secrets.token_hex(6)), 10)


def new_org_id(name):
    return _hex("org", "%s\x00%s" % (name, secrets.token_hex(4)), 8)


def new_engagement_id(org_id):
    return _hex("eng", "%s\x00%s" % (org_id, secrets.token_hex(4)), 8)
