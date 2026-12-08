"""Chantier 78 — Cryptographic Intelligence & CBOM test suites.

Families (BRIEF-78 §2 / §4 / §5):
  contract tests       — cbom-1.0.0 (blind spots REQUIRED, inferred
                         needs a basis, confirmed needs evidence),
                         dependency-1.1.0 + asset-1.2.0 (the two
                         MEASURED root-cause fixes of the same engine
                         vocabulary class), provenance-1.1.0
  normalization tests  — versioned canonical map; unmapped names stay
                         verbatim and are counted, never rewritten
  build tests          — the full estate (engine + 4 chantier 77
                         adapters on the real fixtures) builds a CBOM
                         that validates, with honest states, functions
                         carried from real observations, inherited blind
                         spots, declared dangling references
  quality-gate tests   — invented identities, inferred-as-confirmed,
                         stripped blind spots, count lies: all REFUSED
  store tests          — CBOM records versioned, tenant-isolated,
                         deterministic id
  round-trip tests     — founder axis #4: export -> verify -> re-ingest
                         in a second tenant, hashes immutable
  perimeter tests      — founder axis #1: symlink escape, traversal
                         inside a matching glob, absolute/relative
                         attacks — refused BEFORE reading bytes;
                         benign in-scope symlinks still work
  reproducibility     — founder axis #3: run identity distinct from
                         content; same inputs -> same findings
  FP/FN tests         — founder axis #2: the tricky fixtures assert
                         every comment mention absent and every real
                         usage present, per line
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

from tsf import cbom, discovery, ids, ingest  # noqa: E402
from tsf.adapters import (SourceCodeAdapter, TLSConfigAdapter,  # noqa: E402
                          SSHConfigAdapter, LockfileAdapter)
from tsf.store import Store, CrossTenantAccess  # noqa: E402
from validator import tsfvalidate as v  # noqa: E402

FIX77 = os.path.join(ROOT, "qa", "chantier77", "fixtures")
FIX78 = os.path.join(ROOT, "qa", "chantier78", "fixtures")
DS = "/home/z/my-project/ecosystem/harch-cryptomap/data/lab"
TS = "2026-12-08T23:59:00Z"
ENGINE_COMMIT = "f14563d"


def read(p):
    return open(p, "rb").read()


# ────────────────────────────────────────────────────── the full estate
def _estate(store, org_id="org_labref", eng_id="eng_cbom78", actor="pytest-78"):
    """Engine ingestion (74) + the 4 chantier 77 adapter runs (77) on
    the real fixtures — the discovery state a CBOM is built from."""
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
    # engine path (74), through the 77 run gate
    inv = json.load(open(os.path.join(DS, "inventory.json")))
    reg = json.load(open(os.path.join(DS, "register.json")))
    graph = json.load(open(os.path.join(DS, "graph.json")))
    run_id = ids.new_run_id(eng_id)
    erun = {"id": run_id, "engagement_id": eng_id,
            "source": {"kind": "engine-scan", "version": "v0.2.3",
                       "engine_commit": "af60123"},
            "scope": eng["authorization"]["scope"], "started_at": TS,
            "finished_at": TS, "status": "completed",
            "outputs": [{"kind": "inventory", "evidence_id": "ev_78_inv",
                         "result_sha256": "0" * 64},
                        {"kind": "graph", "evidence_id": "ev_78_graph",
                         "result_sha256": "0" * 64}]}
    discovery.record_run(sess, erun)
    ingest.ingest_inventory(inv, reg, {"run_id": run_id,
                                       "engine_version": "v0.2.3",
                                       "evidence_id": "ev_78_inv",
                                       "acquired_at": TS}, sess)
    ingest.ingest_graph(graph, {"run_id": run_id,
                                "engine_version": "v0.2.3",
                                "evidence_id": "ev_78_graph",
                                "acquired_at": TS}, sess)
    # the 4 adapters (77)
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
    return sess, eng


@pytest.fixture()
def store(tmp_path):
    s = Store(str(tmp_path / "tsf78.db"))
    yield s
    s.close()


@pytest.fixture()
def estate(store):
    return _estate(store)


@pytest.fixture(scope="module")
def shared_estate(tmp_path_factory):
    s = Store(str(tmp_path_factory.mktemp("cbom78") / "shared.db"))
    _estate(s)
    yield s
    s.close()


# ═══════════════════════════════════════════════════════ contract tests
def test_cbom_example_validates():
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "cbom__reference.json"),
                         encoding="utf-8"))
    ok, errs = v.validate(doc, "cbom")
    assert ok, errs


def test_cbom_without_blind_spots_is_invalid():
    """The chantier 77 adapter rule, extended to the intelligence layer:
    a CBOM claiming no blind spot is INVALID."""
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "cbom__reference.json"),
                         encoding="utf-8"))
    doc["blind_spots"] = []
    ok, errs = v.validate(doc, "cbom")
    assert not ok and any("blind_spots" in e for e in errs)


def test_inferred_relation_without_basis_is_invalid():
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "cbom__reference.json"),
                         encoding="utf-8"))
    rel = next(r for r in doc["relations"] if r["state"] == "inferred")
    rel.pop("basis")
    ok, errs = v.validate(doc, "cbom")
    assert not ok


def test_confirmed_relation_without_evidence_is_invalid():
    doc = json.load(open(os.path.join(ROOT, "examples",
                                      "cbom__reference.json"),
                         encoding="utf-8"))
    rel = next(r for r in doc["relations"] if r["state"] == "confirmed")
    rel["provenance"].pop("evidence_ref")
    ok, errs = v.validate(doc, "cbom")
    assert not ok


def test_dependency_v11_closes_measured_enum_gap(estate):
    """Root-cause fix measured at 78 preparation: 2 'issued_by' edges of
    the frozen engine graph failed dependency-1.0.0's enum silently."""
    sess, _ = estate
    deps = sess.list("dependency", limit=500)
    assert len(deps) == 43
    assert sum(1 for d in deps if d["type"] == "issued_by") == 2  # measured
    for d in deps:
        ok, errs = v.validate(d, "dependency-1.1")
        assert ok, "%s: %s" % (d["id"], errs)
    for d in deps:
        if d["type"] == "issued_by":
            ok, _errs = v.validate(d, "dependency")
            assert not ok   # the measured 74/77 defect — closed by v1.1


def test_asset_v12_closes_measured_node_id_gap(estate):
    """Root-cause fix measured at 78 preparation: 21 of the 39 stored
    graph-node assets fail asset-1.1.0's id pattern (sys:*, algo:*, '#')
    silently — v1.2 widens the pattern to the engine vocabulary."""
    sess, _ = estate
    nodes = [a for a in sess.list("asset", limit=500)
             if a.get("location", "").startswith("graph-node://")]
    assert len(nodes) == 39
    bad11 = [a["id"] for a in nodes if not v.validate(a, "asset-1.1")[0]]
    assert len(bad11) == 21      # the measured defect
    for a in nodes:
        ok, errs = v.validate(a, "asset-1.2")
        assert ok, "%s: %s" % (a["id"], errs)


def test_provenance_v11_cbom_derivation():
    """The derivation is a first-class source class — distinct from
    model-generated AND from every discovery source."""
    p = {"source_type": "cbom-derivation", "source_ref": "cbom-builder-1.0.0",
         "method": "import-manifest-name-join-v1", "captured_at": TS}
    ok, errs = v.validate(p, "provenance-1.1")
    assert ok, errs
    ok, _ = v.validate(p, "provenance")
    assert not ok   # v1.0 does not know the class (additive discipline)
    assert v.validate({"source_type": "engine-scan", "source_ref": "x",
                       "method": "y", "captured_at": TS}, "provenance")[0]


# ═══════════════════════════════════════════════════ normalization tests
def test_normalization_canonical_map():
    cases = {
        "md5": ("MD5", "legacy-hash"), "sha2": ("SHA-2", "hash"),
        "rsaencryption": ("RSA", "asymmetric"),
        "id-ecpublickey": ("EC", "asymmetric"),
        "ssh-rsa": ("RSA", "asymmetric"), "ssh-ed25519": ("Ed25519", "asymmetric"),
        "ml-kem": ("ML-KEM", "kem"), "rsa-sha2 (jwt rs256)": ("RS256", "jwt-signature"),
        "hmac-sha2 (jwt hs256)": ("HS256", "jwt-authentication"),
        "3des": ("3DES", "legacy-symmetric"),
    }
    for raw, want in cases.items():
        got = cbom.normalize_algorithm(raw)
        assert (got[0], got[1]) == want, "%r -> %r" % (raw, got)
        assert got[2] is True


def test_normalization_unmapped_verbatim():
    canon, family, mapped = cbom.normalize_algorithm("scram-sha-512-etm")
    assert canon == "scram-sha-512-etm" and family == "unclassified"
    assert mapped is False
    assert cbom.normalize_algorithm(None) == (None, None, True)


# ═══════════════════════════════════════════════════════════ build tests
def test_build_cbom_full_validates(shared_estate):
    sess = shared_estate.session("org_labref", actor="pytest-78")
    doc = cbom.build_cbom(sess, "eng_cbom78", generated_at=TS)
    q = doc["quality"]["counts"]
    # measured composition: 19 inventory assets + 39 graph nodes +
    # adapter assets over the 77 fixtures AND the 78 tricky fixtures
    assert q["assets"] == 87
    assert q["relations"] == 44 and q["relations_by_state"] == {
        "confirmed": 43, "inferred": 1}
    assert q["blind_spots"] >= 25
    assert q["dangling_references"] == 4
    assert q["unmapped_algorithms"] == 0           # full vocabulary mapped
    ok, errs = v.validate(doc, "cbom")
    assert ok, errs
    assert all(c["ok"] for c in doc["quality"]["checks"])
    # sources = 1 engine run + 4 adapter runs, versions carried verbatim
    assert len(doc["sources"]) == 5
    kinds = {s["kind"] for s in doc["sources"]}
    assert kinds == {"engine-scan", "adapter"}
    src = next(s for s in doc["sources"] if s["kind"] == "adapter"
               and s.get("adapter_id") == "adapter-source-code")
    assert src["version"] == "adapter-source-code-1.1.0"
    assert src["fingerprint"] and src["coverage_id"]


def test_build_states_and_functions_honest(shared_estate):
    """States are carried verbatim from the store's observations; every
    function projects a REAL observation (basis id exists)."""
    sess = shared_estate.session("org_labref", actor="pytest-78")
    doc = cbom.build_cbom(sess, "eng_cbom78", generated_at=TS)
    by_id = {a["id"]: a for a in sess.list("asset", limit=100000)}
    for entry in doc["assets"]:
        stored = by_id[entry["id"]]
        real_states = {o["state"] for o in stored.get("observations", [])}
        assert set(entry["validation"]["states"]) == real_states
        real_obs = {o["id"] for o in stored.get("observations", [])}
        for fn in entry["functions"]:
            assert fn["basis"] in real_obs, "invented function on %s" % (
                entry["id"])
        prov = entry["provenance"]
        for rid in prov["source_runs"]:
            assert rid in {s["run_id"] for s in doc["sources"]}
    # the honest classes: detector findings inferred, declared configs
    # (entries with observations only — an asset may honestly exist
    # with ZERO observations: known to exist, nothing else asserted)
    # the honest classes, by PROVENANCE (the engine also emits
    # source-reference assets — engine-confirmed; the adapter's detector
    # findings are the inferred ones):
    inferred = [e for e in doc["assets"]
                if "source-code-analysis" in e["provenance"]["source_types"]]
    declared = [e for e in doc["assets"]
                if e["provenance"]["source_types"] == ["file-scan"]]
    assert inferred and all(e["validation"]["states"] == ["inferred"]
                            for e in inferred)
    assert declared and all(e["validation"]["states"] == ["declared"]
                            for e in declared)


def test_no_library_to_algorithm_relations(shared_estate):
    """Package internals are a declared blind spot: which algorithms a
    dependency uses is NOT known at the lockfile layer — no
    library→algorithm relation is ever derived."""
    sess = shared_estate.session("org_labref", actor="pytest-78")
    doc = cbom.build_cbom(sess, "eng_cbom78", generated_at=TS)
    libs = {e["id"] for e in doc["assets"] if e["kind"] == "library"}
    for r in doc["relations"]:
        assert not (r["from"] in libs and r["to"].startswith("algo:")), r


def test_dangling_references_declared(shared_estate):
    """The nginx cert/key refs and the sshd HostKey refs resolve to no
    discovered asset — declared dangling in quality, never silent."""
    sess = shared_estate.session("org_labref", actor="pytest-78")
    doc = cbom.build_cbom(sess, "eng_cbom78", generated_at=TS)
    dang = doc["quality"]["dangling_references"]
    endpoints = {d["endpoint"] for d in dang}
    assert any(e.endswith(".crt") for e in endpoints)
    assert any(e.endswith(".key") for e in endpoints)
    assert any("/etc/ssh/ssh_host_" in e for e in endpoints)
    assert all(d["declared_by"].startswith("asset:")
               for d in dang)
    assert doc["quality"]["counts"]["dangling_references"] == len(dang)


def test_blind_spots_inherited_from_coverage(shared_estate):
    sess = shared_estate.session("org_labref", actor="pytest-78")
    doc = cbom.build_cbom(sess, "eng_cbom78", generated_at=TS)
    origins = {b["origin"] for b in doc["blind_spots"]}
    assert {"adapter-source-code", "adapter-tls-config",
            "adapter-ssh-config", "adapter-lockfiles"} <= origins
    assert cbom.BUILDER_VERSION in origins
    # every adapter entry comes from a REAL run coverage statement
    runs = {r["id"]: r for r in sess.list("discovery-run",
                                          engagement_id="eng_cbom78")}
    real = set()
    for r in runs.values():
        for d in (r.get("coverage") or {}).get("does_not_see", []):
            real.add((d["limitation"], d["detail"]))
    for b in doc["blind_spots"]:
        if b["origin"] != cbom.BUILDER_VERSION:
            assert (b["limitation"], b["detail"]) in real


def test_engine_edges_carried_verbatim(shared_estate):
    """Carried relations: state as stored (confirmed), evidence at the
    back, engine vocabulary verbatim — incl. the 2 issued_by edges."""
    sess = shared_estate.session("org_labref", actor="pytest-78")
    doc = cbom.build_cbom(sess, "eng_cbom78", generated_at=TS)
    carried = [r for r in doc["relations"]
               if r["provenance"].get("source_type") == "engine-scan"]
    assert len(carried) == 43
    assert sum(1 for r in carried if r["type"] == "issued_by") == 2
    for r in carried:
        assert r["state"] == "confirmed"
        assert "run:" in r["provenance"]["evidence_ref"]
    # the derived relation: inferred, WITH a basis, cbom-derivation source
    derived = [r for r in doc["relations"]
               if r["provenance"].get("source_type") == "cbom-derivation"]
    assert len(derived) == 1
    assert derived[0]["state"] == "inferred" and derived[0]["basis"]
    assert derived[0]["type"] == "depends-on"
    assert derived[0]["provenance"]["confidence"] == 0.6


# ═════════════════════════════════════════════════════ quality gates
def test_record_refuses_invented_asset(estate):
    sess, _ = estate
    doc = cbom.build_cbom(sess, "eng_cbom78", generated_at=TS)
    doc["assets"].append({"id": "asset:invented0001", "kind": "library",
                          "environment": "lab", "functions": [],
                          "validation": {"observations": 0},
                          "provenance": {"source_types": ["file-scan"],
                                         "source_runs": [], "evidence_refs": []}})
    with pytest.raises(cbom.CBOMError, match="identities-exist"):
        cbom.record_cbom(sess, doc)


def test_record_refuses_inferred_as_confirmed(estate):
    """The founding rule, executable: flipping a derived relation to
    confirmed is refused — even with a fabricated evidence_ref (a
    derivation is never confirmed, whatever is attached)."""
    sess, _ = estate
    doc = cbom.build_cbom(sess, "eng_cbom78", generated_at=TS)
    rel = next(r for r in doc["relations"]
               if r["provenance"].get("source_type") == "cbom-derivation")
    rel["state"] = "confirmed"
    rel["provenance"]["evidence_ref"] = "run:fabricated/evidence:ev_fab"
    with pytest.raises(cbom.CBOMError, match="inferred-never-confirmed"):
        cbom.record_cbom(sess, doc)


def test_record_refuses_stripped_blind_spots(estate):
    sess, _ = estate
    doc = cbom.build_cbom(sess, "eng_cbom78", generated_at=TS)
    doc["blind_spots"] = []
    with pytest.raises(discovery.DiscoveryError, match="violates"):
        cbom.record_cbom(sess, doc)


def test_verify_exported_refuses_count_lies(shared_estate):
    """Axis #4, tamper side: a CBOM whose counts no longer match its own
    arrays is refused at verification time."""
    sess = shared_estate.session("org_labref", actor="pytest-78")
    doc = cbom.build_cbom(sess, "eng_cbom78", generated_at=TS)
    blob = cbom.export_cbom(doc)
    bad = json.loads(blob.decode("utf-8"))
    bad["quality"]["counts"]["assets"] += 1
    ok, _doc, _sha, problems = cbom.verify_exported(cbom.export_cbom(bad))
    assert not ok and any("counts-consistent" in p for p in problems)
    # and the untouched bytes verify clean
    ok2, _d, _s, problems2 = cbom.verify_exported(blob)
    assert ok2 and not problems2


# ═════════════════════════════════════════════════════ store tests
def test_cbom_tenant_isolation(estate):
    sess, _ = estate
    doc = cbom.build_cbom(sess, "eng_cbom78", generated_at=TS)
    rep = cbom.record_cbom(sess, doc)
    estate_store = sess.store
    estate_store.create_org({"id": "org_rival", "name": "Rival Corp",
                              "kind": "client"})
    rival = estate_store.session("org_rival", actor="pytest-78")
    assert rival.list("cbom") == []
    with pytest.raises(CrossTenantAccess):
        rival.get("cbom", doc["id"])
    assert doc["id"] not in json.dumps(rival.export())
    assert rep["cbom_id"] == doc["id"]


def test_cbom_versioned_and_deterministic(estate):
    """Same discovery state -> same cbom id; evolution bumps the version
    (history reconstructible), never rewrites."""
    sess, _ = estate
    doc1 = cbom.build_cbom(sess, "eng_cbom78", generated_at=TS)
    rep1 = cbom.record_cbom(sess, doc1)
    doc2 = cbom.build_cbom(sess, "eng_cbom78", generated_at=TS)
    assert doc2["id"] == doc1["id"]          # deterministic identity
    rep2 = cbom.record_cbom(sess, doc2)
    hist = sess.history("cbom", doc1["id"])
    assert [h["version"] for h in hist] == [1, 2]
    assert rep1["evidence_id"] == rep2["evidence_id"]  # idempotent bytes


def test_export_reingest_immutable_roundtrip(estate):
    """Founder axis #4, proof side: export -> verify -> re-ingest in a
    SECOND tenant: same content-addressed evidence id, contract
    revalidates, document survives verbatim."""
    sess, _ = estate
    doc = cbom.build_cbom(sess, "eng_cbom78", generated_at=TS)
    rep = cbom.record_cbom(sess, doc)
    blob = cbom.export_cbom(doc)
    ok, doc2, sha, problems = cbom.verify_exported(blob)
    assert ok and not problems
    assert sha == rep["sha256"]
    estate_store = sess.store
    estate_store.create_org({"id": "org_archive", "name": "Archive",
                             "kind": "client"})
    arch = estate_store.session("org_archive", actor="reingest-78")
    rep2 = cbom.reingest_cbom(arch, blob)
    assert rep2["evidence_id"] == rep["evidence_id"]   # content-addressed
    assert rep2["sha256"] == rep["sha256"]
    assert arch.get("cbom", doc["id"]) == doc          # verbatim survival
    ev = arch.get("evidence", rep2["evidence_id"])
    assert ev["sha256"] == sha


# ═══════════════════════════════ founder axis #1: perimeter hardening
def _eng(scope):
    return {"id": "eng_perim", "authorization": {"scope": scope,
                                                 "granted": True}}


def test_perimeter_refuses_symlink_escape(tmp_path):
    """A symlink INSIDE the granted scope pointing OUTSIDE is refused —
    BEFORE any byte is read (the string gate alone would pass it)."""
    src = tmp_path / "src"
    outside = tmp_path / "outside"
    src.mkdir()
    outside.mkdir()
    (outside / "secret.txt").write_text("sensitive")
    link = src / "alias.py"
    link.symlink_to(outside / "secret.txt")
    from tsf.discovery import DiscoveryError
    with pytest.raises(DiscoveryError, match="symlink/traversal escape"):
        discovery.check_perimeter([str(link)], _eng([str(src) + "/*"]))


def test_perimeter_refuses_traversal_inside_glob(tmp_path):
    """A path whose STRING matches the scope glob ('*' matches slashes)
    but which resolves outside via '..' is refused by the realpath gate."""
    src = tmp_path / "src"
    secret = tmp_path / "secret.txt"
    src.mkdir()
    secret.write_text("sensitive")
    evil = str(src) + "/../../../../secret.txt"
    from tsf.discovery import DiscoveryError
    with pytest.raises(DiscoveryError):
        discovery.check_perimeter([evil], _eng([str(src) + "/*"]))


def test_perimeter_allows_benign_symlink(tmp_path):
    """A symlink inside the scope pointing INSIDE the scope still works —
    hardening must not break the honest path."""
    src = tmp_path / "src"
    src.mkdir()
    (src / "app.py").write_text("x = 1")
    link = src / "alias.py"
    link.symlink_to(src / "app.py")
    assert discovery.check_perimeter([str(link)], _eng([str(src) + "/*"]))


def test_perimeter_absolute_outside_refused():
    from tsf.discovery import DiscoveryError
    with pytest.raises(DiscoveryError, match="outside the authorized"):
        discovery.check_perimeter(
            ["/etc/passwd"], _eng(["qa/chantier77/fixtures/*"]))


def test_perimeter_relative_in_scope_still_passes():
    """No false refusal: the 77-style absolute fixture paths (and their
    repo-relative forms) keep passing the hardened gate."""
    paths = [os.path.join(FIX77, "src", "app.py")]
    eng = _eng(["qa/chantier77/fixtures/src/*"])
    assert discovery.check_perimeter(paths, eng)
    # the same file, addressed by its repo-relative form
    rel = os.path.relpath(paths[0], ROOT)
    assert discovery.check_perimeter([rel], eng)
    # a genuinely relative path outside the scope is refused
    from tsf.discovery import DiscoveryError
    with pytest.raises(DiscoveryError):
        discovery.check_perimeter(["../harch-security/README.md"], eng)


def test_symlink_escape_refused_before_reading(tmp_path, store):
    """The escape fires inside submit_adapter_run BEFORE any byte is
    read — the gate order is executable, not aspirational."""
    src = tmp_path / "src"
    outside = tmp_path / "outside"
    src.mkdir()
    outside.mkdir()
    (outside / "target.py").write_text("import hashlib\n")
    link = src / "alias.py"
    link.symlink_to(outside / "target.py")
    store.create_org({"id": "org_p", "name": "P"})
    sess = store.session("org_p")
    eng = {"id": "eng_p", "org_id": "org_p",
           "client": {"name": "P"}, "offering": "pq-exposure-discovery",
           "status": "discovery",
           "authorization": {"scope": [str(src) + "/*"], "scope_version": 1,
                             "granted": True, "granted_by": "founder",
                             "granted_at": TS}}
    sess.upsert("engagement", eng)
    from tsf.discovery import DiscoveryError
    with pytest.raises(DiscoveryError, match="escape"):
        discovery.submit_adapter_run(SourceCodeAdapter(), [str(link)],
                                     sess, "eng_p", acquired_at=TS)


# ═══════════════════════════ founder axis #3: reproducibility
def test_run_identity_distinct_from_content(estate):
    """Same bytes submitted twice: DISTINCT run ids (identity is not
    the timestamp), SAME content-addressed evidence + result hash."""
    sess, _ = estate
    p = os.path.join(FIX77, "config", "nginx-tls.conf")
    r1 = discovery.submit_adapter_run(TLSConfigAdapter(), [p], sess,
                                       "eng_cbom78", acquired_at=TS)
    r2 = discovery.submit_adapter_run(TLSConfigAdapter(), [p], sess,
                                       "eng_cbom78", acquired_at=TS)
    assert r1["run_id"] != r2["run_id"]
    assert r1["evidence_id"] == r2["evidence_id"]
    assert r1["result_sha256"] == r2["result_sha256"]
    assert r1["fingerprint"] == r2["fingerprint"]


def test_same_inputs_same_findings_deterministic():
    a = SourceCodeAdapter()
    files = {p: read(p) for p in (os.path.join(FIX78, "src", "tricky.py"),
                                  os.path.join(FIX78, "src", "tricky.js"))}
    f1, _ = a.run(dict(files))
    f2, _ = a.run(dict(files))
    assert f1 == f2


# ═══════════════════════════════ founder axis #2: FP/FN fixtures
def _run_78():
    a = SourceCodeAdapter()
    files = {os.path.join(FIX78, "src", "tricky.py"):
             read(os.path.join(FIX78, "src", "tricky.py")),
             os.path.join(FIX78, "src", "tricky.js"):
             read(os.path.join(FIX78, "src", "tricky.js"))}
    findings, report = a.run(files)
    return a, findings, report


def test_fpfn_tricky_python():
    """Every comment mention absent, every real usage present — per
    line, on the python tricky fixture."""
    a, findings, _ = _run_78()
    py = [f for f in findings if f["file"].endswith("tricky.py")]
    at = {(f["line"], f["category"]) for f in py}
    # real usages FOUND (FN control)
    assert (20, "hash") in at and (30, "hash") in at and (42, "mac") in at
    assert (25, "hash-reference") in at       # sha384 reference — the
    # measured FN fixed in adapter 1.1.0
    assert (9, "hash-library") in at          # import hashlib
    assert (14, "cipher-id") in at           # "AES-256-GCM" literal
    assert (15, "legacy-hash-id") in at       # "MD5" — the measured
    # case-FN fixed in adapter 1.1.0
    assert (38, "legacy-hash-id") in at        # "sha1" in a string
    assert (42, "hash-reference") in at       # hashlib.sha512 as arg
    # FP control — nothing on comment/identifier lines
    forbidden = {10, 11, 19, 29, 33, 34, 45}  # comments + bare identifier
    # + non-crypto import
    assert not any(f["line"] in forbidden for f in py)
    # the comment mentions were counted for coverage honesty
    assert a._last_mentions == 6


def test_fpfn_tricky_javascript():
    a, findings, _ = _run_78()
    js = [f for f in findings if f["file"].endswith("tricky.js")]
    at = {(f["line"], f["category"], f["context"]) for f in js}
    # real usages FOUND — including code AFTER a block-comment close
    assert (17, "hash", "code") in at
    assert (17, "hash-id", "config-literal") in at
    assert (31, "signature", "code") in at
    assert (3, "crypto-library", "import") in at
    assert (9, "jwt-alg", "config-literal") in at
    assert (22, "hash-id", "config-literal") in at  # escaped inner string
    # FP control: comments (2, 7, 12), non-crypto require (4), bare
    # property (26) — NOTHING
    assert not any(f["line"] in {2, 7, 12, 4, 26} for f in js)


def test_fpfn_adapter_version_pinned():
    """The detector's results changed in 78 (case-insensitive literals,
    sha384 references) — the version pin changed with them (the
    reproducibility rule)."""
    assert SourceCodeAdapter.VERSION == "adapter-source-code-1.1.0"
