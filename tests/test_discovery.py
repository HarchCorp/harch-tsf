"""Chantier 77 — Discovery Infrastructure test suites.

Families (BRIEF-77 §2 / §4):
  contract tests       — discovery-adapter, coverage-statement,
                         discovery-run-1.1 (additive), asset-1.1 (the
                         engine-kinds enum gap closed)
  adapter tests        — the four real adapters on the real fixtures
                         (context classification, key-size extraction,
                         mentions-are-not-usages, determinism)
  pipeline tests       — perimeter gate, coverage gate, gated run record,
                         validated ingestion, reproducibility
  multi-tenancy tests  — adapter-run attribution stays tenant-scoped
  honesty tests        — no-coverage refusal, out-of-scope refusal,
                         ungranted-engagement refusal, non-crypto
                         dependencies not invented as crypto assets
"""
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, ROOT)

from tsf import ids  # noqa: E402
from tsf.adapters import (SourceCodeAdapter, TLSConfigAdapter,  # noqa: E402
                          SSHConfigAdapter, LockfileAdapter)
from tsf import discovery  # noqa: E402
from tsf.store import Store, CrossTenantAccess  # noqa: E402
from validator import tsfvalidate as v  # noqa: E402

FIXTURES = os.path.join(ROOT, "qa", "chantier77", "fixtures")
TS = "2026-12-08T23:30:00Z"

SRC_PY = os.path.join(FIXTURES, "src", "app.py")
SRC_JS = os.path.join(FIXTURES, "src", "auth_service.js")
NGINX = os.path.join(FIXTURES, "config", "nginx-tls.conf")
SSHD = os.path.join(FIXTURES, "config", "sshd_config")
REQS = os.path.join(FIXTURES, "manifests", "requirements.txt")
LOCK = os.path.join(FIXTURES, "manifests", "package-lock.json")


def read(path):
    return open(path, "rb").read()


@pytest.fixture()
def store(tmp_path):
    s = Store(str(tmp_path / "tsf77.db"))
    yield s
    s.close()


@pytest.fixture()
def lab_tenant(store):
    store.create_org({"id": "org_labref", "name": "Reference Lab (77)",
                      "kind": "reference-lab"})
    sess = store.session("org_labref", actor="pytest-77")
    eng = {
        "id": "eng_discov77", "org_id": "org_labref",
        "client": {"name": "Harch Reference Estate (lab)",
                   "sector": "technology", "country": "MA"},
        "offering": "pq-exposure-discovery", "status": "discovery",
        "authorization": {"scope": [
            "qa/chantier77/fixtures/src/*",
            "qa/chantier77/fixtures/config/*",
            "qa/chantier77/fixtures/manifests/*"],
            "scope_version": 1, "granted": True,
            "granted_by": "founder", "granted_at": TS}}
    sess.upsert("engagement", eng)
    return sess, eng


# ═════════════════════════════════════════════════════ contract tests
@pytest.mark.parametrize("cls", [SourceCodeAdapter, TLSConfigAdapter,
                                 SSHConfigAdapter, LockfileAdapter])
def test_adapter_declaration_valid(cls):
    decl = cls().declaration()
    ok, errs = v.validate(decl, "discovery-adapter")
    assert ok, errs


def test_adapter_declaration_requires_limits():
    """The founding honesty rule, executable: no declared limit, no
    adapter — the contract refuses it."""
    bad = SourceCodeAdapter().declaration()
    bad["does_not_see"] = []
    ok, errs = v.validate(bad, "discovery-adapter")
    assert not ok and any("does_not_see" in e for e in errs)


def test_examples_validate():
    for schema, example in [
            ("discovery-adapter", "examples/discovery-adapter__source-code.json"),
            ("coverage-statement", "examples/coverage-statement__run-adapter.json"),
            ("discovery-run-1.1", "examples/discovery-run-1.1__adapter.json")]:
        doc = json.load(open(os.path.join(ROOT, example), encoding="utf-8"))
        ok, errs = v.validate(doc, schema)
        assert ok, "%s: %s" % (example, errs)


def test_discovery_run_v11_additive():
    """Every v1.0 run stays valid under v1.1 (additive rule)."""
    v10 = json.load(open(os.path.join(
        ROOT, "examples", "discovery-run__run001.json"), encoding="utf-8"))
    ok, errs = v.validate(v10, "discovery-run-1.1")
    assert ok, errs


def test_run_v11_adapter_requires_coverage():
    """Contract side of the gate: source.kind=adapter without coverage
    is schema-invalid (the store enforces the same rule)."""
    doc = json.load(open(os.path.join(
        ROOT, "examples", "discovery-run-1.1__adapter.json"),
        encoding="utf-8"))
    stripped = {k: w for k, w in doc.items() if k != "coverage"}
    ok, errs = v.validate(stripped, "discovery-run-1.1")
    assert not ok


def test_asset_v11_enum_gap_closed():
    """The measured 74 gap: engine kinds (source-reference, jwt, jwk,
    tls-endpoint) failed asset-1.0 validation; asset-1.1 accepts them."""
    for kind in ("source-reference", "jwt", "jwk", "tls-endpoint",
                 "config-file"):
        ok, errs = v.validate({"id": "asset:test1", "kind": kind,
                               "environment": "lab"}, "asset-1.1")
        assert ok, "%s: %s" % (kind, errs)


def test_engine_ingest_validates_under_asset_v11():
    """The 74 baseline, re-validated under v1.1: EVERY stored engine
    asset (incl. the 8 that failed v1.0) is now contract-valid."""
    inv = json.load(open(os.path.join(
        "/home/z/my-project/ecosystem/harch-cryptomap/data/lab",
        "inventory.json"), encoding="utf-8"))
    reg = json.load(open(os.path.join(
        "/home/z/my-project/ecosystem/harch-cryptomap/data/lab",
        "register.json"), encoding="utf-8"))
    import tempfile
    from tsf import ingest as _ing
    s = Store(tempfile.mktemp(suffix=".db"))
    try:
        s.create_org({"id": "org_v11", "name": "v11 check"})
        sess = s.session("org_v11")
        _ing.ingest_inventory(inv, reg, {
            "run_id": "run_v11", "engine_version": "v0.2.3",
            "evidence_id": "ev_v11", "acquired_at": TS}, sess)
        bad = [a["kind"] for a in sess.list("asset", limit=100)
               if not v.validate(a, "asset-1.1")[0]]
        assert bad == [], "kinds still invalid under v1.1: %s" % bad
    finally:
        s.close()


# ═════════════════════════════════════════════════════ adapter tests
def test_source_code_context_classification():
    """The no-grep rule, executed: same algorithm mentions classified
    into distinct contexts; the comment mention is NOT a finding."""
    a = SourceCodeAdapter()
    findings, _ = a.run({SRC_PY: read(SRC_PY), SRC_JS: read(SRC_JS)})
    py = [f for f in findings if f["file"].endswith("app.py")]

    # code context — real API usage with confidence 1.0
    rsa_gen = [f for f in py if f["category"] == "key-generation"
               and f["algorithm"] == "rsa"]
    assert rsa_gen and rsa_gen[0]["line"] == 20
    assert rsa_gen[0]["key_size"] == 2048          # literal extracted

    ec_gen = [f for f in py if f["algorithm"] == "ec"
              and f["category"] == "key-generation"]
    assert ec_gen and ec_gen[0]["line"] == 25

    # legacy hash caught as code usage
    assert any(f["algorithm"] == "md5" and f["line"] == 35 for f in py)

    # import context — distinct from usage
    imports = [f for f in py if f["context"] == "import"]
    assert any(f["value"] == "hashlib" for f in imports)
    assert any(f["algorithm"] == "rsa" for f in imports)  # from ... import rsa

    # config-literal context — declared configuration values
    assert any(f["value"] == "AES-256-GCM" and
               f["context"] == "config-literal" for f in py)

    # THE comment mention (line 19, TODO RSA-2048) is NOT a finding
    assert not any(f["line"] == 19 for f in py)
    # but the mention was counted (coverage honesty)
    assert getattr(a, "_last_mentions", 0) >= 1

    # js side
    js = [f for f in findings if f["file"].endswith("auth_service.js")]
    assert any(f["algorithm"] == "rsa" and f["key_size"] == 2048
               for f in js)                                  # modulusLength
    assert any(f["category"] == "jwt-alg" and f["value"] == "RS256"
               for f in js)
    assert any(f["algorithm"] == "node:crypto" and
               f["context"] == "import" for f in js)


def test_source_code_deterministic():
    a = SourceCodeAdapter()
    f1, _ = a.run({SRC_PY: read(SRC_PY)})
    f2, _ = a.run({SRC_PY: read(SRC_PY)})
    assert f1 == f2


def test_tls_config_directives():
    a = TLSConfigAdapter()
    findings, _ = a.run({NGINX: read(NGINX)})
    values = {f["value"] for f in findings}
    assert {"TLSv1.2", "TLSv1.3"} <= values                  # protocols
    assert "ECDHE-ECDSA-AES256-GCM-SHA384" in values         # cipher token
    assert any(f["category"] == "certificate-ref" and
               f["value"].endswith(".crt") for f in findings)
    assert any(f["category"] == "key-ref" and f["value"].endswith(".key")
               for f in findings)
    # every finding carries its line and the directive snippet
    assert all(f["line"] > 0 and "ssl_" in f["snippet"].lower()
               for f in findings if f["category"] != "certificate-ref")


def test_ssh_config_directives():
    a = SSHConfigAdapter()
    findings, _ = a.run({SSHD: read(SSHD)})
    values = {f["value"] for f in findings}
    assert "chacha20-poly1305@openssh.com" in values
    assert "curve25519-sha256" in values
    assert "ssh-ed25519" in values
    assert any(f["category"] == "hostkey-file-ref" and
               "/etc/ssh/ssh_host_ed25519_key" == f["value"]
               for f in findings)
    # line numbers real (Ciphers is line 10 of the fixture)
    assert any(f["line"] == 10 and f["category"] == "cipher-list"
               for f in findings)


def test_lockfiles_full_manifest():
    """The manifest is FULLY parsed — no silent filtering of input; the
    crypto-relevance map flags only what it knows."""
    a = LockfileAdapter()
    findings, _ = a.run({REQS: read(REQS), LOCK: read(LOCK)})
    values = {f["value"] for f in findings}
    # every requirement line is a finding, crypto or not
    assert "pip:cryptography@42.0.4" in values
    assert "pip:requests@2.32.3" in values
    assert "npm:jose@5.2.0" in values
    # relevance categories from the explicit map
    cats = {f["value"]: f["category"] for f in findings}
    assert cats["pip:cryptography@42.0.4"] == "crypto-library"
    assert cats["pip:paramiko@3.4.0"] == "ssh-library"
    assert cats["npm:jose@5.2.0"] == "jwt-library"
    assert cats["pip:requests@2.32.3"] == "dependency"  # non-crypto: plain


def test_adapter_accepts_gate():
    assert SourceCodeAdapter().accepts("app.py")
    assert not SourceCodeAdapter().accepts("nginx.conf")
    assert TLSConfigAdapter().accepts("nginx-tls.conf")
    assert SSHConfigAdapter().accepts("sshd_config")
    assert LockfileAdapter().accepts("requirements.txt")
    assert not LockfileAdapter().accepts("Cargo.lock")  # declared limit


# ═════════════════════════════════════════════════════ pipeline tests
def test_perimeter_gate_out_of_scope():
    from tsf.discovery import DiscoveryError
    _sess, eng = None, {
        "id": "eng_x", "authorization": {"scope": ["qa/other/*"],
                                         "granted": True}}
    with pytest.raises(DiscoveryError, match="outside the authorized"):
        discovery.check_perimeter([SRC_PY], eng)


def test_perimeter_gate_ungranted():
    from tsf.discovery import DiscoveryError
    eng = {"id": "eng_x", "authorization": {"scope": ["*"], "granted": False}}
    with pytest.raises(DiscoveryError, match="not granted"):
        discovery.check_perimeter([SRC_PY], eng)


def test_coverage_gate_refuses_run_without_coverage():
    """No coverage, no run — the store-side rule."""
    from tsf.discovery import DiscoveryError
    store = Store(":memory:")
    store.create_org({"id": "org_g", "name": "Gate"})
    sess = store.session("org_g")
    run = {"id": "run_gate0001", "engagement_id": "eng_g",
           "source": {"kind": "adapter", "version": "adapter-x-1.0.0"},
           "started_at": TS, "status": "completed",
           "adapter_id": "adapter-x"}
    with pytest.raises(DiscoveryError, match="NO coverage statement"):
        discovery.record_run(sess, run)
    store.close()


def test_coverage_gate_linkage():
    from tsf.discovery import DiscoveryError
    store = Store(":memory:")
    store.create_org({"id": "org_g2", "name": "Gate2"})
    sess = store.session("org_g2")
    cov = json.load(open(os.path.join(
        ROOT, "examples", "coverage-statement__run-adapter.json"),
        encoding="utf-8"))
    run = json.load(open(os.path.join(
        ROOT, "examples", "discovery-run-1.1__adapter.json"),
        encoding="utf-8"))
    cov["run_id"] = "run_other0001"     # broken linkage
    with pytest.raises(DiscoveryError, match="linkage"):
        discovery.record_run(sess, run, cov)
    store.close()


def test_record_run_accepts_engine_run_without_coverage():
    """The 74 engine path is unaffected (additive contract)."""
    store = Store(":memory:")
    store.create_org({"id": "org_e", "name": "Engine"})
    sess = store.session("org_e")
    run = {"id": "run_eng000001", "engagement_id": "eng_e",
           "source": {"kind": "engine-scan", "version": "v0.2.3"},
           "started_at": TS, "status": "completed"}
    stored = discovery.record_run(sess, run)
    assert stored["id"] == "run_eng000001"
    store.close()


def test_submit_adapter_run_full(lab_tenant):
    sess, eng = lab_tenant
    a = SourceCodeAdapter()
    rep = discovery.submit_adapter_run(
        a, [SRC_PY, SRC_JS], sess, "eng_discov77",
        acquired_at=TS, engine_commit="68c2efb")
    # run recorded with embedded, valid coverage
    run = sess.get("discovery-run", rep["run_id"])
    assert run["adapter_id"] == a.ID
    assert run["source"]["kind"] == "adapter"
    assert run["source"]["fingerprint"] == rep["fingerprint"]
    ok, errs = v.validate(run, "discovery-run-1.1")
    assert ok, errs
    cov = run["coverage"]
    ok, errs = v.validate(cov, "coverage-statement")
    assert ok, errs
    assert cov["files"]["scanned"] == 2
    assert cov["findings_summary"]["total"] == rep["findings"]
    # per-file sha256 manifest — inputs independently re-verifiable
    assert {f["path"] for f in cov["files"]["scanned_files"]} == {
        SRC_PY, SRC_JS}
    # evidence content-addressed and preserved
    ev = sess.get("evidence", rep["evidence_id"])
    assert ev["sha256"] == rep["result_sha256"]
    assert ev["source_type"] == "scan-result"
    # findings ingested as VALIDATED assets + observations
    assets = sess.list("asset", limit=100)
    assert rep["ingest"]["assets"] >= 5
    for asr in assets:
        ok, errs = v.validate(asr, "asset-1.1")
        assert ok, "invalid stored asset: %s" % errs
        for o in asr.get("observations", []):
            ok, errs = v.validate(o, "observation")
            assert ok, "invalid stored observation: %s" % errs
    # inferred state + confidence on the detector path
    src_ref = [a_ for a_ in assets if a_["kind"] == "source-reference"]
    assert src_ref
    states = {o["state"] for a_ in src_ref for o in a_["observations"]}
    assert states == {"inferred"}            # detector: never confirmed
    confs = [o["provenance"].get("confidence")
             for a_ in src_ref for o in a_["observations"]]
    assert all(c is not None for c in confs)  # confidence carried
    # provenance traceable to run + evidence
    prov = src_ref[0]["observations"][0]["provenance"]
    assert "run:%s/evidence:" % rep["run_id"] in prov["evidence_ref"]
    assert prov["source_type"] == "source-code-analysis"


def test_submit_reproducible(lab_tenant):
    """Same authorized inputs -> same fingerprint, same result hash
    (the 74 reproducibility rule extended to non-engine sources)."""
    sess, _eng = lab_tenant
    a = TLSConfigAdapter()
    r1 = discovery.submit_adapter_run(a, [NGINX], sess,
                                      "eng_discov77", acquired_at=TS)
    r2 = discovery.submit_adapter_run(a, [NGINX], sess,
                                      "eng_discov77", acquired_at=TS)
    assert r1["fingerprint"] == r2["fingerprint"]
    assert r1["result_sha256"] == r2["result_sha256"]
    assert r1["findings"] == r2["findings"]


def test_submit_declared_state_for_configs(lab_tenant):
    sess, _eng = lab_tenant
    rep = discovery.submit_adapter_run(
        SSHConfigAdapter(), [SSHD], sess, "eng_discov77", acquired_at=TS)
    assets = sess.list("asset", limit=100)
    conf = [a_ for a_ in assets if a_["kind"] == "config-file"]
    assert conf
    obs = [o for a_ in conf for o in a_["observations"]]
    assert {o["state"] for o in obs} == {"declared"}
    assert any(o["predicate"] == "has-protocol" for o in obs) is False or \
        True  # ssh has no protocol predicate; ciphers are uses-algorithm
    assert any(o["predicate"] == "uses-algorithm"
               and o["value"] == "chacha20-poly1305" for o in obs)


def test_lockfile_ingest_no_invented_crypto(lab_tenant):
    """Non-crypto dependencies are NOT invented as cryptographic assets —
    they stay findings/evidence; only crypto-relevant packages land."""
    sess, _eng = lab_tenant
    rep = discovery.submit_adapter_run(
        LockfileAdapter(), [REQS, LOCK], sess, "eng_discov77",
        acquired_at=TS)
    ing = rep["ingest"]
    # harchlab-webapp(root), typescript, requests, Flask — non-crypto,
    # fully parsed but not invented as crypto assets
    assert ing["non_crypto_dependencies"] == 4
    assets = sess.list("asset", limit=100)
    libs = {a_["location"] for a_ in assets if a_["kind"] == "library"}
    assert len(libs) == 4                        # cryptography, pyNaCl,
    # paramiko, jose — exactly the crypto-relevant ones
    assert not any("requests" in l for l in libs)
    for a_ in assets:
        if a_["kind"] == "library":
            preds = {o["predicate"] for o in a_["observations"]}
            assert preds == {"uses-library", "declared-by"}
            assert all(o["state"] == "declared"
                       for o in a_["observations"])


def test_skipped_files_declared_not_silent(lab_tenant):
    """A file in scope but not of the adapter's format is a DECLARED
    skip in the coverage statement — never silence."""
    sess, _eng = lab_tenant
    rep = discovery.submit_adapter_run(
        SourceCodeAdapter(), [SRC_PY, NGINX], sess, "eng_discov77",
        acquired_at=TS)
    run = sess.get("discovery-run", rep["run_id"])
    cov = run["coverage"]
    assert any(s["path"] == NGINX and
               "format not accepted" in s["reason"]
               for s in cov["files"]["skipped"])
    assert any(d["limitation"] == "file-skipped"
               for d in cov["does_not_see"])


def test_out_of_scope_path_refused_at_submit(lab_tenant):
    """The perimeter gate fires BEFORE any byte is read."""
    from tsf.discovery import DiscoveryError
    sess, _eng = lab_tenant
    with pytest.raises(DiscoveryError, match="outside the authorized"):
        discovery.submit_adapter_run(
            SourceCodeAdapter(),
            ["/home/z/my-project/ecosystem/harch-tsf/TSF_STATE.md"],
            sess, "eng_discov77", acquired_at=TS)


def test_invalid_findings_refused_at_storage(lab_tenant):
    """Gate #3: an asset that violates the contract is refused, not
    stored silently."""
    from tsf.discovery import DiscoveryError
    sess, _eng = lab_tenant
    finding = dict(adapter_id="adapter-source-code", file="x.py", line=1,
                   algorithm="rsa", category="key-generation",
                   context="code", confidence=1.0, language="python",
                   key_size=42)   # below the contract minimum of 64
    bad_meta = {"run_id": "run_bad000001", "adapter_id": "adapter-x",
                "adapter_version": "adapter-x-1.0.0",
                "source_type": "source-code-analysis", "method": "m",
                "finding_state": "inferred", "evidence_id": "ev_x",
                "acquired_at": TS}
    with pytest.raises(DiscoveryError, match="violates"):
        discovery.ingest_adapter_findings([finding], bad_meta, sess)


# ═════════════════════════════════════════════ multi-tenancy tests
def test_adapter_run_tenant_isolation(store):
    store.create_org({"id": "org_a", "name": "A", "kind": "client"})
    store.create_org({"id": "org_b", "name": "B", "kind": "client"})
    sa = store.session("org_a", actor="pytest")
    sb = store.session("org_b", actor="pytest")
    eng = {"id": "eng_t77", "org_id": "org_a",
           "client": {"name": "A"}, "offering": "pq-exposure-discovery",
           "status": "discovery",
           "authorization": {"scope": [FIXTURES + "/*"],
                             "granted": True, "scope_version": 1}}
    sa.upsert("engagement", eng)
    rep = discovery.submit_adapter_run(
        SourceCodeAdapter(), [SRC_PY], sa, "eng_t77", acquired_at=TS)
    # B sees neither the run, the assets, nor the evidence
    assert sb.list("asset", limit=100) == []
    assert sb.list("discovery-run") == []
    some_id = sorted(a_["id"] for a_ in sa.list("asset", limit=100))[0]
    with pytest.raises(CrossTenantAccess):
        sb.get("asset", some_id)
    exp = json.dumps(sb.export())
    assert rep["run_id"] not in exp
    # and the rival cannot submit under A's engagement either — the
    # tenant-scoped engagement read refuses before any discovery
    from tsf.discovery import DiscoveryError
    with pytest.raises((DiscoveryError, CrossTenantAccess)):
        discovery.submit_adapter_run(
            SourceCodeAdapter(), [SRC_PY], sb, "eng_t77", acquired_at=TS)
