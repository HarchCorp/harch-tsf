"""Chantier 82 — Governance, CI & Continuous Integrity test suites
(ADR-T013 / BRIEF-82).

Families (the founder's five objectives + the six founder tests + the
attestation's own walls):
  battery tests       — the seven mandatory gates executed for real on
                        the reference estate, stable facts, deterministic
                        digests, the committed example still consistent
  founder test 1      — a CBOM contract change that breaks
                        compatibility is DETECTED (witnesses + frozen
                        manifest)
  founder test 2      — an inferred relation never becomes confirmed
                        through an indirect modification (store ladder
                        + CBOM bytes)
  founder test 3      — a stale approval never reads as valid after
                        the scope evolved (hidden staleness refused
                        from the bytes)
  founder test 4      — altered or incoherent evidence REFUSED (sha lie
                        at write + direct SQL tampering DETECTED by the
                        provenance scan)
  founder test 5      — a change in an earlier chantier cannot
                        silently break a later capability (the 80's
                        emptied inheritance fails the replay gate —
                        sabotage injected then restored)
  founder test 6      — a release cannot be declared conform over a
                        battery that did not really run (verdict lie,
                        missing gate, stale digest, consistent lie —
                        the last caught only by RE-EXECUTION)
  wall tests          — the attestation's own walls: production
                        vocabulary, missing no-production-claim limit,
                        diverged manifest, diverged counts
  record/round-trip  — record_release re-executes and accepts the
                        true doc; export → verify → re-ingest into two
                        tenants (same bytes, same content-addressed
                        evidence id); the recorded version re-exports
                        byte-for-byte; rival org blind
"""
import copy
import json
import os
import shutil
import sys
import tempfile

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, ROOT)

from tsf import integrity  # noqa: E402
from tsf import migration as migration_mod  # noqa: E402
from tsf.store import Store, CrossTenantAccess  # noqa: E402
from validator import tsfvalidate as v  # noqa: E402

TS = "2026-12-08T23:59:00Z"


@pytest.fixture(scope="module")
def battery_doc():
    """ONE full battery run for the whole module — every gate executed
    for real (no cached results)."""
    return integrity.run_release_battery(generated_at=TS)


@pytest.fixture(scope="module")
def store82():
    path = tempfile.mkdtemp(prefix="tsf-rel82-")
    store = Store(os.path.join(path, "releases.db"))
    store.create_org({"id": "org_rel82", "name": "Release Corp 82",
                      "kind": "client"})
    store.create_org({"id": "org_rival82", "name": "Rival Corp 82",
                      "kind": "client"})
    store.create_org({"id": "org_arch82", "name": "Archive Corp 82",
                      "kind": "client"})
    yield store
    store.close()
    shutil.rmtree(path, ignore_errors=True)


# ─────────────────────────────────────────────── the battery itself
def test_battery_all_gates_executed_and_green(battery_doc):
    doc = battery_doc
    codes = [g["code"] for g in doc["battery"]["gates"]]
    assert codes == list(integrity.BATTERY_CODES)
    assert all(g["mandatory"] and g["executed"] and g["ok"]
               for g in doc["battery"]["gates"])
    assert doc["verdict"] == "conform"
    assert doc["battery"]["counts"] == {"gates": 7, "executed": 7,
                                        "passed": 7, "failed": 0}


def test_battery_gate_facts_stable(battery_doc):
    facts = {g["code"]: g["facts"]
             for g in battery_doc["battery"]["gates"]}
    assert facts["g-contracts-wellformed"]["files"] == 22
    assert facts["g-examples-valid"] == {"examples": 16, "valid": 16}
    assert facts["g-contract-manifest"]["changes"] == 0
    replay = facts["g-chain-replay"]
    assert replay["replayed"] == 1
    assert replay["cbom_assets"] == 87
    assert replay["cbom_relations"] == 44
    assert replay["assessment_priorities"] == 37
    assert replay["migration_scenarios"] == 37
    assert replay["migration_work_packages"] == 37
    assert replay["orchestration_packages"] == 37
    assert replay["orchestration_hard_edges"] == 8
    assert facts["g-regression-probes"] == {"probes": 8, "refused": 8}
    assert facts["g-provenance-integrity"]["mismatches"] == 0
    assert facts["g-registry-integrity"]["components"] == 40


def test_battery_deterministic_digests(battery_doc):
    """The re-execution comparison depends on this: two runs of the
    battery produce identical facts and digests (and the same id)."""
    second = integrity.run_release_battery(generated_at=TS)
    ga = {g["code"]: (g["ok"], g["facts"], g["digest"])
          for g in battery_doc["battery"]["gates"]}
    gb = {g["code"]: (g["ok"], g["facts"], g["digest"])
          for g in second["battery"]["gates"]}
    assert ga == gb
    assert second["id"] == battery_doc["id"]


def test_committed_example_still_consistent(battery_doc):
    """The frozen example is an attestation whose declared facts and
    digests still recompute — and still match a live battery run (the
    digests cover stable facts only)."""
    example = json.load(open(os.path.join(
        ROOT, "examples", "release__reference.json"), encoding="utf-8"))
    ok, _errors = v.validate(example, "release")
    assert ok
    for g in example["battery"]["gates"]:
        assert integrity._gate_digest(g["code"], g["ok"], g["facts"]) \
            == g["digest"]
    live = {g["code"]: g["facts"]
            for g in battery_doc["battery"]["gates"]}
    declared = {g["code"]: g["facts"]
                for g in example["battery"]["gates"]}
    assert live == declared


# ─────────────────────────── founder test 1 : contract compat break
def _mutated_contracts(tmp_path):
    """A copy of the contracts with a CBOM contract change that breaks
    compatibility (the recorded reference documents no longer fit)."""
    tmp = str(tmp_path)
    for fn in os.listdir(integrity.CONTRACTS_DIR):
        shutil.copy(os.path.join(integrity.CONTRACTS_DIR, fn),
                    os.path.join(tmp, fn))
    path = os.path.join(tmp, "cbom-1.0.0.schema.json")
    schema = json.load(open(path, encoding="utf-8"))
    schema["properties"]["relations"]["minItems"] = 1000
    json.dump(schema, open(path, "w", encoding="utf-8"), indent=1)
    return tmp


def test_founder1_compat_break_detected(tmp_path):
    """« Une modification du contrat CBOM qui casse la compatibilité
    est détectée. » — the witnesses (the recorded reference documents)
    fail against the mutated contract."""
    tmp = _mutated_contracts(tmp_path)
    ok, results = integrity.contract_compatibility(tmp)
    bad = [r["example"] for r in results if not r["ok"]]
    assert not ok
    assert "cbom__reference.json" in bad


def test_founder1_frozen_manifest_detects_any_change(tmp_path):
    """The frozen manifest side: ANY byte change to a contract file —
    breaking or not — is detected against the engine's pin."""
    tmp = _mutated_contracts(tmp_path)
    manifest = integrity.contract_manifest(tmp)
    changes = [fn for fn, sha in manifest.items()
               if integrity.FROZEN_CONTRACTS.get(fn) != sha]
    assert changes == ["cbom-1.0.0.schema.json"]


# ───────────── founder test 2 : inferred never confirmed indirectly
def test_founder2_store_ladder_refuses_promotion():
    """The store refuses inferred → confirmed without validated_by AND
    without provenance.evidence_ref — the caller's goodwill is not the
    mechanism."""
    path = tempfile.mkdtemp(prefix="tsf-ladder82-")
    store = Store(os.path.join(path, "ladder.db"))
    store.create_org({"id": "org_ladder82", "name": "Ladder Corp",
                      "kind": "client"})
    sess = store.session("org_ladder82", actor="pytest-82")
    from tsf import ids
    oid = ids.new_observation_id("algo:probe-82")
    sess.upsert("observation", {
        "id": oid, "subject": "algo:probe-82", "predicate": "used-by",
        "value": "asset:lab://probe/x", "state": "inferred",
        "provenance": {"source_type": "model-generated",
                       "source_ref": "agent:probe", "method": "test",
                       "captured_at": TS, "confidence": 0.1}})
    from tsf.store import InvalidTransition
    with pytest.raises(InvalidTransition):
        sess.transition_observation(oid, "confirmed")
    with pytest.raises(InvalidTransition):
        sess.transition_observation(oid, "confirmed",
                                     validated_by="someone")
    store.close()
    shutil.rmtree(path, ignore_errors=True)


def test_founder2_cbom_bytes_promotion_refused():
    """An exported CBOM claiming a confirmed derivation is REFUSED
    from its bytes alone (the indirect modification path)."""
    path = tempfile.mkdtemp(prefix="tsf-cbom82-")
    estate = integrity._scratch_estate(os.path.join(path, "replay.db"))
    doc = copy.deepcopy(estate["cbom"])
    target = next(r for r in doc["relations"]
                  if (r.get("provenance") or {})
                  .get("source_type") == "cbom-derivation")
    target["state"] = "confirmed"
    ok, _d, _s, problems = integrity.cbom.verify_exported(
        integrity.cbom.export_cbom(doc))
    assert not ok
    integrity._close_estate(estate)
    shutil.rmtree(path, ignore_errors=True)


# ─────────────── founder test 3 : stale approval never reusable
def test_founder3_hidden_staleness_refused_from_bytes():
    """« Une approbation périmée ne peut pas être réutilisée après une
    évolution du périmètre. » — a doc declaring a settled decision
    against ANOTHER fingerprint as valid is REFUSED from its bytes."""
    path = tempfile.mkdtemp(prefix="tsf-stale82-")
    estate = integrity._scratch_estate(os.path.join(path, "replay.db"))
    probe = integrity._probe_orchestration_hidden_staleness(estate)
    assert probe["refused"]
    integrity._close_estate(estate)
    shutil.rmtree(path, ignore_errors=True)


# ──────────────────── founder test 4 : altered evidence rejected
def test_founder4_evidence_sha_lie_refused_at_write():
    """add_evidence with a blob whose bytes do not hash to the declared
    sha256 is REFUSED (content-addressing is fail-closed)."""
    path = tempfile.mkdtemp(prefix="tsf-ev82-")
    store = Store(os.path.join(path, "ev.db"))
    store.create_org({"id": "org_ev82", "name": "Evidence Corp",
                      "kind": "client"})
    sess = store.session("org_ev82", actor="pytest-82")
    import hashlib
    from tsf.store import TSFError
    with pytest.raises(TSFError):
        sess.add_evidence(
            {"id": "ev_lie82",
             "sha256": hashlib.sha256(b"other").hexdigest()},
            blob=b"these bytes are not the declared content")
    store.close()
    shutil.rmtree(path, ignore_errors=True)


def test_founder4_sql_tampering_detected_by_scan():
    """Direct SQL tampering of a stored evidence blob is DETECTED by
    the provenance scan (re-hashed from the bytes)."""
    path = tempfile.mkdtemp(prefix="tsf-prov82-")
    estate = integrity._scratch_estate(os.path.join(path, "replay.db"))
    sess = estate["session"]
    conn = sess.store.conn
    row = conn.execute(
        "SELECT id FROM evidence WHERE org_id = ? LIMIT 1",
        (sess.org_id,)).fetchone()
    conn.execute(
        "UPDATE evidence SET bytes = ? WHERE id = ? AND org_id = ?",
        (b"tampered bytes", row["id"], sess.org_id))
    conn.commit()
    ok, report = integrity.provenance_scan(sess)
    assert not ok
    assert any(row["id"] in m for m in report["mismatches"])
    integrity._close_estate(estate)
    shutil.rmtree(path, ignore_errors=True)


# ─────── founder test 5 : earlier chantier change breaks nothing silently
def test_founder5_earlier_layer_regression_fails_battery(monkeypatch):
    """« Un changement dans un chantier antérieur ne peut pas
    silencieusement casser une capacité ultérieure. » — a sabotaged 80
    layer (emptied limitations) makes the replay gate FAIL and the
    battery verdict non-conform (the failure recorded, never hidden);
    restored, the battery is green again."""
    real_report = migration_mod._report

    def sabotage(*args, **kwargs):
        report = real_report(*args, **kwargs)
        report["limitations"] = []
        return report

    monkeypatch.setattr(migration_mod, "_report", sabotage)
    doc = integrity.run_release_battery(generated_at=TS)
    gate = next(g for g in doc["battery"]["gates"]
                if g["code"] == "g-chain-replay")
    assert doc["verdict"] == "non-conform"
    assert not gate["ok"]
    assert "migration-80" in gate["detail"]
    assert any(l.startswith("replay-failed")
               for l in doc["report"]["limitations"])


def test_founder5_restored_battery_green():
    """After the sabotage is removed the battery is green again — the
    regression was the injected change, not the environment."""
    doc = integrity.run_release_battery(generated_at=TS)
    assert doc["verdict"] == "conform"


# ──────────── founder test 6 : no conform without a real battery
def test_founder6_verdict_lie_refused(store82, battery_doc):
    """A conform verdict over a FAILED gate is refused — contract level
    (the conditional) even before the walls and the re-execution."""
    forged = copy.deepcopy(battery_doc)
    gate = next(g for g in forged["battery"]["gates"]
                if g["code"] == "g-examples-valid")
    gate["ok"] = False
    forged["battery"]["counts"]["passed"] -= 1
    sess = store82.session("org_rel82", actor="pytest-82")
    from tsf.discovery import DiscoveryError
    with pytest.raises((integrity.IntegrityError, DiscoveryError)):
        integrity.record_release(sess, forged)


def test_founder6_missing_gate_refused(store82, battery_doc):
    """A gate dropped from the versioned set: battery-set-exact wall."""
    forged = copy.deepcopy(battery_doc)
    forged["battery"]["gates"] = [
        g for g in forged["battery"]["gates"]
        if g["code"] != "g-registry-integrity"]
    forged["battery"]["counts"]["gates"] -= 1
    sess = store82.session("org_rel82", actor="pytest-82")
    with pytest.raises(integrity.IntegrityError) as excinfo:
        integrity.record_release(sess, forged)
    assert "battery-set-exact" in str(excinfo.value)


def test_founder6_stale_digest_refused(store82, battery_doc):
    """Facts tampered with the digest left stale:
    battery-executed-consistent wall."""
    forged = copy.deepcopy(battery_doc)
    gate = next(g for g in forged["battery"]["gates"]
                if g["code"] == "g-examples-valid")
    gate["facts"]["valid"] = 15
    sess = store82.session("org_rel82", actor="pytest-82")
    with pytest.raises(integrity.IntegrityError) as excinfo:
        integrity.record_release(sess, forged)
    assert "battery-executed-consistent" in str(excinfo.value)


def test_founder6_consistent_lie_refused_by_reexecution(store82,
                                                        battery_doc):
    """The DEEP forge: facts flipped AND the digest recomputed (the
    attestation is internally perfect) — only the RE-EXECUTION of the
    battery can catch it, and it does (founder test 6, the core)."""
    forged = copy.deepcopy(battery_doc)
    gate = next(g for g in forged["battery"]["gates"]
                if g["code"] == "g-examples-valid")
    gate["facts"]["valid"] = 15
    gate["facts"]["examples"] = 17
    gate["digest"] = integrity._gate_digest(
        gate["code"], gate["ok"], gate["facts"])
    # the lie is internally consistent: verify_exported alone passes it
    ok, _d, _s, problems = integrity.verify_exported(
        integrity.export_release(forged))
    assert ok, problems
    # the record gate re-executes the REAL battery and refuses
    sess = store82.session("org_rel82", actor="pytest-82")
    with pytest.raises(integrity.IntegrityError) as excinfo:
        integrity.record_release(sess, forged)
    assert "re-execution" in str(excinfo.value)


# ───────────────────────────── the attestation's own walls
def test_wall_production_vocabulary_refused(store82, battery_doc):
    """A doc carrying production vocabulary is REFUSED (the
    no-production-claim wall)."""
    forged = copy.deepcopy(battery_doc)
    forged["notes"] = "the platform is deployed and in-production"
    ok, _d, _s, problems = integrity.verify_exported(
        integrity.export_release(forged))
    assert not ok
    assert any("no-production-claim" in p for p in problems)


def test_wall_missing_limit_refused(store82, battery_doc):
    """A doc without the declared no-production-claim limit is
    REFUSED."""
    forged = copy.deepcopy(battery_doc)
    forged["report"]["limitations"] = [
        l for l in forged["report"]["limitations"]
        if "no-production-claim" not in l]
    ok, _d, _s, problems = integrity.verify_exported(
        integrity.export_release(forged))
    assert not ok
    assert any("no-production-claim" in p for p in problems)


def test_wall_diverged_manifest_refused(battery_doc):
    """A manifest entry altered in the doc: contracts-frozen wall
    refuses from the bytes alone."""
    forged = copy.deepcopy(battery_doc)
    fn = sorted(forged["contract_manifest"])[0]
    forged["contract_manifest"][fn] = "0" * 64
    ok, _d, _s, problems = integrity.verify_exported(
        integrity.export_release(forged))
    assert not ok
    assert any("contracts-frozen" in p for p in problems)


def test_wall_emptied_inheritance_refused(battery_doc):
    """Quintuple inheritance emptied: REFUSED."""
    forged = copy.deepcopy(battery_doc)
    forged["report"]["limitations"] = ["everything is known"]
    ok, _d, _s, problems = integrity.verify_exported(
        integrity.export_release(forged))
    assert not ok


def test_wall_quintuple_inheritance_counted(battery_doc):
    """50 limitations: CBOM blind spots + 5 + 6 + 7 + 5 verbatim."""
    lims = battery_doc["report"]["limitations"]
    assert sum(1 for l in lims if l.startswith("inherited from CBOM")) \
        >= 1
    assert sum(1 for l in lims
               if l.startswith("assessment method limit (79")) == 5
    assert sum(1 for l in lims
               if l.startswith("migration engine limit (80")) == 6
    assert sum(1 for l in lims
               if l.startswith("orchestration engine limit (81")) == 7
    assert sum(1 for l in lims
               if l.startswith("integrity engine limit (82")) == 5


# ───────────────────────── record / export / verify / re-ingest
def test_record_release_reexecutes_and_accepts(store82, battery_doc):
    """The true attestation passes the record gate — which RE-EXECUTED
    the battery and compared gate by gate."""
    sess = store82.session("org_rel82", actor="pytest-82")
    rep = integrity.record_release(sess, battery_doc)
    assert rep["reexecuted"] is True
    assert rep["reexecution_verdict"] == "conform"
    assert rep["release_id"] == battery_doc["id"]
    stored = sess.get("release", battery_doc["id"])
    assert stored["verdict"] == "conform"


def test_recorded_version_reexports_byte_for_byte(store82, battery_doc):
    sess = store82.session("org_rel82", actor="pytest-82")
    stored = sess.get("release", battery_doc["id"])
    assert integrity.export_release(stored) == \
        integrity.export_release(battery_doc)


def test_reingest_two_tenants_same_evidence_id(store82, battery_doc):
    """Same bytes → same sha256 → same content-addressed evidence id in
    a second tenant (the immutability proof)."""
    blob = integrity.export_release(battery_doc)
    arch = store82.session("org_arch82", actor="pytest-82")
    rep = integrity.reingest_release(arch, blob)
    sess = store82.session("org_rel82", actor="pytest-82")
    recorded = sess.get("evidence",
                        json.loads(blob.decode("utf-8")) and
                        integrity.ids.new_evidence_id(
                            __import__("hashlib").sha256(blob)
                            .hexdigest()))
    assert rep["evidence_id"] == recorded["id"]
    assert arch.get("release", battery_doc["id"])["verdict"] == "conform"


def test_rival_org_blind(store82, battery_doc):
    rival = store82.session("org_rival82", actor="pytest-82")
    assert rival.list("release") == []
    with pytest.raises(CrossTenantAccess):
        rival.get("release", battery_doc["id"])


def test_store_migration_14_release_table(store82, battery_doc):
    """Store migration 14: the releases table exists, tenant-scoped, and
    the recorded attestation is queryable through the session only."""
    sess = store82.session("org_rel82", actor="pytest-82")
    rows = sess.store.conn.execute(
        "SELECT version, current FROM releases WHERE org_id = ? "
        "AND id = ?", (sess.org_id, battery_doc["id"])).fetchall()
    assert rows and rows[0]["version"] >= 1
