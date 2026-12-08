"""Chantier 80 — Multi-hop Dependency Intelligence & Migration
Foundations test suites (ADR-T011 / BRIEF-80).

Families (the founder's five capabilities + six anti-confusion walls):
  contract tests       — migration-1.0.0: hop conditionals
                         (confirmed => evidence_ref, inferred => basis),
                         scenario status enum ['drafted'], work-package
                         status enum + decided_by conditional
  build tests          — the full estate (77 -> 78 -> 79 -> 80): the
                         sources are the exposed classes, multi-hop
                         entries REALLY exist (>= 2 hops), paths carry
                         real relations, the one-hop preserves the
                         consumed assessment's impacts
  livrable tests       — propagation / paths (explicit, weakest-edge
                         state) / constraints (observed basis) /
                         scenarios (priorities + uncertainties
                         inherited) / work packages (proposed actions)
  wall tests           — the SIX refusals: fabricated hop; promoted
                         chain; promoted radius entry; wp approved
                         without the passage; migrates-to present;
                         emptied limitations — plus the human passage
                         (request -> settle) and its machine refusal
  store tests          — versioned, deterministic, tenant-isolated
  round-trip tests     — export -> verify -> re-ingest immutable
                         (founder audit axis #4, extended to 80)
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
from tsf import migration  # noqa: E402
from tsf.adapters import (SourceCodeAdapter, TLSConfigAdapter,  # noqa: E402
                          SSHConfigAdapter, LockfileAdapter)
from tsf.store import Store, CrossTenantAccess  # noqa: E402
from validator import tsfvalidate as v  # noqa: E402

FIX77 = os.path.join(ROOT, "qa", "chantier77", "fixtures")
FIX78 = os.path.join(ROOT, "qa", "chantier78", "fixtures")
DS = "/home/z/my-project/ecosystem/harch-cryptomap/data/lab"
TS = "2026-12-08T23:59:00Z"
ENGINE_COMMIT = "3ab3c4a"

REFUSED = (migration.MigrationError, discovery.DiscoveryError)


def _estate(store, org_id="org_labref", eng_id="eng_mig80",
            actor="pytest-80"):
    """Engine ingestion (74) + the 4 chantier 77 adapter runs (77) on
    the real fixtures — the discovery state the CBOM (78), the
    assessment (79) and the migration intelligence (80) are built
    from."""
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
            "outputs": [{"kind": "inventory", "evidence_id": "ev_80_inv",
                         "result_sha256": "0" * 64},
                        {"kind": "graph", "evidence_id": "ev_80_graph",
                         "result_sha256": "0" * 64}]}
    discovery.record_run(sess, erun)
    ingest.ingest_inventory(inv, reg, {"run_id": run_id,
                                       "engine_version": "v0.2.3",
                                       "evidence_id": "ev_80_inv",
                                       "acquired_at": TS}, sess)
    ingest.ingest_graph(graph, {"run_id": run_id,
                                "engine_version": "v0.2.3",
                                "evidence_id": "ev_80_graph",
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


@pytest.fixture(scope="module")
def estate80(tmp_path_factory):
    """The full reference estate + its RECORDED CBOM (78) + RECORDED
    assessment (79) — the migration intelligence test baseline."""
    s = Store(str(tmp_path_factory.mktemp("mig80") / "estate.db"))
    sess, eng_id = _estate(s)
    cbd = cbom.build_cbom(sess, eng_id, generated_at=TS)
    cbom.record_cbom(sess, cbd)
    asd = assessment.build_assessment(sess, cbd["id"], generated_at=TS)
    assessment.record_assessment(sess, asd)
    md = migration.build_migration(sess, asd["id"], generated_at=TS)
    migration.record_migration(sess, md)
    yield s, sess, cbd, asd, md
    s.close()


# ═════════════════════════════════════════════════════════ contract tests
def test_migration_example_validates():
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "migration__reference.json"),
                         encoding="utf-8"))
    ok, errs = v.validate(doc, "migration")
    assert ok, errs


def test_confirmed_hop_without_evidence_is_invalid():
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "migration__reference.json"),
                         encoding="utf-8"))
    hop = next(h for p in doc["paths"] for h in p["hops"]
               if h["state"] == "confirmed")
    del hop["evidence_ref"]
    ok, errs = v.validate(doc, "migration")
    assert not ok, "a confirmed hop without its relation's evidence " \
        "must be INVALID at the contract itself"


def test_inferred_hop_without_basis_is_invalid():
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "migration__reference.json"),
                         encoding="utf-8"))
    hop = next(h for p in doc["paths"] for h in p["hops"]
               if h["state"] == "inferred")
    del hop["basis"]
    ok, errs = v.validate(doc, "migration")
    assert not ok, "an inferred hop without its derivation basis must " \
        "be INVALID at the contract itself"


def test_scenario_status_not_drafted_is_invalid():
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "migration__reference.json"),
                         encoding="utf-8"))
    doc["scenarios"][0]["status"] = "in-progress"
    ok, errs = v.validate(doc, "migration")
    assert not ok, "a scenario is drafted — anything else is INVALID"


def test_wp_approved_without_decided_by_is_invalid():
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "migration__reference.json"),
                         encoding="utf-8"))
    wp = doc["work_packages"][0]
    assert wp["status"] == "proposed"
    wp["status"] = "approved"
    ok, errs = v.validate(doc, "migration")
    assert not ok, "an approved work package WITHOUT decided_by must " \
        "be INVALID — the approval trace is contractual"


def test_wp_status_outside_enum_is_invalid():
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "migration__reference.json"),
                         encoding="utf-8"))
    doc["work_packages"][0]["status"] = "started"
    ok, errs = v.validate(doc, "migration")
    assert not ok, "the work-package status vocabulary is closed"


# ═══════════════════════════════════════════════════════════ build tests
def test_build_consumes_a_recorded_assessment(estate80):
    _s, sess, _c, _a, md = estate80
    assert md["assessment_id"]
    with pytest.raises(migration.MigrationError):
        migration.build_migration(sess, "asm_doesnotexist00")


def test_sources_are_the_exposed_classes(estate80):
    _s, _sess, _c, _a, md = estate80
    sources = md["propagation"]["sources"]
    assert len(sources) == 37
    assert all(s["exposure_class"] in ("quantum-exposed",
                                       "legacy-deprecated",
                                       "unclassified")
               for s in sources)


def test_multi_hop_entries_really_exist(estate80):
    """The founder's capability #1 — indirect impacts at several
    levels, not just the 79's one-hop neighbours."""
    _s, _sess, _c, _a, md = estate80
    counts = md["quality"]["counts"]
    assert counts["multi_hop_entries"] >= 20
    deep = [e for e in md["propagation"]["blast_radius"]
            if e["min_depth"] >= 2]
    assert all(e["min_depth"] <= md["max_depth"] for e in deep)
    assert len(deep) == counts["multi_hop_entries"]


def test_paths_carry_real_relations(estate80):
    """The founder's capability #2 — every hop cites ITS real CBOM
    relation with matching endpoints and state."""
    _s, _sess, cbd, _a, md = estate80
    rels = {r["id"]: r for r in cbd["relations"]}
    for p in md["paths"]:
        node = p["source_asset_id"]
        for h in p["hops"]:
            rel = rels[h["relation_id"]]
            assert (rel["from"], rel["to"]) == (h["from"], h["to"])
            assert rel["state"] == h["state"]
            if h["state"] == "confirmed":
                assert h["evidence_ref"] == \
                    (rel.get("provenance") or {}).get("evidence_ref")
            else:
                assert h["basis"] == rel.get("basis")
            node = h["to"] if h["from"] == node else h["from"]
        assert node == p["reached_id"]


def test_one_hop_preserves_the_assessment(estate80):
    """Anti-confusion wall #5 — at one hop, the 80's impacts coincide
    with the consumed assessment's (same pairs, same states)."""
    _s, _sess, _c, asd, md = estate80
    impacts79 = {(i["exposed_asset_id"], i["impacted_id"]): i["impact"]
                 for i in asd["dependencies"]["impacts"]}
    direct80 = {(e["source_asset_id"], e["impacted_id"]): e["state"]
                for e in md["propagation"]["blast_radius"]
                if e["min_depth"] == 1}
    assert direct80.keys() == impacts79.keys()
    for k, v in impacts79.items():
        if v == "confirmed":
            assert direct80[k] == "confirmed", \
                "a confirmed assessment impact was downgraded — the 80 " \
                "never contradicts the 79"


def test_chain_state_is_the_weakest_edge(estate80):
    """Anti-confusion wall #1 — a chain carrying an inferred relation
    stays explicitly uncertain."""
    _s, _sess, _c, _a, md = estate80
    for p in md["paths"]:
        inferred = sum(1 for h in p["hops"] if h["state"] == "inferred")
        assert p["inferred_hops"] == inferred
        if inferred:
            assert p["state"] == "potential"
        else:
            assert p["state"] == "confirmed"
    assert sum(1 for p in md["paths"]
               if p["state"] == "potential") == \
        md["quality"]["counts"]["paths_by_state"]["potential"]
    # the degraded chains exist on the reference estate (1 inferred edge)
    assert any(p["state"] == "potential" for p in md["paths"])


def test_radius_confirmed_requires_a_confirmed_path(estate80):
    _s, _sess, _c, _a, md = estate80
    path_by_id = {p["id"]: p for p in md["paths"]}
    for e in md["propagation"]["blast_radius"]:
        via = [path_by_id[i] for i in e["via_paths"]]
        conf = any(p["state"] == "confirmed" for p in via)
        assert (e["state"] == "confirmed") == conf
        assert e["min_depth"] == min(p["depth"] for p in via)


def test_document_id_is_deterministic(estate80):
    _s, sess, _c, _a, md = estate80
    again = migration.build_migration(sess, md["assessment_id"],
                                       generated_at=TS)
    assert again["id"] == md["id"]


# ═══════════════════════════════════════════════════ livrable tests
def test_constraints_carry_observed_basis(estate80):
    """The founder's capability #4 — constraints and incompatibilities,
    each derived from an observed fact."""
    _s, _sess, _c, _a, md = estate80
    cons = md["constraints"]
    assert len(cons) >= 40
    codes = {c["code"] for c in cons}
    assert codes <= set(migration.CONSTRAINT_CODES)
    assert all(c["observed"] and c["basis"] for c in cons)
    assert "c-existing-pqc-capacity" in codes
    assert "c-dangling-references-estate" in codes
    assert "c-standardization-pending" in codes  # jwt-signature estate


def test_scenarios_inherit_the_priorities(estate80):
    _s, _sess, _c, asd, md = estate80
    pr = {p["asset_id"]: p for p in asd["priorities"]}
    assert len(md["scenarios"]) == 37
    for sc in md["scenarios"]:
        assert sc["status"] == "drafted"
        ref = pr[sc["source_asset_id"]]
        assert sc["priority_basis"]["score"] == ref["score"]
        assert sc["priority_basis"]["decision_status"] == \
            ref["decision_status"]


def test_scenarios_inherit_uncertainties(estate80):
    """The founder's rule: a chain with an uncertain relation stays
    explicitly uncertain — the scenario carries it."""
    _s, _sess, _c, _a, md = estate80
    for sc in md["scenarios"]:
        assert len(sc["inherited_uncertainties"]) >= 1
        if sc["blast_radius_summary"]["potential"] > 0:
            assert any("degraded chain" in u
                       for u in sc["inherited_uncertainties"])


def test_work_packages_are_foundations(estate80):
    """The founder's capability #5 + rule — proposed packages, never a
    performed migration."""
    _s, _sess, _c, _a, md = estate80
    wps = md["work_packages"]
    assert len(wps) == 37
    assert all(w["status"] == "proposed" for w in wps)
    assert all(len(w["scope_confirmed"]) >= 1 for w in wps)
    assert all(a["action"] in migration.WP_ACTIONS
               for w in wps for a in w["proposed_actions"])
    assert all(a["basis"] for w in wps for a in w["proposed_actions"])
    # the uncertain scope stays SEPARATE from the confirmed scope
    for w in wps:
        assert not set(w["scope_confirmed"]) & set(w["scope_uncertain"])


def test_report_limitations_inherit_all_layers(estate80):
    """Anti-confusion wall #4 — CBOM blind spots + assessment method
    limits verbatim + the engine's own."""
    _s, _sess, cbd, _a, md = estate80
    limits = "\n".join(md["report"]["limitations"])
    for b in cbd["blind_spots"]:
        assert b["origin"] in limits and b["detail"] in limits
    for l in assessment.ASSESSOR_LIMITS:
        assert l["limitation"] in limits
    for l in migration.MIGRATION_ENGINE_LIMITS:
        assert l["limitation"] in limits


# ═══════════════════════════════════════════════════════════ wall tests
def test_fabricated_hop_refused(estate80):
    """Anti-confusion wall #2 — the propagation reads the graph, it
    never writes an edge."""
    _s, sess, _c, _a, md = estate80
    bad = copy.deepcopy(md)
    bad["paths"][0]["hops"][0]["relation_id"] = "dep_fabricated00"
    with pytest.raises(REFUSED):
        migration.record_migration(sess, bad)


def test_promoted_chain_refused(estate80):
    """Wall #1 — a potential path rewritten 'confirmed' (with a
    fabricated evidence_ref on the inferred hop) is REFUSED."""
    _s, sess, _c, _a, md = estate80
    bad = copy.deepcopy(md)
    p = next(p for p in bad["paths"] if p["state"] == "potential")
    p["state"] = "confirmed"
    for h in p["hops"]:
        if h["state"] == "inferred":
            h["state"] = "confirmed"
            h["evidence_ref"] = "run:fabricated/evidence:ev_fab80"
            del h["basis"]
    with pytest.raises(REFUSED):
        migration.record_migration(sess, bad)


def test_promoted_radius_entry_refused(estate80):
    """Wall #1 — a potential blast-radius entry promoted 'confirmed'
    while all its paths stay potential is REFUSED."""
    _s, sess, _c, _a, md = estate80
    bad = copy.deepcopy(md)
    e = next(e for e in bad["propagation"]["blast_radius"]
             if e["state"] == "potential")
    e["state"] = "confirmed"
    with pytest.raises(REFUSED):
        migration.record_migration(sess, bad)


def test_wp_approved_without_passage_refused(estate80):
    """Wall #3 — a doc ARRIVING with an already-approved package (even
    with a decided_by) is REFUSED: approval exists only through the
    human passage."""
    _s, sess, _c, _a, md = estate80
    bad = copy.deepcopy(md)
    bad["work_packages"][0]["status"] = "approved"
    bad["work_packages"][0]["decided_by"] = "Vitalcheffe"
    with pytest.raises(REFUSED):
        migration.record_migration(sess, bad)


def test_migrates_to_present_refused(estate80):
    """Wall #3 — no migrates-to is ever emitted by the 80."""
    _s, sess, _c, _a, md = estate80
    bad = copy.deepcopy(md)
    bad["notes"] = "migrates-to ml-kem for the estate"
    with pytest.raises(REFUSED):
        migration.record_migration(sess, bad)


def test_emptied_limitations_refused(estate80):
    """Wall #4 — a document whose limitations lost the inherited
    blind spots is REFUSED."""
    _s, sess, _c, _a, md = estate80
    bad = copy.deepcopy(md)
    bad["report"]["limitations"] = ["light document, everything known"]
    with pytest.raises(REFUSED):
        migration.record_migration(sess, bad)


def test_scenario_without_inherited_uncertainty_refused(estate80):
    """Wall #6 — a scenario with an uncertain radius and no declared
    uncertainty is REFUSED."""
    _s, sess, _c, _a, md = estate80
    bad = copy.deepcopy(md)
    sc = next(s for s in bad["scenarios"]
              if s["blast_radius_summary"]["potential"] > 0)
    sc["inherited_uncertainties"] = [
        u for u in sc["inherited_uncertainties"]
        if "degraded chain" not in u]
    with pytest.raises(REFUSED):
        migration.record_migration(sess, bad)


# ═════════════════════════════════ the human passage (wall #3's way)
def test_wp_human_passage(estate80):
    """proposed -> requires-human-decision -> approved BY A HUMAN; and
    the engine can NEVER settle its own proposal."""
    _s, sess, _c, _a, md = estate80
    mid, wp_id = md["id"], md["work_packages"][0]["id"]
    doc = migration.request_wp_decision(sess, mid, wp_id,
                                        requested_by="founder")
    wp = next(w for w in doc["work_packages"] if w["id"] == wp_id)
    assert wp["status"] == "requires-human-decision"
    assert wp["requested_by"] == "founder"
    # the engine cannot settle its own proposal
    with pytest.raises(migration.MigrationError):
        migration.settle_wp_decision(
            sess, mid, wp_id,
            decided_by=migration.MIGRATION_ENGINE_VERSION,
            decision="approved")
    # a human settles
    doc = migration.settle_wp_decision(sess, mid, wp_id,
                                       decided_by="Vitalcheffe",
                                       decision="approved")
    wp = next(w for w in doc["work_packages"] if w["id"] == wp_id)
    assert wp["status"] == "approved" and wp["decided_by"] == "Vitalcheffe"
    # a settled package can neither re-enter the passage nor be settled
    with pytest.raises(migration.MigrationError):
        migration.request_wp_decision(sess, mid, wp_id, "founder")
    with pytest.raises(migration.MigrationError):
        migration.settle_wp_decision(sess, mid, wp_id,
                                     decided_by="Vitalcheffe",
                                     decision="declined")


def test_wp_decision_vocabulary(estate80):
    _s, sess, _c, _a, md = estate80
    mid = md["id"]
    wp_id = md["work_packages"][2]["id"]
    doc = migration.request_wp_decision(sess, mid, wp_id, "founder")
    assert doc["work_packages"][2]["status"] == "requires-human-decision"
    with pytest.raises(migration.MigrationError):
        migration.settle_wp_decision(sess, mid, wp_id, "Vitalcheffe",
                                     decision="maybe")
    doc = migration.settle_wp_decision(sess, mid, wp_id, "Vitalcheffe",
                                       decision="proposed")
    assert doc["work_packages"][2]["status"] == "proposed"


# ═════════════════════════════════════════════════════════ store tests
def test_migration_store_versioning(estate80):
    _s, sess, _c, _a, md = estate80
    hist = sess.history("migration", md["id"])
    assert len(hist) >= 1
    assert hist[-1]["doc"]["id"] == md["id"]


def test_migration_tenant_isolation(estate80):
    s, sess, _c, _a, md = estate80
    s.create_org({"id": "org_rival", "name": "Rival Corp",
                  "kind": "client"})
    rival = s.session("org_rival", actor="pytest-80")
    with pytest.raises(CrossTenantAccess):
        rival.get("migration", md["id"])
    assert rival.list("migration") == []


# ═════════════════════════════════════════════════ round-trip tests
def test_export_verify_reingest_immutable(estate80):
    """Founder audit axis #4 — the same bytes hash to the SAME
    content-addressed evidence id in any tenant."""
    s, sess, _c, _a, md = estate80
    blob = migration.export_migration(md)
    ok, _d, sha, problems = migration.verify_exported(blob)
    assert ok and not problems
    s.create_org({"id": "org_archive80", "name": "Archive Corp 80",
                  "kind": "client"})
    arch = s.session("org_archive80", actor="pytest-80")
    rep = migration.reingest_migration(arch, blob)
    back = arch.get("migration", md["id"])
    assert back["id"] == rep["migration_id"] == md["id"]
    assert rep["sha256"] == sha
    assert rep["verified"] is True


def test_reingest_refuses_tampered_bytes(estate80):
    """A tampered document (count lie) fails the self-consistency
    verification from the bytes alone."""
    s, _sess, _c, _a, md = estate80
    blob = migration.export_migration(md)
    text = blob.decode("utf-8").replace(
        '"sources": 37', '"sources": 36', 1)
    ok, _d, _sha, problems = migration.verify_exported(
        text.encode("utf-8"))
    assert not ok and problems
