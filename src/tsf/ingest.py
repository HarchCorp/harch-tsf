"""Engine → TSF ingestion (chantier 74).

Converts REAL harch-crypto-engine outputs (inventory, graph, register,
report, cbom — contract formats frozen since chantiers 30/53) into TSF
documents, preserving provenance and original semantics. Rules:

  * No silent loss: any engine field TSF does not model is REPORTED in
    the conversion report (unsupported list), not dropped silently.
  * No silent gain: TSF fields the engine does not provide are absent,
    never invented (e.g. owner is only set when the register declares it).
  * Deterministic mapping: engine ids stay engine ids (ADR-T001 —
    asset:*, algo:* vocabularies are wrapped verbatim).
  * Version gate: an engine version outside SUPPORTED is refused with a
    clear error, not best-effort parsed.
  * Idempotent: ingesting the same run twice updates nothing; the
    content hash decides.
"""
import hashlib
import json

from tsf import ids

SUPPORTED_ENGINE_VERSIONS = {"v0.2.3", "v0.2.2", "v0.2.1", "v0.2.0"}


class IngestError(Exception):
    pass


def _engine_version(inventory):
    ver = (inventory.get("engine") or "").strip()
    if not ver:
        raise IngestError("inventory carries no engine version — refusing")
    # accept 'v0.2.3', 'engine-v0.2.3', 'harch-crypto-engine/0.2.3', '0.2.3'
    for supported in SUPPORTED_ENGINE_VERSIONS:
        bare = supported.lstrip("v")            # '0.2.3'
        if ver == supported or ver.endswith("/" + bare) or ver.endswith("-" + bare) or ver == bare:
            return supported
    raise IngestError(
        "engine version %r not in supported set %s — refusing (version "
        "gate, ADR-T003)" % (ver, sorted(SUPPORTED_ENGINE_VERSIONS)))


def _obs(subject, predicate, value, provenance, state="confirmed"):
    return {
        "id": ids.new_observation_id(subject),
        "subject": subject,
        "predicate": predicate,
        "value": value,
        "state": state,
        "provenance": provenance,
    }


def ingest_inventory(inventory, register, run_meta, session):
    """Convert one engine inventory (+ business register) into TSF
    assets with embedded observations.

    run_meta: {run_id, engine_version, evidence_id, acquired_at}
    Returns a conversion report (counts + unsupported fields).
    """
    version = _engine_version(inventory)
    report = {"engine_version": version, "assets": 0, "observations": 0,
              "dependencies": 0, "unsupported": [], "skipped": []}
    base_prov = {
        "source_type": "engine-scan",
        "source_ref": "harch-crypto-engine",
        "method": "engine-collectors",
        "captured_at": run_meta["acquired_at"],
        "source_version": version,
        "evidence_ref": "run:%s/evidence:%s" % (
            run_meta["run_id"], run_meta["evidence_id"]),
    }
    register = register or {}
    seen_ids = set()
    for a in inventory.get("assets", []):
        loc = a.get("location", "")
        # Deterministic asset id from the engine location (ADR-T001 wrap:
        # engine locations ARE the identity inside one engagement).
        # EXCEPTION found by the round-trip test (chantier 74): engine
        # source-references can share one location (a file using several
        # algorithms) — the algorithm is part of their identity.
        ident = loc
        if a.get("kind") == "source-reference" and a.get("algorithm"):
            ident = "%s#%s" % (loc, a["algorithm"])
        asset_id = "asset:%s" % hashlib.sha1(
            ident.encode("utf-8")).hexdigest()[:12]
        if asset_id in seen_ids:
            # two engine assets with identical identity — refuse rather
            # than silently merge (the caller must investigate).
            raise IngestError(
                "duplicate engine asset identity for %r — refusing" % ident)
        seen_ids.add(asset_id)
        reg = register.get(loc, {})
        doc = {
            "id": asset_id,
            "kind": a.get("kind", "unknown"),
            "environment": "lab",  # engine lab fixtures; client estates set their own
            "location": loc,
            "first_seen": run_meta["acquired_at"],
            "last_seen": run_meta["acquired_at"],
            "lifecycle": "active",
            "observations": [],
        }
        for src_key, tsf_pred in (
                ("algorithm", "uses-algorithm"),
                ("key_size", "has-key-size"),
                ("curve", "has-curve"),
                ("spki_sha256", "matches-key"),
                ("source", "declared-by")):
            if a.get(src_key) is not None:
                doc["observations"].append(_obs(
                    asset_id, tsf_pred, a[src_key], base_prov))
        # Business context comes from the register — declared, not confirmed
        # (the client asserted it).
        for reg_key, tsf_key in (("sensitivity", "business_criticality"),
                                 ("horizon", "confidentiality_horizon"),
                                 ("complexity", None)):
            if reg.get(reg_key) is not None and tsf_key:
                doc[tsf_key] = reg[reg_key]
        if reg.get("protects"):
            doc["observations"].append(_obs(
                asset_id, "protects", reg["protects"],
                dict(base_prov, source_type="client-declared"),
                state="declared"))
        # Fields the engine emits that the TSF asset contract does not
        # model are reported, never dropped silently.
        for key in a:
            if key not in ("kind", "location", "algorithm", "key_size",
                           "curve", "spki_sha256", "source"):
                report["unsupported"].append(
                    {"asset": loc, "field": key, "value": a[key],
                     "treatment": "preserved in evidence, not modeled in TSF asset"})
        session.upsert("asset", doc)
        report["assets"] += 1
        report["observations"] += len(doc["observations"])
    return report


def ingest_graph(graph, run_meta, session, nodes_asset_kind="algorithm",
                 run_doc=None):
    """Convert the frozen-contract dependency graph into TSF dependency
    records. Engine edges are confirmed-by-inventory; TSF makes that
    explicit provenance. Graph NODES (algo:*, business systems) are
    preserved as assets so the export can rebuild the full graph —
    losing them would break downstream parsers (caught by the CryptoMap
    smoke test during chantier 74)."""
    version = _engine_version({"engine": graph.get("engine", "")})
    report = {"engine_version": version, "edges": 0, "nodes": 0,
              "unsupported": []}
    base_prov = {
        "source_type": "engine-scan",
        "source_ref": "harch-crypto-engine",
        "method": "dependency-graph-1.0",
        "captured_at": run_meta["acquired_at"],
        "source_version": version,
        "evidence_ref": "run:%s/evidence:%s" % (
            run_meta["run_id"], run_meta["evidence_id"]),
    }
    schema = graph.get("schema", "")
    if schema and "harch-crypto-dependency-graph/1.0" not in schema:
        raise IngestError(
            "graph schema %r is not the frozen 1.0 contract — refusing" % schema)
    # ── nodes: preserved verbatim as TSF assets (id, kind, label + props)
    base_prov_nodes = dict(base_prov)
    for n in graph.get("nodes", []):
        nid = n.get("id", "")
        if not nid:
            continue
        doc = {
            "id": nid,
            "kind": n.get("type", nodes_asset_kind),
            "environment": "lab",
            "location": "graph-node://%s" % nid,
            "first_seen": run_meta["acquired_at"],
            "last_seen": run_meta["acquired_at"],
            "lifecycle": "active",
            "observations": [],
        }
        for prop, pred in (("label", "declared-by"),
                           ("family", "uses-algorithm"),
                           ("quantum_vulnerable", "quantum-vulnerable")):
            if n.get(prop) is not None:
                doc["observations"].append(_obs(
                    nid, pred, n[prop],
                    dict(base_prov_nodes, method="graph-node")))
        if n.get("key_size") is not None:
            doc["key_size"] = n["key_size"]
        session.upsert("asset", doc)
        report["nodes"] += 1
    for e in graph.get("edges", []):
        dep_id = "dep:%s" % hashlib.sha1(
            ("%s|%s|%s" % (e["from"], e["to"], e["type"])).encode("utf-8")
        ).hexdigest()[:12]
        doc = {
            "id": dep_id,
            "from": e["from"],
            "to": e["to"],
            "type": e["type"],
            "state": "confirmed",  # engine edges carry inventory evidence
            "provenance": dict(base_prov, method=e.get("evidence", "dependency-graph-1.0")),
        }
        session.upsert("dependency", doc)
        report["edges"] += 1
        for key in e:
            if key not in ("from", "to", "type", "evidence"):
                report["unsupported"].append(
                    {"edge": dep_id, "field": key, "value": e[key],
                     "treatment": "preserved in evidence"})
    # Chains are analytical views derived by the engine from its graph.
    # TSF does NOT re-derive them (no business-logic reinterpretation):
    # they are transported verbatim through the run record so any export
    # can restore them exactly (needed by downstream CryptoMap parsers).
    if graph.get("chains"):
        report["chains"] = len(graph["chains"])
        if run_doc is not None:
            run_doc.setdefault("derived", {})["chains"] = graph["chains"]
    return report


def fingerprint_inputs(paths_contents):
    """Reproducibility fingerprint: hash of (sorted path, sha256(content))
    pairs — the 'same inputs' key for run comparison."""
    h = hashlib.sha256()
    for path, content in sorted(paths_contents):
        h.update(path.encode("utf-8"))
        h.update(b"\x00")
        h.update(hashlib.sha256(content).hexdigest().encode("ascii"))
        h.update(b"\x00")
    return h.hexdigest()
