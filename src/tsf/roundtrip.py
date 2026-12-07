"""Round-trip / semantic equivalence validation (chantier 74 §5).

For each engine artifact category, defines what 'no loss' MEANS:
  inventory  — every asset field appears in the TSF asset or its
               observations; every register entry lands.
  graph      — every frozen-contract edge survives as a dependency
               record with same from/to/type.
  report/cbom — derived artifacts: preserved as evidence and hashed;
               semantic equivalence = the evidence hash matches.

This module EXECUTES those definitions against real data; it is used by
the tests and the reference demonstration.
"""
import hashlib
import json

from tsf import ingest


def check_inventory(inventory, register, assets_tsf):
    """(ok, losses) — losses is a list of human-readable missing items.

    Matching key: (location, algorithm) — engine source-references can
    share a location (chantier 74 finding); everything else is unique by
    location and matches trivially.
    """
    losses = []
    by_key = {}
    for t in assets_tsf:
        obs_pairs = {(o["predicate"], str(o["value"]))
                     for o in t.get("observations", [])}
        algos = {v for p, v in obs_pairs if p == "uses-algorithm"}
        # one entry per (location, algorithm) the TSF asset carries
        for alg in algos or {None}:
            by_key[(t.get("location"), alg)] = (t, obs_pairs)
    for a in inventory.get("assets", []):
        loc = a.get("location", "")
        key = (loc, a.get("algorithm"))
        entry = by_key.get(key)
        if entry is None:
            losses.append("asset %s (algorithm=%r) missing from TSF"
                          % (loc, a.get("algorithm")))
            continue
        t, obs_pairs = entry
        for k, pred in (("algorithm", "uses-algorithm"),
                        ("key_size", "has-key-size"),
                        ("curve", "has-curve")):
            if a.get(k) is not None:
                if (pred, str(a[k])) not in obs_pairs:
                    losses.append("asset %s: %s=%r lost" % (loc, k, a[k]))
        if a.get("spki_sha256") and "spki_sha256" not in t and \
                ("matches-key", a["spki_sha256"]) not in obs_pairs:
            losses.append("asset %s: spki fingerprint lost" % loc)
    reg = register or {}
    by_loc_any = {}
    for (loc, _alg), entry in by_key.items():
        by_loc_any.setdefault(loc, entry)   # register keys on location only
    for loc, entry in reg.items():
        found = by_loc_any.get(loc)
        if found is None:
            losses.append("register entry %s has no TSF asset" % loc)
            continue
        t = found[0]
        if "sensitivity" in entry and t.get("business_criticality") != entry["sensitivity"]:
            losses.append("register %s: sensitivity lost" % loc)
        if "horizon" in entry and t.get("confidentiality_horizon") != entry["horizon"]:
            losses.append("register %s: horizon lost" % loc)
    return (not losses), losses


def check_graph(graph, deps_tsf):
    """(ok, losses) — edge-level equivalence with the frozen contract."""
    losses = []
    have = {(d["from"], d["to"], d["type"]) for d in deps_tsf}
    for e in graph.get("edges", []):
        key = (e["from"], e["to"], e["type"])
        if key not in have:
            losses.append("edge %s lost" % " | ".join(key))
    return (not losses), losses


def check_derived_artifact(raw_bytes, stored_evidence_doc, blob):
    """Reports/CBOM are derived: equivalence = preserved bytes hash-match."""
    raw_sha = hashlib.sha256(raw_bytes).hexdigest()
    return (stored_evidence_doc["sha256"] == raw_sha
            and blob is not None
            and hashlib.sha256(blob).hexdigest() == raw_sha)


def evidence_sha(data):
    if isinstance(data, (bytes, bytearray)):
        return hashlib.sha256(bytes(data)).hexdigest()
    return hashlib.sha256(
        json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
