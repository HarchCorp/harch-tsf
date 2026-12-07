"""Observation states and their legal transitions (ADR-T002, executable).

The ladder (8 states):
  confirmed / declared / inferred / unknown / invalidated /
  requires-human-validation / simulated / illustrative

Two absolute rules enforced here:
  1. No silent promotion — 'inferred' can only become 'confirmed'
     through 'requires-human-validation' (or directly when the caller
     presents a validation rule AND evidence — see ingest; this module
     encodes the transition, the store requires the evidence).
  2. History is never rewritten — 'invalidated' is a terminal state
     pointing at what superseded it; an invalidated observation is never
     edited back to life (a new observation supersedes it instead).
"""
STATES = (
    "confirmed",
    "declared",
    "inferred",
    "unknown",
    "invalidated",
    "requires-human-validation",
    "simulated",
    "illustrative",
)

# Legal transitions: from-state -> set of reachable states.
VALID_TRANSITIONS = {
    # Discovery produces inferred or declared first.
    # inferred -> confirmed is legal ONLY WITH validated_by + evidence
    # (enforced by tsf.store.transition_observation, which calls
    # can_transition then requires the proof — the note documents it).
    "inferred": {"confirmed", "invalidated", "requires-human-validation", "unknown"},
    "declared": {"confirmed", "invalidated", "requires-human-validation", "inferred"},
    "unknown": {"inferred", "declared", "invalidated", "requires-human-validation"},
    # Validation gate: a human (or explicit rule WITH evidence) settles it.
    "requires-human-validation": {"confirmed", "invalidated", "unknown", "declared"},
    # Terminal-ish: confirmed can only be invalidated (superseded), never
    # silently downgraded — downgrade = invalidate + re-observe.
    "confirmed": {"invalidated"},
    # Invalidated is terminal (history preserved; a NEW observation
    # supersedes — it does not resurrect).
    "invalidated": set(),
    # Demo states never become facts about a real estate.
    "simulated": {"illustrative", "invalidated"},
    "illustrative": {"simulated", "invalidated"},
}

ILLEGAL_NOTE = {
    ("inferred", "confirmed"):
        "promotion requires validated_by AND provenance.evidence_ref "
        "(enforced by the store, not by the caller's goodwill)",
    ("confirmed", "inferred"):
        "confirmed observations are never silently downgraded; invalidate "
        "and re-observe instead",
    ("invalidated", "confirmed"):
        "invalidated is terminal; a new observation must supersede it",
    ("simulated", "confirmed"):
        "simulated data can never become a fact about a real estate",
    ("illustrative", "confirmed"):
        "illustrative data can never become a fact about a real estate",
}


def can_transition(from_state, to_state):
    """(ok, reason). ok is False with a human-readable reason when the
    transition violates the ladder."""
    if from_state not in STATES:
        return False, "unknown from-state %r" % from_state
    if to_state not in STATES:
        return False, "unknown to-state %r" % to_state
    if to_state in VALID_TRANSITIONS[from_state]:
        return True, ""
    reason = ILLEGAL_NOTE.get((from_state, to_state))
    if reason is None:
        reason = "illegal transition %s -> %s" % (from_state, to_state)
    return False, reason
