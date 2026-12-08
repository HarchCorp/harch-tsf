"""Chantier 79 — Assessment test suites (ADR-T010 / BRIEF-79).

Families (the founder's six transformations + five anti-confusion walls):
  contract tests       — assessment-1.0.0: the unknown zone REQUIRED,
                         impact conditionals (confirmed => evidence_ref,
                         potential => basis), decision_status enum,
                         recommendation status enum ['recommended']
  build tests          — the full estate (77 discovery -> 78 CBOM ->
                         79 assessment): every CBOM asset carries
                         exactly one exposure entry; classes counted;
                         unknown zone inherited VERBATIM from the CBOM
                         blind spots; deterministic ids/scores
  six-livrable tests   — exposure / risk (traceable factors with basis) /
                         dependencies (impact states inherited from the
                         edge states) / pqc readiness (symmetrical) /
                         priorities (computed, justified, total order) /
                         report (five sections, limitations inherited)
  wall tests           — the FIVE refusals: empty unknown zone;
                         inferred promoted confirmed (fabricated proof);
                         vulnerability vocabulary; computed directly
                         validated; recommendation accomplished /
                         migrates-to present — plus the human passage
                         (request -> settle) and its machine refusal
  store tests          — versioned, deterministic, tenant-isolated
  round-trip tests     — export -> verify -> re-ingest immutable
                         (founder audit axis #4, extended to 79)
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
from tsf.adapters import (SourceCodeAdapter, TLSConfigAdapter,  # noqa: E402
                          SSHConfigAdapter, LockfileAdapter)
from tsf.store import Store, CrossTenantAccess  # noqa: E402
from validator import tsfvalidate as v  # noqa: E402

FIX77 = os.path.join(ROOT, "qa", "chantier77", "fixtures")
FIX78 = os.path.join(ROOT, "qa", "chantier78", "fixtures")
DS = "/home/z/my-project/ecosystem/harch-cryptomap/data/lab"
TS = "2026-12-08T23:59:00Z"
ENGINE_COMMIT = "f14563d"


def _estate(store, org_id="org_labref", eng_id="eng_asm79",
            actor="pytest-79"):
    """Engine ingestion (74) + the 4 chantier 77 adapter runs (77) on
    the real fixtures — the discovery state the CBOM (78) and the
    assessment (79) are built from."""
    store.create_org({"id": org_id, "name": "Harch Reference Estate (lab)",
                      "kind": "reference-lab"})
    sess = store.session(org_id, actor=actor)
    eng = {"id": eng_id, "org_id": org_id,
           "client": {"name": "Harch Reference Estate (lab)",
                      "sector": "technology", "country": "MA"},
           "offering": "pq-exposure-discovery", "status": "discovery",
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
            "outputs": [{"kind": "inventory", "evidence_id": "ev_79_inv",
                         "result_sha256": "0" * 64},
                        {"kind": "graph", "evidence_id": "ev_79_graph",
                         "result_sha256": "0" * 64}]}
    discovery.record_run(sess, erun)
    ingest.ingest_inventory(inv, reg, {"run_id": run_id,
                                       "engine_version": "v0.2.3",
                                       "evidence_id": "ev_79_inv",
                                       "acquired_at": TS}, sess)
    ingest.ingest_graph(graph, {"run_id": run_id,
                                "engine_version": "v0.2.3",
                                "evidence_id": "ev_79_graph",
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
def estate79(tmp_path_factory):
    """The full reference estate + its RECORDED CBOM (78) — the
    assessment test baseline."""
    s = Store(str(tmp_path_factory.mktemp("asm79") / "estate.db"))
    sess, eng_id = _estate(s)
    doc = cbom.build_cbom(sess, eng_id, generated_at=TS)
    cbom.record_cbom(sess, doc)
    yield s, sess, doc
    s.close()


# ═══════════════════════════════════════════════════════ contract tests
def test_assessment_example_validates():
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "assessment__reference.json"),
                         encoding="utf-8"))
    ok, errs = v.validate(doc, "assessment")
    assert ok, errs


def test_assessment_without_unknown_zone_is_invalid():
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "assessment__reference.json"),
                         encoding="utf-8"))
    doc["exposure"]["unknown_exposure"] = []
    ok, errs = v.validate(doc, "assessment")
    assert not ok, "an assessment without an unknown zone (the CBOM " \
        "blind spots inherited) must be INVALID at the contract itself"


def test_confirmed_impact_without_evidence_is_invalid():
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "assessment__reference.json"),
                         encoding="utf-8"))
    imp = next(i for i in doc["dependencies"]["impacts"]
               if i["impact"] == "confirmed")
    imp.pop("evidence_ref")
    ok, errs = v.validate(doc, "assessment")
    assert not ok, "a confirmed impact without evidence_ref must be " \
        "INVALID at the contract itself (wall #2, executable twice)"


def test_potential_impact_without_basis_is_invalid():
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "assessment__reference.json"),
                         encoding="utf-8"))
    imp = next(i for i in doc["dependencies"]["impacts"]
               if i["impact"] == "potential")
    imp.pop("basis")
    ok, errs = v.validate(doc, "assessment")
    assert not ok, "a potential impact without its derivation basis " \
        "must be INVALID at the contract itself"


def test_decision_status_outside_enum_is_invalid():
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "assessment__reference.json"),
                         encoding="utf-8"))
    doc["priorities"][0]["decision_status"] = "approved-by-machine"
    ok, errs = v.validate(doc, "assessment")
    assert not ok


def test_recommendation_accomplished_is_invalid():
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "assessment__reference.json"),
                         encoding="utf-8"))
    doc["report"]["recommendations"][0]["status"] = "accomplished"
    ok, errs = v.validate(doc, "assessment")
    assert not ok, "a recommendation 'accomplished' must be INVALID — " \
        "a plan is not a performed migration (wall #5, contract-side)"


# ═════════════════════════════════════════════════════════ build tests
def test_build_assessment_from_recorded_cbom(estate79):
    _s, sess, cbdoc = estate79
    doc = assessment.build_assessment(sess, cbdoc["id"], generated_at=TS)
    assert doc["cbom_id"] == cbdoc["id"]
    assert doc["assessor"] == assessment.ASSESSOR_VERSION
    assert all(c["ok"] for c in doc["quality"]["checks"]), \
        [c for c in doc["quality"]["checks"] if not c["ok"]]
    assert doc["id"].startswith("asm_")


def test_build_refuses_unknown_cbom(estate79):
    _s, sess, _c = estate79
    with pytest.raises(assessment.AssessmentError):
        assessment.build_assessment(sess, "cbom_0000000000")


def test_exposure_covers_every_cbom_asset_exactly(estate79):
    _s, sess, cbdoc = estate79
    doc = assessment.build_assessment(sess, cbdoc["id"], generated_at=TS)
    entries = doc["exposure"]["entries"]
    cbom_ids = [a["id"] for a in cbdoc["assets"]]
    entry_ids = [e["asset_id"] for e in entries]
    assert sorted(cbom_ids) == sorted(entry_ids)
    assert len(entry_ids) == len(set(entry_ids))
    assert doc["quality"]["counts"]["exposure_entries"] == len(entries)


def test_exposure_classes_versioned_map(estate79):
    _s, sess, cbdoc = estate79
    doc = assessment.build_assessment(sess, cbdoc["id"], generated_at=TS)
    classes = doc["exposure"]["classes"]
    # measured on the reference estate: RSA/EC/… assets are exposed
    assert classes.get("quantum-exposed", 0) >= 20
    assert classes.get("quantum-resistant-present", 0) >= 1  # ml-kem
    assert classes.get("legacy-deprecated", 0) >= 1          # sha1/3des
    # classes are the VERSIONED map's vocabulary, never free text
    allowed = {"quantum-exposed", "legacy-deprecated",
               "quantum-resistant-present", "quantum-safe",
               "unclassified", "not-assessable"}
    assert set(classes) <= allowed
    for e in doc["exposure"]["entries"]:
        assert e["exposure_class"] in allowed
        assert e["basis"], "an exposure class always carries its basis"


def test_unknown_zone_inherited_verbatim(estate79):
    """Wall #1, positive side — the unknown exposure zone is the CBOM
    blind spots, verbatim, every one of them."""
    _s, sess, cbdoc = estate79
    doc = assessment.build_assessment(sess, cbdoc["id"], generated_at=TS)
    proj = {(b["origin"], b["detail"]) for b in cbdoc["blind_spots"]}
    got = {(u["origin"], u["detail"])
           for u in doc["exposure"]["unknown_exposure"]}
    assert proj == got
    assert len(got) >= 20  # the reference estate declares its blind spots


def test_deterministic_ids_and_scores(estate79):
    _s, sess, cbdoc = estate79
    d1 = assessment.build_assessment(sess, cbdoc["id"], generated_at=TS)
    d2 = assessment.build_assessment(sess, cbdom := cbdoc["id"],
                                     generated_at=TS)
    assert d1["id"] == d2["id"]
    assert [p["asset_id"] for p in d1["priorities"]] == \
        [p["asset_id"] for p in d2["priorities"]]
    assert d1["priorities"] == d2["priorities"]


# ══════════════════════════════════════════ the six livrables, in depth
def test_livrable2_factors_traceable(estate79):
    _s, sess, cbdoc = estate79
    doc = assessment.build_assessment(sess, cbdoc["id"], generated_at=TS)
    cbom_assets = {a["id"]: a for a in cbdoc["assets"]}
    for a in doc["risk"]["analyses"]:
        assert a["factors"], "an analysis carries at least one factor"
        for f in a["factors"]:
            assert f["code"] in assessment.FACTOR_WEIGHTS
            assert f["observed"]
            assert f["basis"].startswith("asset:%s " % a["asset_id"]) \
                or f["basis"].startswith("CBOM "), \
                "the factor cites what it observed — never invented"
    # the small RSA key is a measured factor of the reference estate
    small = next(a for a in doc["risk"]["analyses"]
                 if any(f["code"] ==
                        "f-key-size-below-published-minimum"
                        for f in a["factors"]))
    assert cbom_assets[small["asset_id"]]["key_size"] < 2048


def test_livrable3_impacts_inherit_edge_states(estate79):
    """Wall #2, positive side — confirmed edges carry confirmed impacts
    with the edge evidence at the back; the inferred edge carries ONE
    potential impact with the derivation basis. Never conflated."""
    _s, sess, cbdoc = estate79
    doc = assessment.build_assessment(sess, cbdom := cbdoc["id"],
                                      generated_at=TS)
    impacts = doc["dependencies"]["impacts"]
    confirmed = [i for i in impacts if i["impact"] == "confirmed"]
    potential = [i for i in impacts if i["impact"] == "potential"]
    assert len(confirmed) >= 10
    assert len(potential) == 1  # the reference CBOM carries one inferred
    edges = {(r["from"], r["to"]): r for r in cbdoc["relations"]}
    for i in confirmed:
        rel = edges.get((i["exposed_asset_id"], i["impacted_id"])) \
            or edges.get((i["impacted_id"], i["exposed_asset_id"]))
        assert rel is not None and rel["state"] == "confirmed"
        assert i["evidence_ref"] == \
            rel["provenance"]["evidence_ref"]
    for i in potential:
        rel = edges.get((i["exposed_asset_id"], i["impacted_id"])) \
            or edges.get((i["impacted_id"], i["exposed_asset_id"]))
        assert rel is not None and rel["state"] == "inferred"
        assert i["basis"] == rel["basis"]


def test_livrable4_pqc_readiness_symmetrical(estate79):
    _s, sess, cbdoc = estate79
    doc = assessment.build_assessment(sess, cbdom := cbdoc["id"],
                                      generated_at=TS)
    pqc = doc["pqc_readiness"]
    caps = {c["capability"] for c in pqc["capabilities"]}
    cons = {c["constraint"] for c in pqc["constraints"]}
    assert "pqc-asset-present" in caps  # ml-kem observed on the estate
    assert "quantum-safe-families" in caps
    assert "quantum-exposed-estate" in cons
    assert "unclassified-families" in cons
    for c in pqc["capabilities"] + pqc["constraints"]:
        assert c["basis"], "each side carries a basis — neither invented"


def test_livrable5_priorities_computed_and_justified(estate79):
    """Wall #4, positive side — priorities are born computed, the
    justification IS the factor chain, the order is total."""
    _s, sess, cbdom = estate79
    doc = assessment.build_assessment(sess, cbdom["id"], generated_at=TS)
    prs = doc["priorities"]
    assert prs
    assert all(p["decision_status"] == "computed" for p in prs)
    assert all(0 <= p["score"] <= 100 for p in prs)
    pairs = [(-p["score"], p["asset_id"]) for p in prs]
    assert pairs == sorted(pairs), "total order by (score desc, id)"
    by_analysis = {a["asset_id"]: a for a in doc["risk"]["analyses"]}
    for p in prs:
        expected = assessment._score_of(
            by_analysis[p["asset_id"]]["factors"])
        assert p["score"] == expected
        assert p["justification"] == \
            [f["code"] for f in by_analysis[p["asset_id"]]["factors"]]


def test_livrable6_report_five_sections_and_inherited_limits(estate79):
    _s, sess, cbdoc = estate79
    doc = assessment.build_assessment(sess, cbdom := cbdoc["id"],
                                      generated_at=TS)
    rep = doc["report"]
    for section in ("conclusions", "evidence", "limitations",
                    "uncertainties", "recommendations"):
        assert rep[section], "%s is mandatory and non-empty" % section
    # the limitations carry the CBOM blind spots verbatim…
    joined = "\n".join(rep["limitations"])
    for b in cbdoc["blind_spots"][:5]:
        assert b["origin"] in joined
    # …AND the assessor's own method limits (a bounded exposure map,
    # no client environment — the founder's conserved reserve)
    for l in assessment.ASSESSOR_LIMITS:
        assert l["limitation"] in joined
    assert doc["report"]["uncertainties"], \
        "the unknown zone and potential impacts are stated as such"
    assert all(r["status"] == "recommended"
               for r in rep["recommendations"])


# ═══════════════════════════════ the five walls — REFUSALS (the core)
def _rec_doc(estate79):
    _s, sess, cbdoc = estate79
    doc = assessment.build_assessment(sess, cbdoc["id"],
                                      generated_at=TS)
    return _s, sess, doc


def test_wall1_empty_unknown_zone_refused(estate79):
    """Wall #1 — emptying the unknown zone pretends 'non-discovered =
    non-exposed'. REFUSED — by the contract itself first (minItems 1),
    by the record gate second (executable twice, 78 pattern)."""
    _s, sess, doc = _rec_doc(estate79)
    bad = copy.deepcopy(doc)
    bad["exposure"]["unknown_exposure"] = []
    with pytest.raises((assessment.AssessmentError,
                        discovery.DiscoveryError)) as ei:
        assessment.record_assessment(sess, bad)
    assert "unknown" in str(ei.value)


def test_wall1_partial_inheritance_refused(estate79):
    """Wall #1, partial — deleting ONE inherited blind spot still
    shrinks the unknown zone. REFUSED."""
    _s, sess, doc = _rec_doc(estate79)
    bad = copy.deepcopy(doc)
    bad["exposure"]["unknown_exposure"] = \
        bad["exposure"]["unknown_exposure"][:-1]
    bad["quality"]["counts"]["unknown_exposure"] = \
        len(bad["exposure"]["unknown_exposure"])
    with pytest.raises(assessment.AssessmentError) as ei:
        assessment.record_assessment(sess, bad)
    assert "unknown-exposure-inherited" in str(ei.value)


def test_wall2_inferred_promoted_confirmed_refused(estate79):
    """Wall #2 — a potential impact (inferred chain) promoted
    'confirmed' with a FABRICATED evidence_ref. REFUSED."""
    _s, sess, doc = _rec_doc(estate79)
    bad = copy.deepcopy(doc)
    imp = next(i for i in bad["dependencies"]["impacts"]
               if i["impact"] == "potential")
    imp["impact"] = "confirmed"
    imp["evidence_ref"] = "run:fabricated/evidence:ev_fab79"
    imp.pop("basis", None)
    with pytest.raises(assessment.AssessmentError) as ei:
        assessment.record_assessment(sess, bad)
    assert "impacts-inherit-edge-states" in str(ei.value)


def test_wall3_vulnerability_vocabulary_refused(estate79):
    """Wall #3 — a 'vulnerability' field would claim a demonstrated
    exploit. REFUSED — by the contract (additionalProperties) and by
    the vocabulary gate (executable twice)."""
    _s, sess, doc = _rec_doc(estate79)
    bad = copy.deepcopy(doc)
    bad["exposure"]["entries"][0]["vulnerability_score"] = 9.9
    with pytest.raises((assessment.AssessmentError,
                        discovery.DiscoveryError)) as ei:
        assessment.record_assessment(sess, bad)
    assert "vulnerability" in str(ei.value).lower()


def test_wall3_vulnerability_class_value_refused(estate79):
    _s, sess, doc = _rec_doc(estate79)
    bad = copy.deepcopy(doc)
    bad["exposure"]["entries"][0]["exposure_class"] = \
        "vulnerability-critical"
    with pytest.raises((assessment.AssessmentError,
                        discovery.DiscoveryError)):
        assessment.record_assessment(sess, bad)  # contract enum refusal


def test_wall4_computed_directly_validated_refused(estate79):
    """Wall #4 — a priority arriving 'validated' without the human
    passage. REFUSED."""
    _s, sess, doc = _rec_doc(estate79)
    bad = copy.deepcopy(doc)
    bad["priorities"][0]["decision_status"] = "validated"
    with pytest.raises(assessment.AssessmentError) as ei:
        assessment.record_assessment(sess, bad)
    assert "priorities-computed" in str(ei.value)


def test_wall4_human_passage_legal(estate79):
    """Wall #4's LEGAL way — request -> settle BY A HUMAN: the priority
    enters requires-human-validation, then 'validated' — the business
    decision is human, the machine computed it first."""
    _s, sess, doc = _rec_doc(estate79)
    assessment.record_assessment(sess, doc)
    top = doc["priorities"][0]["asset_id"]
    out = assessment.request_human_validation(sess, doc["id"], top,
                                              requested_by="founder")
    pr = next(p for p in out["priorities"] if p["asset_id"] == top)
    assert pr["decision_status"] == "requires-human-validation"
    settled = assessment.settle_decision(sess, doc["id"], top,
                                          validated_by="Vitalcheffe",
                                          decision="validated")
    pr = next(p for p in settled["priorities"] if p["asset_id"] == top)
    assert pr["decision_status"] == "validated"


def test_wall4_assessor_cannot_settle_its_own_decision(estate79):
    """The assessor machine cannot validate its own computation."""
    _s, sess, doc = _rec_doc(estate79)
    assessment.record_assessment(sess, doc)
    top = doc["priorities"][0]["asset_id"]
    assessment.request_human_validation(sess, doc["id"], top,
                                         requested_by="founder")
    with pytest.raises(assessment.AssessmentError) as ei:
        assessment.settle_decision(
            sess, doc["id"], top,
            validated_by=assessment.ASSESSOR_VERSION,
            decision="validated")
    assert "human validator" in str(ei.value)


def test_wall4_settle_requires_the_passage(estate79):
    """A computed priority that never entered the passage cannot be
    settled directly."""
    _s, sess, doc = _rec_doc(estate79)
    assessment.record_assessment(sess, doc)
    top = doc["priorities"][0]["asset_id"]
    with pytest.raises(assessment.AssessmentError):
        assessment.settle_decision(sess, doc["id"], top,
                                   validated_by="Vitalcheffe",
                                   decision="validated")


def test_wall5_migrates_to_present_refused(estate79):
    """Wall #5 — a migrates-to anywhere in the document (the migration
    layer does not exist; a plan is not a performed migration)."""
    _s, sess, doc = _rec_doc(estate79)
    bad = copy.deepcopy(doc)
    bad["report"]["recommendations"][0]["what"] = \
        "migrates-to ml-kem already performed for asset x"
    with pytest.raises(assessment.AssessmentError) as ei:
        assessment.record_assessment(sess, bad)
    assert "recommendations-recommended-only" in str(ei.value)


def test_wall_invented_exposure_entry_refused(estate79):
    """Anti-invention — an exposure entry for an asset the CBOM does
    not contain. REFUSED."""
    _s, sess, doc = _rec_doc(estate79)
    bad = copy.deepcopy(doc)
    fake = copy.deepcopy(bad["exposure"]["entries"][0])
    fake["asset_id"] = "asset:invented9999"
    bad["exposure"]["entries"].append(fake)
    bad["quality"]["counts"]["exposure_entries"] += 1
    with pytest.raises(assessment.AssessmentError) as ei:
        assessment.record_assessment(sess, bad)
    assert "exposure-covers-cbom-assets" in str(ei.value)


def test_wall_wrong_score_refused(estate79):
    """The score is a pure function of the factors — a hand-edited
    score is REFUSED (recomputation mismatch)."""
    _s, sess, doc = _rec_doc(estate79)
    bad = copy.deepcopy(doc)
    bad["priorities"][0]["score"] = 99
    with pytest.raises(assessment.AssessmentError) as ei:
        assessment.record_assessment(sess, bad)
    assert "priorities-computed" in str(ei.value)


# ═══════════════════════════════════════════════ store / round-trip tests
def test_assessment_versioned_and_tenant_isolated(estate79):
    _s, sess, doc = _rec_doc(estate79)
    out = assessment.record_assessment(sess, doc)
    assert out["assessment_id"] == doc["id"]
    assert sess.get("assessment", doc["id"])["id"] == doc["id"]
    store = _s
    store.create_org({"id": "org_rival", "name": "Rival Corp",
                      "kind": "client"})
    rival = store.session("org_rival", actor="pytest-79")
    assert rival.list("assessment") == []
    with pytest.raises(CrossTenantAccess):
        rival.get("assessment", doc["id"])


def test_export_verify_reingest_immutable_roundtrip(estate79):
    """Founder audit axis #4 extended to 79 — export -> verify ->
    re-ingest in a SECOND tenant: same bytes, same sha256, same
    content-addressed evidence id, contract revalidated."""
    _s, sess, doc = _rec_doc(estate79)
    rep = assessment.record_assessment(sess, doc)
    blob = assessment.export_assessment(doc)
    ok, doc2, sha, problems = assessment.verify_exported(blob)
    assert ok, problems
    _s.create_org({"id": "org_archive79", "name": "Archive Corp 79",
                   "kind": "client"})
    arch = _s.session("org_archive79", actor="pytest-79")
    rep2 = assessment.reingest_assessment(arch, blob)
    assert rep["sha256"] == rep2["sha256"]
    assert rep["evidence_id"] == rep2["evidence_id"]
    assert arch.get("assessment", doc["id"]) == doc


def test_verify_exported_refuses_count_lies(estate79):
    _s, sess, doc = _rec_doc(estate79)
    bad = copy.deepcopy(doc)
    bad["quality"]["counts"]["impacts"] = 999
    blob = assessment.export_assessment(bad)
    ok, _d, _sha, problems = assessment.verify_exported(blob)
    assert not ok
    assert any("counts-consistent" in p for p in problems)


def test_record_refuses_missing_cbom(estate79):
    """An assessment over a CBOM that is NOT in the store invents its
    input — REFUSED."""
    _s, sess, doc = _rec_doc(estate79)
    bad = copy.deepcopy(doc)
    bad["cbom_id"] = "cbom_0000000000"
    with pytest.raises(assessment.AssessmentError) as ei:
        assessment.record_assessment(sess, bad)
    assert "invents its input" in str(ei.value)


def test_reproducibility_same_cbom_same_assessment(estate79):
    """Same CBOM, same assessor version -> same document (the run
    identity is the consumed CBOM id, deterministic)."""
    _s, sess, cbdoc = estate79
    d1 = assessment.build_assessment(sess, cbdoc["id"], generated_at=TS)
    d2 = assessment.build_assessment(sess, cbdoc["id"], generated_at=TS)
    assert d1 == d2
