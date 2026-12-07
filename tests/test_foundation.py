"""Chantier 74 — test suites of the operational data foundation.

Families (mandate §14):
  contract tests       — v1.1 schemas + valid/invalid documents
  state machine tests  — the ladder and anti-promotion
  persistence tests    — versioning, supersession, history, audit
  multi-tenancy tests  — ADVERSARIAL cross-tenant attempts (§7)
  round-trip tests     — real engine v0.2.3 data, no loss (§5)
  reproducibility      — same inputs+version -> same result hash
  failure tests        — version gate, integrity, invalid transitions
"""
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, ROOT)

from tsf import ids, states  # noqa: E402
from tsf import ingest, roundtrip  # noqa: E402
from tsf.store import (Store, TenantSession, UnknownTenant,  # noqa: E402
                       CrossTenantAccess, InvalidTransition, TSFError)
from validator import tsfvalidate as v  # noqa: E402

ENGINE_DS = "/home/z/my-project/ecosystem/harch-cryptomap/data/lab"
TS = "2026-12-07T20:00:00Z"


def engine_artifact(name):
    return json.load(open(os.path.join(ENGINE_DS, name), encoding="utf-8"))


@pytest.fixture()
def store(tmp_path):
    s = Store(str(tmp_path / "tsf.db"))
    yield s
    s.close()


@pytest.fixture()
def lab_tenant(store):
    org = store.create_org({"id": "org_labref", "name": "Reference Lab",
                            "kind": "reference-lab"})
    return org, store.session("org_labref", actor="pytest")


@pytest.fixture()
def two_tenants(store):
    store.create_org({"id": "org_a", "name": "Org A", "kind": "client"})
    store.create_org({"id": "org_b", "name": "Org B", "kind": "client"})
    return (store.session("org_a", actor="qa"), store.session("org_b", actor="qa"))


# ══════════════════════════════════════════════ contract tests (v1.1)
def test_new_contracts_validate():
    for schema, example in [
            ("organization", "examples/organization__harchlab.json"),
            ("evidence", "examples/evidence__inventory_v023.json"),
            ("discovery-run", "examples/discovery-run__run001.json"),
            ("engagement", "examples/engagement__lab_reference.json")]:
        doc = json.load(open(os.path.join(ROOT, example), encoding="utf-8"))
        ok, errs = v.validate(doc, schema)
        assert ok, "%s: %s" % (example, errs)


def test_engagement_v11_additive():
    """v1.1 keeps every v1.0 required field — old docs stay loadable."""
    v10 = json.load(open(os.path.join(
        ROOT, "contracts/engagement-1.0.0.schema.json"), encoding="utf-8"))
    v11 = json.load(open(os.path.join(
        ROOT, "contracts/engagement.schema.json"), encoding="utf-8"))
    for req in v10["required"]:
        assert req in v11["required"]
    for kind in v10["properties"]["deliverables"]["items"]["properties"]["kind"]["enum"]:
        assert kind in v11["properties"]["deliverables"]["items"]["properties"]["kind"]["enum"]


# ══════════════════════════════════════════════ state machine
def test_ladder_eight_states_exact():
    assert states.STATES == (
        "confirmed", "declared", "inferred", "unknown", "invalidated",
        "requires-human-validation", "simulated", "illustrative")


@pytest.mark.parametrize("frm,to", [
    ("inferred", "requires-human-validation"),
    ("requires-human-validation", "confirmed"),
    ("declared", "confirmed"),
    ("confirmed", "invalidated"),
    ("unknown", "inferred"),
])
def test_legal_transitions(frm, to):
    ok, reason = states.can_transition(frm, to)
    assert ok, reason


@pytest.mark.parametrize("frm,to", [
    ("invalidated", "confirmed"),
    ("confirmed", "inferred"),
    ("simulated", "confirmed"),
    ("illustrative", "confirmed"),
    ("invalidated", "inferred"),
])
def test_illegal_transitions(frm, to):
    ok, _ = states.can_transition(frm, to)
    assert not ok


# ══════════════════════════════════════════════ persistence + versioning
def test_records_versioned_never_overwritten(lab_tenant):
    _, sess = lab_tenant
    doc = {"id": "asset:ver-test", "kind": "certificate", "environment": "lab",
           "location": "lab://certs/x.pem"}
    sess.upsert("asset", doc)
    doc2 = dict(doc, lifecycle="deprecated")
    sess.upsert("asset", doc2)
    cur = sess.get("asset", "asset:ver-test")
    assert cur["lifecycle"] == "deprecated"
    hist = sess.history("asset", "asset:ver-test")
    assert len(hist) == 2
    assert hist[0]["doc"].get("lifecycle") is None      # v1: absent
    assert hist[1]["doc"]["lifecycle"] == "deprecated"  # v2: set


def test_observation_promotion_requires_evidence(lab_tenant):
    _, sess = lab_tenant
    obs = {"id": ids.new_observation_id("asset:t1"),
           "subject": "asset:t1", "predicate": "uses-algorithm",
           "value": "rsa", "state": "inferred",
           "provenance": {"source_type": "engine-scan", "source_ref": "e",
                          "method": "m", "captured_at": TS}}
    sess.upsert("observation", obs)
    with pytest.raises(InvalidTransition, match="validated_by"):
        sess.transition_observation(obs["id"], "confirmed")
    # with validation rule AND evidence in provenance it passes
    obs["provenance"]["evidence_ref"] = "run:r1/evidence:ev1"
    sess.upsert("observation", obs)
    sess.transition_observation(obs["id"], "confirmed", validated_by="rule-x")
    assert sess.get("observation", obs["id"])["state"] == "confirmed"


def test_confirmed_never_silently_downgraded(lab_tenant):
    _, sess = lab_tenant
    obs = {"id": ids.new_observation_id("asset:t2"),
           "subject": "asset:t2", "predicate": "uses-algorithm",
           "value": "ec", "state": "inferred",
           "provenance": {"source_type": "engine-scan", "source_ref": "e",
                          "method": "m", "captured_at": TS,
                          "evidence_ref": "run:r1/evidence:ev2"}}
    sess.upsert("observation", obs)
    sess.transition_observation(obs["id"], "confirmed", validated_by="rule-y")
    with pytest.raises(InvalidTransition):
        sess.transition_observation(obs["id"], "inferred")


def test_evidence_content_addressed_and_immutable(lab_tenant, tmp_path):
    _, sess = lab_tenant
    blob = b'{"assets": []}'
    sha = __import__("hashlib").sha256(blob).hexdigest()
    ev = {"id": ids.new_evidence_id(sha), "sha256": sha,
          "acquired_at": TS, "source_type": "engine-output"}
    sess.add_evidence(ev, blob=blob)
    with pytest.raises(TSFError, match="immutable"):
        sess.add_evidence(ev, blob=blob)
    bad = dict(ev, sha256="0" * 64, id=ids.new_evidence_id("0" * 64))
    with pytest.raises(TSFError, match="mismatch"):
        sess.add_evidence(bad, blob=blob)


def test_audit_trail_records_every_write(lab_tenant):
    org, sess = lab_tenant
    sess.upsert("asset", {"id": "asset:aud", "kind": "certificate",
                          "environment": "lab"})
    trail = sess.audit_trail()
    assert any(t["action"] == "upsert" and t["entity"] == "asset" for t in trail)


# ══════════════════════════════════════════════ multi-tenancy (ADVERSARIAL)
def test_cross_tenant_direct_id_denied(two_tenants):
    a, b = two_tenants
    a.upsert("asset", {"id": "asset:secret-a", "kind": "private-key",
                       "environment": "lab", "location": "a://k.pem"})
    with pytest.raises(CrossTenantAccess):
        b.get("asset", "asset:secret-a")


def test_cross_tenant_listing_sees_nothing(two_tenants):
    a, b = two_tenants
    a.upsert("asset", {"id": "asset:many-a", "kind": "certificate",
                       "environment": "lab", "location": "a://c.pem"})
    assert b.list("asset") == []
    assert all(x["id"] != "asset:many-a" for x in b.list("asset"))


def test_cross_tenant_write_isolation(two_tenants):
    """ADR-T005 semantics: ids are tenant-scoped. Org B writing the same
    id creates ITS OWN record (same engine data ingested twice) — but B
    can never read or modify A's ROW: verify B's write does not touch
    A's version chain, and B still cannot READ A's record."""
    a, b = two_tenants
    a.upsert("asset", {"id": "asset:w-a", "kind": "certificate",
                       "environment": "lab", "location": "a://c.pem"})
    b.upsert("asset", {"id": "asset:w-a", "kind": "certificate",
                       "environment": "lab", "location": "b://c.pem"})
    # A's row is untouched: still v1 with A's location
    doc_a = a.get("asset", "asset:w-a")
    assert doc_a["location"] == "a://c.pem"
    assert len(a.history("asset", "asset:w-a")) == 1
    # B reads only its own copy
    assert b.get("asset", "asset:w-a")["location"] == "b://c.pem"
    # and A's subsequent versions stay invisible to B
    a.upsert("asset", {"id": "asset:w-a", "kind": "certificate",
                       "environment": "lab", "location": "a://c2.pem"})
    assert b.get("asset", "asset:w-a")["location"] == "b://c.pem"


def test_cross_tenant_history_denied(two_tenants):
    a, b = two_tenants
    a.upsert("asset", {"id": "asset:h-a", "kind": "certificate",
                       "environment": "lab", "location": "a://c.pem"})
    a.upsert("asset", {"id": "asset:h-a", "kind": "certificate",
                       "environment": "lab", "location": "a://c.pem",
                       "lifecycle": "deprecated"})
    with pytest.raises(CrossTenantAccess):
        b.history("asset", "asset:h-a")


def test_cross_tenant_export_isolated(two_tenants):
    a, b = two_tenants
    a.upsert("asset", {"id": "asset:e-a", "kind": "certificate",
                       "environment": "lab", "location": "a://c.pem"})
    a.add_evidence({"id": "ev_%s" % "a" * 12, "sha256": "f" * 64,
                    "acquired_at": TS, "source_type": "engine-output"})
    exp_b = b.export()
    flat = json.dumps(exp_b)
    assert "asset:e-a" not in flat and "org_a" not in flat


def test_cross_tenant_ingestion_attributed(two_tenants):
    """Ingesting the same engine data into two tenants creates two
    independent copies — no shared rows, no leakage."""
    a, b = two_tenants
    inv = engine_artifact("inventory.json")
    reg = engine_artifact("register.json")
    for sess in (a, b):
        report = ingest.ingest_inventory(inv, reg, {
            "run_id": "run_shared", "engine_version": "v0.2.3",
            "evidence_id": "ev_shared", "acquired_at": TS}, sess)
        assert report["assets"] == len(inv["assets"])
    a_ids = {x["id"] for x in a.list("asset")}
    b_ids = {x["id"] for x in b.list("asset")}
    # same engine data → same deterministic ids, in BOTH tenants
    assert a_ids == b_ids and len(a_ids) == 19
    # each tenant reads its own copy through its own session…
    assert a.get("asset", sorted(a_ids)[0])["id"] in a_ids
    assert b.get("asset", sorted(a_ids)[0])["id"] in b_ids
    # …and the rows are physically separate (per-tenant org_id):
    import sqlite3 as _sq
    rows = a.store.conn.execute(
        "SELECT DISTINCT org_id FROM assets WHERE id = ?",
        (sorted(a_ids)[0],)).fetchall()
    assert {r[0] for r in rows} == {"org_a", "org_b"}


def test_unknown_tenant_rejected(store):
    with pytest.raises(UnknownTenant):
        store.session("org_ghost")


# ══════════════════════════════════════════════ ingestion + round-trip (REAL data)
@pytest.fixture(scope="module")
def real_engine_outputs():
    return {
        "inventory": engine_artifact("inventory.json"),
        "register": engine_artifact("register.json"),
        "graph": engine_artifact("graph.json"),
        "report": engine_artifact("report.json"),
        "cbom": engine_artifact("cbom.json"),
    }


def test_ingest_real_inventory_no_loss(real_engine_outputs, lab_tenant):
    _, sess = lab_tenant
    inv, reg = real_engine_outputs["inventory"], real_engine_outputs["register"]
    report = ingest.ingest_inventory(inv, reg, {
        "run_id": "run_rt1", "engine_version": "v0.2.3",
        "evidence_id": "ev_rt1", "acquired_at": TS}, sess)
    assets = sess.list("asset", limit=100)
    ok, losses = roundtrip.check_inventory(inv, reg, assets)
    assert ok, "semantic losses: %s" % losses[:5]
    assert report["assets"] == len(inv["assets"]) == 19
    # engine fields not modeled are REPORTED, not silently dropped
    assert isinstance(report["unsupported"], list)


def test_ingest_real_graph_no_loss(real_engine_outputs, lab_tenant):
    _, sess = lab_tenant
    g = real_engine_outputs["graph"]
    report = ingest.ingest_graph(g, {
        "run_id": "run_rt2", "engine_version": "v0.2.3",
        "evidence_id": "ev_rt2", "acquired_at": TS}, sess)
    deps = sess.list("dependency", limit=500)
    ok, losses = roundtrip.check_graph(g, deps)
    assert ok, "edge losses: %s" % losses[:5]
    assert report["edges"] == len(g["edges"]) == 43


def test_derived_artifacts_preserved_verbatim(real_engine_outputs, lab_tenant):
    """report + cbom are preserved as evidence, hash-verified."""
    _, sess = lab_tenant
    for name in ("report", "cbom"):
        raw = json.dumps(real_engine_outputs[name], sort_keys=True,
                         ensure_ascii=False).encode("utf-8")
        sha = roundtrip.evidence_sha(raw)
        ev = {"id": ids.new_evidence_id(sha), "sha256": sha,
              "acquired_at": TS, "source_type": "engine-output",
              "content_type": "application/json",
              "description": "engine v0.2.3 %s.json (derived artifact)" % name}
        sess.add_evidence(ev, blob=raw)
        stored = sess.get("evidence", ev["id"])
        assert roundtrip.check_derived_artifact(raw, stored, raw)


def test_version_gate_refuses_unknown_engine(lab_tenant):
    _, sess = lab_tenant
    future = {"engine": "v9.9.9", "assets": []}
    with pytest.raises(ingest.IngestError, match="version gate"):
        ingest.ingest_inventory(future, {}, {
            "run_id": "run_x", "engine_version": "v9.9.9",
            "evidence_id": "ev_x", "acquired_at": TS}, sess)


def test_graph_contract_gate(lab_tenant):
    _, sess = lab_tenant
    with pytest.raises(ingest.IngestError, match="frozen"):
        ingest.ingest_graph({"schema": "harch-crypto-dependency-graph/2.0",
                             "engine": "v0.2.3", "edges": []}, {
            "run_id": "r", "engine_version": "v0.2.3",
            "evidence_id": "e", "acquired_at": TS}, sess)


# ══════════════════════════════════════════════ reproducibility
def test_fingerprint_deterministic():
    pairs = [("a.pem", b"1"), ("b.pem", b"2")]
    assert ingest.fingerprint_inputs(pairs) == ingest.fingerprint_inputs(list(pairs))
    assert ingest.fingerprint_inputs(pairs) != ingest.fingerprint_inputs(
        [("a.pem", b"1"), ("b.pem", b"3")])


def test_deterministic_asset_ids_across_runs(real_engine_outputs, lab_tenant):
    """Same engine output ingested twice → same asset ids (idempotent by
    identity), versions increment (history), zero loss both times."""
    _, sess = lab_tenant
    inv, reg = real_engine_outputs["inventory"], real_engine_outputs["register"]
    meta = {"run_id": "run_idem", "engine_version": "v0.2.3",
            "evidence_id": "ev_idem", "acquired_at": TS}
    ingest.ingest_inventory(inv, reg, meta, sess)
    first = {a["id"] for a in sess.list("asset", limit=100)}
    ingest.ingest_inventory(inv, reg, meta, sess)
    second = {a["id"] for a in sess.list("asset", limit=100)}
    assert first == second
    # each asset now has 2 versions (re-observed, history preserved)
    some = sorted(first)[0]
    assert len(sess.history("asset", some)) == 2
