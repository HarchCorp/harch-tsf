"""Chantier 81 — Orchestration (governed transformation program) test
suites (ADR-T012 / BRIEF-81).

Families (the founder's five capabilities + the eight anti-confusion
walls + the founder's own test case):
  contract tests       — orchestration-1.0.0: settled without a log
                         entry, motive-less decisions, scope-drift
                         without new ref, ready without approval,
                         blocked without reasons, bad fingerprints
  build tests          — the program over the recorded migration: one
                         governed package per work package, scopes and
                         priorities VERBATIM, statuses proposed at
                         birth, deterministic rebuild
  schedule tests       — dependency-aware ordering: positions
                         permutation, hard edges respected with their
                         states and bases, cycles DECLARED (recomputed
                         SCC == declared), cycle members ordered by
                         the inherited priority
  readiness tests      — recomputed readiness (pending-approval /
                         blocked with cited bases); a blocked package
                         presented as ready is REFUSED
  passage tests        — the human passage request -> settle (author,
                         date, motive, scope reference); the engine
                         cannot settle; a motive-less settlement and
                         a passage-less settlement are REFUSED
  wall tests           — the eight refusals: arriving approved,
                         execution vocabulary, emptied limitations,
                         missing no-execution-authority limit,
                         incomplete decision log, tampered
                         fingerprints, tampered readiness, hidden
                         staleness
  drift tests          — the founder's own test case: a dependency
                         changes AFTER the approval (new relation ->
                         new CBOM -> new assessment -> new migration ->
                         revalidate) — the approval goes stale with old
                         and new cited, readiness falls back to
                         blocked, and the re-approval is a fresh human
                         passage
  store/round-trip     — store migration 13, versioned history, tenant
                         isolation, immutable re-ingest (same bytes,
                         same content-addressed evidence id)
"""
import copy
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, ROOT)

from tsf import assessment, cbom, discovery, ids, ingest  # noqa: E402
from tsf import migration, orchestration  # noqa: E402
from tsf.adapters import (SourceCodeAdapter, TLSConfigAdapter,  # noqa: E402
                          SSHConfigAdapter, LockfileAdapter)
from tsf.store import Store, CrossTenantAccess  # noqa: E402
from validator import tsfvalidate as v  # noqa: E402

FIX77 = os.path.join(ROOT, "qa", "chantier77", "fixtures")
FIX78 = os.path.join(ROOT, "qa", "chantier78", "fixtures")
DS = "/home/z/my-project/ecosystem/harch-cryptomap/data/lab"
TS = "2026-12-08T23:59:00Z"
ENGINE_COMMIT = "21a4399"

REFUSED = (orchestration.OrchestrationError,
           discovery.DiscoveryError)


def _estate(store, org_id="org_labref", eng_id="eng_orc81",
            actor="pytest-81"):
    """Engine ingestion (74) + the four 77 adapter runs on the real
    fixtures — the discovery state the whole chain is built from."""
    store.create_org({"id": org_id, "name": "Harch Reference Estate (lab)",
                      "kind": "reference-lab"})
    sess = store.session(org_id, actor=actor)
    eng = {"id": eng_id, "org_id": org_id,
           "client": {"name": "Harch Reference Estate (lab)",
                      "sector": "technology", "country": "MA"},
           "offering": "pq-exposure-discovery", "status": "assessment",
           "authorization": {"scope": [
               "qa/chantier77/fixtures/src/*",
               "qa/chantier77/fixtures/config/*",
               "qa/chantier77/fixtures/manifests/*",
               "qa/chantier78/fixtures/src/*"],
               "scope_version": 1, "granted": True, "granted_by": "founder",
               "granted_at": TS}}
    sess.upsert("engagement", eng)
    inv = json.load(open(os.path.join(DS, "inventory.json")))
    reg = json.load(open(os.path.join(DS, "register.json")))
    graph = json.load(open(os.path.join(DS, "graph.json")))
    run_id = ids.new_run_id(eng_id)
    erun = {"id": run_id, "engagement_id": eng_id,
            "source": {"kind": "engine-scan", "version": "v0.2.3",
                       "engine_commit": "af60123"},
            "scope": eng["authorization"]["scope"], "started_at": TS,
            "finished_at": TS, "status": "completed",
            "outputs": [{"kind": "inventory", "evidence_id": "ev_81_inv",
                         "result_sha256": "0" * 64},
                        {"kind": "graph", "evidence_id": "ev_81_graph",
                         "result_sha256": "0" * 64}]}
    discovery.record_run(sess, erun)
    ingest.ingest_inventory(inv, reg, {"run_id": run_id,
                                       "engine_version": "v0.2.3",
                                       "evidence_id": "ev_81_inv",
                                       "acquired_at": TS}, sess)
    ingest.ingest_graph(graph, {"run_id": run_id,
                                "engine_version": "v0.2.3",
                                "evidence_id": "ev_81_graph",
                                "acquired_at": TS}, sess)
    for adapter, paths in [
            (SourceCodeAdapter(), [os.path.join(FIX77, "src", "app.py"),
                                   os.path.join(FIX77, "src",
                                                "auth_service.js"),
                                   os.path.join(FIX78, "src", "tricky.py"),
                                   os.path.join(FIX78, "src", "tricky.js")]),
            (TLSConfigAdapter(), [os.path.join(FIX77, "config",
                                                "nginx-tls.conf")]),
            (SSHConfigAdapter(), [os.path.join(FIX77, "config",
                                                "sshd_config")]),
            (LockfileAdapter(), [os.path.join(FIX77, "manifests",
                                              "requirements.txt"),
                                 os.path.join(FIX77, "manifests",
                                              "package-lock.json")])]:
        discovery.submit_adapter_run(adapter, paths, sess, eng_id,
                                     acquired_at=TS,
                                     engine_commit=ENGINE_COMMIT)
    return sess, eng_id


def _changed_estate(sess, eng_id, source_id, new_target_id):
    """The founder's own drift scenario: a NEW confirmed dependency
    appears on the estate (a service is found to use the exposed
    primitive) — a second engine run carrying the extra edge, then a
    NEW CBOM, a NEW assessment and a NEW migration (the stratified
    chain, re-run). Returns the new migration doc (recorded)."""
    graph = json.load(open(os.path.join(DS, "graph.json")))
    graph = copy.deepcopy(graph)
    graph["edges"].append({"from": new_target_id, "to": source_id,
                           "type": "uses_algorithm",
                           "evidence": "inventory"})
    TS2 = "2026-12-08T23:59:30Z"
    run_id = ids.new_run_id(eng_id)
    discovery.record_run(sess, {"id": run_id, "engagement_id": eng_id,
                                "source": {"kind": "engine-scan",
                                           "version": "v0.2.3",
                                           "engine_commit": "af60123"},
                                "scope": ["qa/chantier77/fixtures/*"],
                                "started_at": TS2, "finished_at": TS2,
                                "status": "completed",
                                "outputs": [
                                    {"kind": "graph",
                                     "evidence_id": "ev_81_graph2",
                                     "result_sha256": "0" * 64}]})
    ingest.ingest_graph(graph, {"run_id": run_id,
                                "engine_version": "v0.2.3",
                                "evidence_id": "ev_81_graph2",
                                "acquired_at": TS2}, sess)
    cbd = cbom.build_cbom(sess, eng_id, generated_at=TS2)
    cbom.record_cbom(sess, cbd)
    asd = assessment.build_assessment(sess, cbd["id"], generated_at=TS2)
    assessment.record_assessment(sess, asd)
    md = migration.build_migration(sess, asd["id"], generated_at=TS2)
    migration.record_migration(sess, md)
    return cbd, asd, md


@pytest.fixture(scope="module")
def estate81(tmp_path_factory):
    """The full reference chain: 77 -> 78 -> 79 -> 80 -> 81, all
    RECORDED — the orchestration test baseline."""
    s = Store(str(tmp_path_factory.mktemp("orc81") / "estate.db"))
    sess, eng_id = _estate(s)
    cbd = cbom.build_cbom(sess, eng_id, generated_at=TS)
    cbom.record_cbom(sess, cbd)
    asd = assessment.build_assessment(sess, cbd["id"], generated_at=TS)
    assessment.record_assessment(sess, asd)
    md = migration.build_migration(sess, asd["id"], generated_at=TS)
    migration.record_migration(sess, md)
    od = orchestration.build_orchestration(sess, md["id"],
                                            generated_at=TS)
    orchestration.record_orchestration(sess, od)
    yield s, sess, cbd, asd, md, od


def _pkgs(odoc):
    return odoc["program"]["packages"]


def _current(sess, od):
    return sess.get("orchestration", od["id"])


def _pick_proposed(doc, exclude=()):
    """A deterministic pending-approval candidate, never the drift-test
    target (algo:ec-null is reserved for the founder's own case)."""
    for p in doc["program"]["packages"]:
        if p["governance_status"] == "proposed" \
                and p["readiness"] == "pending-approval" \
                and p["id"] not in exclude \
                and p["source_asset_id"] != "algo:ec-null":
            return p
    raise AssertionError("no pending-approval candidate left")


# ────────────────────────────────────────────────── contract tests
def test_example_validates():
    ok, errs = v.check_file(
        os.path.join(ROOT, "examples", "orchestration__reference.json"),
        "orchestration")
    assert ok, errs


def test_settled_without_log_invalid():
    doc = json.load(open(os.path.join(
        ROOT, "examples", "orchestration__reference.json")))
    doc["program"]["packages"][0]["governance_status"] = "approved"
    ok, errs = v.validate(doc, "orchestration")
    assert not ok


def test_settled_missing_motive_invalid():
    doc = json.load(open(os.path.join(
        ROOT, "examples", "orchestration__reference.json")))
    p = doc["program"]["packages"][0]
    p["governance_status"] = "approved"
    p["decision_log"] = [{"kind": "decision-settled",
                          "by": "Vitalcheffe",
                          "at": "2026-12-08T10:00:00Z",
                          "motive": "",
                          "scope_ref": p["scope_fingerprint"],
                          "decision": "approved"}]
    ok, errs = v.validate(doc, "orchestration")
    assert not ok  # motive minLength 1 — a decision without a motive


def test_scope_drift_without_new_ref_invalid():
    doc = json.load(open(os.path.join(
        ROOT, "examples", "orchestration__reference.json")))
    p = doc["program"]["packages"][0]
    p["decision_validity"] = "stale"
    p["decision_log"] = [{"kind": "scope-drift",
                          "by": orchestration
                          .ORCHESTRATION_ENGINE_VERSION,
                          "at": "2026-12-08T10:00:00Z",
                          "motive": "moved",
                          "scope_ref": p["scope_fingerprint"]}]
    ok, errs = v.validate(doc, "orchestration")
    assert not ok


def test_ready_without_approved_invalid():
    doc = json.load(open(os.path.join(
        ROOT, "examples", "orchestration__reference.json")))
    doc["program"]["packages"][0]["readiness"] = "ready"
    ok, errs = v.validate(doc, "orchestration")
    assert not ok


def test_blocked_without_reasons_invalid():
    doc = json.load(open(os.path.join(
        ROOT, "examples", "orchestration__reference.json")))
    p = next(p for p in doc["program"]["packages"]
             if p["readiness"] == "blocked")
    p.pop("blocking_reasons", None)
    ok, errs = v.validate(doc, "orchestration")
    assert not ok


def test_bad_fingerprint_invalid():
    doc = json.load(open(os.path.join(
        ROOT, "examples", "orchestration__reference.json")))
    doc["program"]["packages"][0]["scope_fingerprint"] = "not-a-hash"
    ok, errs = v.validate(doc, "orchestration")
    assert not ok


# ─────────────────────────────────────────────────────── build tests
def test_build_over_recorded_migration(estate81):
    s, sess, cbd, asd, md, od = estate81
    assert od["migration_id"] == md["id"]
    assert od["assessment_id"] == asd["id"]
    assert od["cbom_id"] == cbd["id"]
    assert od["engine"] == "orchestration-1.0.0"


def test_build_unknown_migration_refused(estate81):
    s, sess, cbd, asd, md, od = estate81
    with pytest.raises(REFUSED):
        orchestration.build_orchestration(sess, "mig_missing0000")


def test_packages_match_work_packages(estate81):
    s, sess, cbd, asd, md, od = estate81
    wps = md["work_packages"]
    pkgs = _pkgs(od)
    assert len(pkgs) == len(wps) == 37
    by_wp = {p["migration_wp_id"]: p for p in pkgs}
    for w in wps:
        p = by_wp[w["id"]]
        assert p["scope_confirmed"] == sorted(w["scope_confirmed"])
        assert p["scope_uncertain"] == sorted(w["scope_uncertain"])
        assert p["inherited_status"] == w["status"]


def test_priorities_inherited_verbatim(estate81):
    s, sess, cbd, asd, md, od = estate81
    sc_by = {sc["id"]: sc for sc in md["scenarios"]}
    for p in _pkgs(od):
        sc = sc_by[p["scenario_id"]]
        assert p["priority_basis"] == sc["priority_basis"]


def test_statuses_proposed_and_logs_empty(estate81):
    s, sess, cbd, asd, md, od = estate81
    for p in _pkgs(od):
        assert p["governance_status"] == "proposed"
        assert p["decision_log"] == []
        assert p["decision_validity"] == "valid"


def test_build_deterministic(estate81):
    s, sess, cbd, asd, md, od = estate81
    od2 = orchestration.build_orchestration(sess, md["id"],
                                             generated_at=TS)
    assert orchestration.export_orchestration(od2) == \
        orchestration.export_orchestration(od)


# ────────────────────────────────────────────── schedule tests
def test_positions_permutation(estate81):
    s, sess, cbd, asd, md, od = estate81
    order = od["program"]["schedule"]["order"]
    pos = [o["position"] for o in order]
    assert sorted(pos) == list(range(1, len(_pkgs(od)) + 1))
    assert {o["gp_id"] for o in order} == {p["id"] for p in _pkgs(od)}


def test_hard_edges_respect_radius(estate81):
    s, sess, cbd, asd, md, od = estate81
    src_of = {p["id"]: p["source_asset_id"] for p in _pkgs(od)}
    radius = {(e["source_asset_id"], e["impacted_id"]): e["state"]
               for e in md["propagation"]["blast_radius"]}
    for e in od["program"]["schedule"]["edges"]:
        key = (src_of[e["from_gp"]], src_of[e["to_gp"]])
        assert e["edge_state"] == radius[key]
        assert e["basis"].startswith("blast-radius entry")
    pos = {o["gp_id"]: o["position"]
           for o in od["program"]["schedule"]["order"]}
    group = {o["gp_id"]: o["cycle_group"]
             for o in od["program"]["schedule"]["order"]}
    for e in od["program"]["schedule"]["edges"]:
        a, b = e["from_gp"], e["to_gp"]
        assert pos[a] < pos[b] or (group[a] is not None
                                   and group[a] == group[b])


def test_cycles_declared_match_scc(estate81):
    s, sess, cbd, asd, md, od = estate81
    adj = {}
    for e in od["program"]["schedule"]["edges"]:
        adj.setdefault(e["from_gp"], []).append(e["to_gp"])
    actual = orchestration._sccs(sorted(
        {p["id"] for p in _pkgs(od)}), adj)
    declared = [sorted(c["members"])
                for c in od["program"]["schedule"]["cycles"]]
    assert sorted(declared) == sorted(actual)
    assert od["quality"]["counts"]["schedule_cycles"] == len(actual)
    assert od["quality"]["counts"]["schedule_cycles"] >= 1


def test_cycle_members_ordered_by_priority(estate81):
    s, sess, cbd, asd, md, od = estate81
    gp_by = {p["id"]: p for p in _pkgs(od)}
    for c in od["program"]["schedule"]["cycles"]:
        keys = [orchestration._pkey(gp_by[m]) for m in c["members"]]
        assert keys == sorted(keys)


def test_coordination_only_without_hard(estate81):
    s, sess, cbd, asd, md, od = estate81
    hard = {(e["from_gp"], e["to_gp"])
            for e in od["program"]["schedule"]["edges"]}
    for e in od["program"]["schedule"]["coordination_edges"]:
        pair = (e["from_gp"], e["to_gp"])
        assert pair not in hard and pair[::-1] not in hard
        assert e["shared_assets"]


def test_schedule_deterministic(estate81):
    s, sess, cbd, asd, md, od = estate81
    od2 = orchestration.build_orchestration(sess, md["id"],
                                             generated_at=TS)
    assert od2["program"]["schedule"] == od["program"]["schedule"]


# ─────────────────────────────────────────────── readiness tests
def test_readiness_recomputed_matches(estate81):
    s, sess, cbd, asd, md, od = estate81
    pkg_by = {p["id"]: p for p in _pkgs(od)}
    preds = {}
    for e in od["program"]["schedule"]["edges"]:
        preds.setdefault(e["to_gp"], []).append(e["from_gp"])
    for p in _pkgs(od):
        r, blockers = orchestration._readiness_of(
            p, preds.get(p["id"], []), pkg_by)
        assert r == p["readiness"]
        if r == "blocked":
            assert {b["code"] for b in p["blocking_reasons"]} == \
                {b["code"] for b in blockers}


def test_pending_approval_when_clean(estate81):
    s, sess, cbd, asd, md, od = estate81
    clean = [p for p in _pkgs(od) if p["readiness"] == "pending-approval"]
    assert clean
    for p in clean:
        assert not p.get("blocking_reasons")
        assert p["governance_status"] in ("proposed",
                                          "requires-human-decision")


def test_blocked_reasons_carry_basis(estate81):
    s, sess, cbd, asd, md, od = estate81
    blocked = [p for p in _pkgs(od) if p["readiness"] == "blocked"]
    assert blocked
    for p in blocked:
        for b in p["blocking_reasons"]:
            assert b["code"] in orchestration.BLOCKING_CODES
            assert b["detail"] and b["basis"]


def test_blocked_as_ready_refused(estate81):
    s, sess, cbd, asd, md, od = estate81
    bad = copy.deepcopy(od)
    p = next(p for p in bad["program"]["packages"]
             if p["readiness"] == "blocked")
    p["readiness"] = "ready"
    p["governance_status"] = "approved"
    p["decision_log"] = [{
        "kind": "decision-settled", "by": "Vitalcheffe",
        "at": TS, "motive": "attempt",
        "scope_ref": p["scope_fingerprint"], "decision": "approved"}]
    p.pop("blocking_reasons", None)
    with pytest.raises(REFUSED):
        orchestration.record_orchestration(sess, bad)


# ─────────────────────────────────────── the human passage tests
def test_request_then_settle_approved(estate81):
    s, sess, cbd, asd, md, od = estate81
    doc = _current(sess, od)
    p = _pick_proposed(doc)
    orchestration.request_program_decision(
        sess, od["id"], p["id"], requested_by="founder",
        motive="the founder asks for a decision on this replacement "
               "program package")
    doc = orchestration.settle_program_decision(
        sess, od["id"], p["id"], decided_by="Vitalcheffe",
        motive="the laboratory replacement of this primitive is "
               "approved for its recorded scope",
        decision="approved")
    after = next(x for x in doc["program"]["packages"]
                if x["id"] == p["id"])
    assert after["governance_status"] == "approved"
    assert after["readiness"] == "ready"
    entry = after["decision_log"][-1]
    assert entry["kind"] == "decision-settled"
    assert entry["by"] == "Vitalcheffe"
    assert entry["motive"]
    assert entry["scope_ref"] == after["scope_fingerprint"]
    assert entry["at"]


def test_engine_cannot_settle(estate81):
    s, sess, cbd, asd, md, od = estate81
    doc = _current(sess, od)
    p = _pick_proposed(doc)
    orchestration.request_program_decision(
        sess, od["id"], p["id"], requested_by="founder",
        motive="asked for the machine-settlement refusal test")
    with pytest.raises(REFUSED):
        orchestration.settle_program_decision(
            sess, od["id"], p["id"],
            decided_by=orchestration.ORCHESTRATION_ENGINE_VERSION,
            motive="the engine tries to settle its own program",
            decision="approved")


def test_settle_requires_motive(estate81):
    s, sess, cbd, asd, md, od = estate81
    doc = _current(sess, od)
    p = _pick_proposed(doc)
    orchestration.request_program_decision(
        sess, od["id"], p["id"], requested_by="founder",
        motive="asked for the motive-less settlement refusal test")
    with pytest.raises(REFUSED):
        orchestration.settle_program_decision(
            sess, od["id"], p["id"], decided_by="Vitalcheffe",
            motive="  ", decision="approved")


def test_settle_requires_passage(estate81):
    s, sess, cbd, asd, md, od = estate81
    doc = _current(sess, od)
    p = _pick_proposed(doc)
    with pytest.raises(REFUSED):
        orchestration.settle_program_decision(
            sess, od["id"], p["id"], decided_by="Vitalcheffe",
            motive="trying to settle a package that never entered the "
                   "passage", decision="approved")


def test_request_wrong_status_refused(estate81):
    s, sess, cbd, asd, md, od = estate81
    doc = _current(sess, od)
    p = next(p for p in doc["program"]["packages"]
             if p["governance_status"] == "requires-human-decision")
    with pytest.raises(REFUSED):
        orchestration.request_program_decision(
            sess, od["id"], p["id"], requested_by="founder",
            motive="requesting a request")


def test_declined_path(estate81):
    s, sess, cbd, asd, md, od = estate81
    doc = _current(sess, od)
    p = _pick_proposed(doc)
    orchestration.request_program_decision(
        sess, od["id"], p["id"], requested_by="founder",
        motive="the founder asks for a decision before declining")
    doc = orchestration.settle_program_decision(
        sess, od["id"], p["id"], decided_by="Vitalcheffe",
        motive="the laboratory replacement of this primitive is "
               "declined for now — the business case does not hold",
        decision="declined")
    after = next(x for x in doc["program"]["packages"] if x["id"] == p["id"])
    assert after["governance_status"] == "declined"
    assert after["readiness"] == "declined"


# ───────────────────────────────────────────────── the wall tests
def test_arriving_approved_refused(estate81):
    s, sess, cbd, asd, md, od = estate81
    bad = copy.deepcopy(od)
    p = bad["program"]["packages"][0]
    p["governance_status"] = "approved"
    p["decision_log"] = [{
        "kind": "decision-settled", "by": "Vitalcheffe",
        "at": TS, "motive": "fabricated complete record",
        "scope_ref": p["scope_fingerprint"], "decision": "approved"}]
    with pytest.raises(REFUSED):
        orchestration.record_orchestration(sess, bad)


def test_execution_vocabulary_refused(estate81):
    s, sess, cbd, asd, md, od = estate81
    bad = copy.deepcopy(od)
    bad["notes"] = "the packages were migrated — migrates-to done"
    with pytest.raises(REFUSED):
        orchestration.record_orchestration(sess, bad)


def test_emptied_limitations_refused(estate81):
    s, sess, cbd, asd, md, od = estate81
    bad = copy.deepcopy(od)
    bad["report"]["limitations"] = ["everything is known"]
    with pytest.raises(REFUSED):
        orchestration.record_orchestration(sess, bad)


def test_no_execution_authority_limit_required(estate81):
    s, sess, cbd, asd, md, od = estate81
    bad = copy.deepcopy(od)
    bad["report"]["limitations"] = [
        l for l in bad["report"]["limitations"]
        if "no-execution-authority" not in l]
    with pytest.raises(REFUSED):
        orchestration.record_orchestration(sess, bad)


def test_incomplete_decision_log_refused(estate81):
    s, sess, cbd, asd, md, od = estate81
    bad = copy.deepcopy(od)
    p = bad["program"]["packages"][0]
    p["governance_status"] = "approved"
    p["decision_log"] = [{"kind": "decision-settled",
                          "by": "Vitalcheffe",
                          "at": TS,
                          "motive": "m",
                          "scope_ref": p["scope_fingerprint"]}]
    blob = orchestration.export_orchestration(bad)
    ok, _d, _s, problems = orchestration.verify_exported(blob)
    assert not ok


def test_fingerprint_tamper_refused(estate81):
    s, sess, cbd, asd, md, od = estate81
    bad = copy.deepcopy(od)
    bad["program"]["packages"][0]["scope_fingerprint"] = "a" * 16
    blob = orchestration.export_orchestration(bad)
    ok, _d, _s, problems = orchestration.verify_exported(blob)
    assert not ok


def test_readiness_tamper_refused(estate81):
    s, sess,cbd, asd, md, od = estate81
    bad = copy.deepcopy(od)
    p = next(p for p in bad["program"]["packages"]
             if p["readiness"] == "blocked")
    p["readiness"] = "pending-approval"
    p.pop("blocking_reasons", None)
    blob = orchestration.export_orchestration(bad)
    ok, _d, _s, problems = orchestration.verify_exported(blob)
    assert not ok


def test_hidden_drift_refused(estate81):
    s, sess, cbd, asd, md, od = estate81
    bad = copy.deepcopy(od)
    p = bad["program"]["packages"][0]
    p["scope_confirmed"] = sorted(p["scope_confirmed"] + ["asset:extra"])
    p["governance_status"] = "approved"
    p["decision_log"] = [{
        "kind": "decision-settled", "by": "Vitalcheffe",
        "at": TS, "motive": "settled against the OLD scope",
        "scope_ref": "0123456789abcdef", "decision": "approved"}]
    blob = orchestration.export_orchestration(bad)
    ok, _d, _s, problems = orchestration.verify_exported(blob)
    assert not ok  # settled scope_ref != current fingerprint, valid


# ─────────────────────────── the founder's own test case (drift)
def test_dependency_change_marks_stale(estate81):
    s, sess, cbd, asd, md, od = estate81
    # 1. approve the ec-null package against its recorded scope
    p = next(p for p in _pkgs(od)
             if p["source_asset_id"] == "algo:ec-null"
             and p["readiness"] == "pending-approval")
    orchestration.request_program_decision(
        sess, od["id"], p["id"], requested_by="founder",
        motive="the founder asks for a decision on the ec-null program")
    orchestration.settle_program_decision(
        sess, od["id"], p["id"], decided_by="Vitalcheffe",
        motive="approved for the recorded scope — the founder's test "
               "case starts here",
        decision="approved")
    doc = sess.get("orchestration", od["id"])
    after = next(x for x in doc["program"]["packages"] if x["id"] == p["id"])
    assert after["readiness"] == "ready"
    old_fp = after["scope_fingerprint"]
    old_scope = list(after["scope_confirmed"])
    # 2. a dependency changes: a service is found to use ec-null
    graph_nodes = json.load(open(os.path.join(
        DS, "graph.json")))["nodes"]
    target = next(n["id"] for n in sorted(graph_nodes,
                                          key=lambda n: n["id"])
                 if n["id"].startswith("asset:")
                 and n["id"] not in old_scope
                 and n["id"] != "algo:ec-null")
    cbd2, asd2, md2 = _changed_estate(sess, od["engagement_id"],
                                      "algo:ec-null", target)
    assert cbd2["id"] != cbd["id"] and md2["id"] != md["id"]
    # 3. re-evaluate the program against the new migration
    rep = orchestration.revalidate_program(sess, od["id"], md2["id"])
    assert rep["drifts"] >= 1
    assert rep["stale_decisions"] >= 1
    doc2 = sess.get("orchestration", od["id"])
    pkg = next(x for x in doc2["program"]["packages"]
               if x["id"] == p["id"])
    assert pkg["decision_validity"] == "stale"
    assert target in pkg["scope_confirmed"]
    assert len(pkg["scope_confirmed"]) > len(old_scope)
    drift = [e for e in pkg["decision_log"]
             if e["kind"] == "scope-drift"][-1]
    assert drift["scope_ref"] == old_fp
    assert drift["new_scope_ref"] == pkg["scope_fingerprint"]
    assert "no longer suffices" in drift["motive"]
    assert pkg["readiness"] == "blocked"
    assert any(b["code"] == "b-approval-stale"
               for b in pkg["blocking_reasons"])


def test_stale_blocked_and_reapproval(estate81):
    s, sess, cbd, asd, md, od = estate81
    doc = sess.get("orchestration", od["id"])
    pkg = next(x for x in doc["program"]["packages"]
               if x["decision_validity"] == "stale")
    # the stale package needs a FRESH human passage — never automatic
    with pytest.raises(REFUSED):
        orchestration.settle_program_decision(
            sess, od["id"], pkg["id"], decided_by="Vitalcheffe",
            motive="trying to settle without a fresh request",
            decision="approved")
    orchestration.request_program_decision(
        sess, od["id"], pkg["id"], requested_by="founder",
        motive="the scope drifted — a fresh decision is required")
    doc = orchestration.settle_program_decision(
        sess, od["id"], pkg["id"], decided_by="Vitalcheffe",
        motive="re-approved against the drifted scope, after "
               "examination",
        decision="approved")
    after = next(x for x in doc["program"]["packages"]
                 if x["id"] == pkg["id"])
    assert after["decision_validity"] == "valid"
    assert after["decision_log"][-1]["scope_ref"] == \
        after["scope_fingerprint"]


def test_no_drift_packages_untouched(estate81):
    s, sess, cbd, asd, md, od = estate81
    doc = sess.get("orchestration", od["id"])
    for p in _pkgs(doc):
        has_drift = any(e["kind"] == "scope-drift"
                        for e in p["decision_log"])
        if not has_drift and p["governance_status"] in (
                "approved", "declined"):
            assert p["decision_validity"] == "valid"


def test_revalidated_doc_bytes_verify(estate81):
    s, sess, cbd, asd, md, od = estate81
    doc = sess.get("orchestration", od["id"])
    assert doc.get("revalidated_against")
    blob = orchestration.export_orchestration(doc)
    ok, _d, sha, problems = orchestration.verify_exported(blob)
    assert ok and not problems


def test_hidden_stale_refused_after_drift(estate81):
    s, sess, cbd, asd, md, od = estate81
    doc = sess.get("orchestration", od["id"])
    bad = copy.deepcopy(doc)
    # the drift-experienced package: hide the fact that its CURRENT
    # approval was recorded against the OLD scope — drop the
    # re-approval entry and keep validity "valid"
    pkg = next(p for p in bad["program"]["packages"]
               if any(e["kind"] == "scope-drift"
                      for e in p["decision_log"]))
    pkg["decision_log"] = [
        e for e in pkg["decision_log"]
        if not (e["kind"] == "decision-settled"
                and e["scope_ref"] == pkg["scope_fingerprint"])]
    settled = [e for e in pkg["decision_log"]
               if e["kind"] == "decision-settled"]
    assert settled and settled[-1]["scope_ref"] != \
        pkg["scope_fingerprint"]
    assert pkg["decision_validity"] == "valid"
    blob = orchestration.export_orchestration(bad)
    ok, _d, _s, problems = orchestration.verify_exported(blob)
    assert not ok  # the approval recorded against the old scope is
    # presented as sufficient — refused from the bytes alone


# ─────────────────────────────────── store / round-trip tests
def test_store_migration_13_and_versioning(estate81):
    s, sess, cbd, asd, md, od = estate81
    rows = s.conn.execute(
        "SELECT version FROM schema_migrations "
        "WHERE version = 13").fetchone()
    assert rows is not None
    hist = sess.history("orchestration", od["id"])
    assert len(hist) >= 4  # record + passage + drift passage + revalidate
    assert hist[-1]["version"] > hist[0]["version"]


def test_tenant_isolation(estate81):
    s, sess, cbd, asd, md, od = estate81
    s.create_org({"id": "org_rival", "name": "Rival Corp",
                  "kind": "client"})
    rival = s.session("org_rival", actor="rival")
    assert rival.list("orchestration") == []
    with pytest.raises(CrossTenantAccess):
        rival.get("orchestration", od["id"])


def test_roundtrip_immutable(estate81):
    s, sess, cbd, asd, md, od = estate81
    doc = sess.get("orchestration", od["id"])
    blob = orchestration.export_orchestration(doc)
    ok, _d, sha, problems = orchestration.verify_exported(blob)
    assert ok and not problems
    s.create_org({"id": "org_archive81", "name": "Archive Corp 81",
                  "kind": "client"})
    arch = s.session("org_archive81", actor="demo-81")
    rep = orchestration.reingest_orchestration(arch, blob)
    assert rep["sha256"] == sha
    assert arch.get("orchestration", doc["id"])["id"] == doc["id"]
    assert rep["verified"]


def test_vocabulary_clean_in_engine():
    """The engine's own constants never carry the forbidden tokens —
    the approval-is-not-execution wall is not tripped by the engine
    itself."""
    blob = json.dumps(
        {"l": orchestration.ORCHESTRATION_ENGINE_LIMITS,
         "p": orchestration.PRECONDITIONS},
        ensure_ascii=False)
    for tok in orchestration.FORBIDDEN_TOKENS:
        assert tok not in blob, tok
