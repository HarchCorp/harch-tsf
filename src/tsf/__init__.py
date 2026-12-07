"""tsf — the operational package of the Harch Transformation System
Foundation (chantiers 74, 77).

Layered:
  tsf.states     — the 8-state observation ladder + valid transitions
                   (the no-silent-promotion rule, executable).
  tsf.ids        — deterministic, content-addressed identifiers.
  tsf.store      — versioned SQLite persistence, tenant-scoped.
  tsf.ingest     — engine → TSF conversion (real outputs, no loss).
  tsf.adapters   — the chantier 77 discovery adapters (source-code,
                   tls-config, ssh-config, lockfiles), each declaring
                   what it sees and does NOT see.
  tsf.discovery  — the adapter pipeline with three executable gates:
                   authorized perimeter, coverage statement (no
                   coverage, no run), contract validation before
                   storage.

Design rules carried from the chantier 73/77 ADRs:
  T001 — wrap frozen engine contracts, never edit them.
  T002 — states and maturity ladders are exact; promotion requires
         evidence; nothing overwrites history (supersession only).
  T005 — every read/write goes through a tenant-scoped session; there
         is no unscoped access path in the public API.
  T008 — an adapter without a declared limit is INVALID; a run without
         its coverage statement is refused.
"""
from tsf.states import STATES, VALID_TRANSITIONS, can_transition
from tsf.ids import new_observation_id, new_evidence_id, new_run_id, new_org_id, new_engagement_id

__all__ = [
    "STATES", "VALID_TRANSITIONS", "can_transition",
    "new_observation_id", "new_evidence_id", "new_run_id",
    "new_org_id", "new_engagement_id",
]
