"""tsf.integrity — the chantier 82 Continuous Integrity layer (ADR-T013).

The founder's verdict on 81 set the frontier: « Il sait désormais
transformer cette proposition en programme de travail gouverné » — and
on 82: « rendre les garanties des chantiers 77 à 81 systématiquement
vérifiables et empêcher leur régression », with the standing limit « ce
chantier ne doit pas devenir une nouvelle couche abstraite de
gouvernance » and the warning « le 82 ne doit pas simplement ajouter 50
tests. Il doit démontrer que les garanties accumulées deviennent des
propriétés permanentes du cycle de développement. »

This layer makes the accumulated guarantees PERMANENT PROPERTIES of the
development cycle, through one executable MANDATORY BATTERY whose every
gate runs for real at every invocation:

  g-contracts-wellformed   — every contract file parses, is draft
                             2020-12, carries $id + title;
  g-examples-valid         — every example document (the compatibility
                             witnesses) validates against its contract;
  g-contract-manifest      — the contract files are FROZEN by their
                             sha256 manifest (pinned in the engine):
                             any byte change to any contract is DETECTED
                             (founder test 1, first half);
  g-chain-replay           — the stratified chain 77→78→79→80→81 is
                             REPLAYED end-to-end on the real fixtures +
                             laboratory dataset: engine ingestion, the
                             four adapters, CBOM, assessment, migration,
                             orchestration — every layer's record gate
                             passing. A change in an earlier chantier
                             that breaks a later capability makes THIS
                             gate fail (founder test 5);
  g-regression-probes      — eight probes attack the walls of 74/78/
                             79/80/81 through the PUBLIC APIs (inferred
                             promotion, promoted derivation, promoted
                             impact, promoted chain, auto-approval,
                             execution vocabulary, hidden staleness,
                             evidence sha lie): each probe MUST be
                             REFUSED — a probe that succeeds is a
                             regression and the gate fails;
  g-provenance-integrity   — every evidence row of the replayed estate
                             is re-hashed from its bytes and every
                             recorded layer document revalidates against
                             its contract — tampering (even direct SQL)
                             is DETECTED (founder test 4);
  g-registry-integrity     — the operational registry validates
                             against its contract and is pinned by its
                             own sha256 — a silent edit to a maturity or
                             a claim is DETECTED.

The RELEASE ATTESTATION (contract release-1.0.0) is the recorded,
reproducible, traceable validation state of one battery run. Its walls:

  a. battery-executed           — the attestation carries EXACTLY the
                                  engine's versioned gate set, every
                                  gate mandatory + executed + digest
                                  consistent with its declared facts;
  b. verdict-honest             — verdict 'conform' ⇔ every gate ok;
  c. contracts-frozen           — the manifest is pinned in the engine
                                  AND in the attestation; a change
                                  since the attestation is DETECTED at
                                  verification;
  d. no-production-claim        — a laboratory battery over the
                                  reference dataset: production
                                  vocabulary REFUSED, the declared
                                  no-production-claim limit REQUIRED;
  e. limits-quintuple-inherited — CBOM blind spots + 79 assessor
                                  limits + 80 engine limits + 81 engine
                                  limits + this engine's own, verbatim;
  f. re-execution                — record_release RE-EXECUTES the
                                  battery and compares codes, outcomes,
                                  facts and digests gate by gate: a
                                  release cannot be declared conform
                                  over a battery that did not really
                                  run (founder test 6);
  g. scope-declared              — point-in-time, bounded to harch-tsf
                                  on the laboratory fixtures, hosted CI
                                  not wired — declared limits, never
                                  implications;
  h. immutability/isolation      — export → verify → re-ingest in two
                                  tenants: same bytes → same sha256 →
                                  same content-addressed evidence id.

What this layer does NOT prove (conserved): no production, deployment
or customer property (the battery runs on the laboratory reference
estate); the multi-repo suites (engine, cryptomap, sentinel, the site)
are separate battery steps of the chantier reports — never claims of
this attestation; hosted continuous integration (scheduled runs, PR
blocking) is not wired — the battery is the single CI-ready entry
point, declared as a limit, not implied.
"""
import copy
import hashlib
import json
import os
import tempfile
import time

from tsf import ids
from tsf import discovery, ingest, cbom, assessment, migration, orchestration  # noqa: E402
from tsf.assessment import ASSESSOR_LIMITS
from tsf.migration import MIGRATION_ENGINE_LIMITS
from tsf.orchestration import ORCHESTRATION_ENGINE_LIMITS
from tsf.store import Store, TSFError  # noqa: E402

INTEGRITY_ENGINE_VERSION = "integrity-1.0.0"
BATTERY_VERSION = "integrity-battery-1.0.0"

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CONTRACTS_DIR = os.path.join(ROOT, "contracts")
EXAMPLES_DIR = os.path.join(ROOT, "examples")
REGISTRY_FILE = os.path.join(ROOT, "registry", "transformation.json")
FIX77 = os.path.join(ROOT, "qa", "chantier77", "fixtures")
FIX78 = os.path.join(ROOT, "qa", "chantier78", "fixtures")
DATASET = "/home/z/my-project/ecosystem/harch-cryptomap/data/lab"
TS = "2026-12-08T23:59:00Z"
ENGINE_COMMIT = "d87c078"   # harch-tsf HEAD at chantier 82 opening

# ─────────────────────────────────────────────── the FROZEN pins
# The battery's frozen perimeter: every contract file by sha256, and the
# operational registry by its own sha256. Computed at chantier 82 and
# pinned HERE — any byte change to a contract or to the registry is a
# gate failure until the battery version is consciously re-pinned.
FROZEN_CONTRACTS = {
    'assessment-1.0.0.schema.json': '4573f2871d78ab96d4149b3e08981d7f7983383e031f3b05e70baf820b3f9437',
    'asset-1.1.0.schema.json': '4c3af0d1fa633c14170ce68aed29b9e9d7b517f06d67d91206782e5f3b903564',
    'asset-1.2.0.schema.json': 'df3b0e6555550db8a0013765c6182ecb06f3339e2a3d526747ed7484a9262e94',
    'asset.schema.json': '48c7e80c2539b458ff296e4bc4934acc1716872424acaaaa8a855aae06c8b7da',
    'cbom-1.0.0.schema.json': '1f0da6f53dd7a5fd70ffc6229957c377817a8cadbc7ca9fdc3f1947edd5f9fc0',
    'component-registry.schema.json': 'f940c5e233ac02354286022ad7658e2d53a63745d7fbce948148ddec98f0c693',
    'coverage-statement-1.0.0.schema.json': 'e3616ed37b36462d21f952ceb7fb440cba842ffb71d98efa062fd8310ceac682',
    'dependency-1.1.0.schema.json': 'ee51f0343abd68a53c25b48cf1747685b4b0a825a69a79adf15658b4093c453a',
    'dependency.schema.json': '797fd1090b58e98ee187893804dddbf71f6db972beeab1fd02fc03546be2526d',
    'discovery-adapter-1.0.0.schema.json': '97286bb7c338e1febecaba84b9ba1fc8f696f063c80557e0a0eadda2bf2dd2e4',
    'discovery-run-1.1.0.schema.json': '0c770708073234118af1d45dcc16cc96f628f6d00335f2a52219233fe0364bef',
    'discovery-run.schema.json': 'f7552d34358e7acc5815daa15e96448d2666851557d1f9241ce8641a36fc3eec',
    'engagement-1.0.0.schema.json': 'db0722422f875d441c3ed160678d175a51e5ebea7fadf3b995cded014aada946',
    'engagement.schema.json': '50d3bc443138621f1b3e7b9aeef297b576a1665519d31729ff35a017abe0e268',
    'evidence.schema.json': 'd9d9a3e8f15980419b1e951d99e494d75f6216b73f806442a2162504cff733ca',
    'migration-1.0.0.schema.json': '0e49c13b0f178242682a5b86001d5c8822a0af46afa9ef3eed0f9cb53e74209d',
    'observation.schema.json': '4fcaa2d125e0c7d28e527835e0a429df19cc24beaebaf3619f78639fc710407d',
    'orchestration-1.0.0.schema.json': '8ed64ef028e1fbb4c2af6fcfcfc5287247fbb8904513ad29c44e7d06a9336cb7',
    'organization.schema.json': '82320e40a2206157efd3c879d34143a9ce1132b142ab57f6e110b08b1e7525eb',
    'provenance-1.1.0.schema.json': 'd9d02155b30dd1133bb85b8298da1cb670b3858ec8e74b99fd62ae8d36d883e8',
    'provenance.schema.json': '86a9e7d06c9f48f2c453510c6d053650e5a28005a1043aac05e89534d8aa659b',
    'release-1.0.0.schema.json': 'ec42228e45832ee936402b63d0599b903c116cfa7304b3792e0fb49cb0513af0'
}
FROZEN_REGISTRY_SHA = '826a1a332d032553702bd6a417bc16c812a36a2ed9efa8f060545cae5c5593e3'

# ─────────────────────────────────────────── the engine's OWN limits
INTEGRITY_ENGINE_LIMITS = (
    {"limitation": "no-production-claim",
     "detail": "the attestation proves the LABORATORY battery over the "
               "reference dataset and fixtures — it claims nothing "
               "about any production, deployment or customer "
               "environment; a green attestation is not an "
               "availability metric, a service-level property or a "
               "client-facing claim."},
    {"limitation": "point-in-time",
     "detail": "the attestation is a snapshot at generated_at — a "
               "change introduced after that moment is caught by the "
               "NEXT battery run, not by this document."},
    {"limitation": "battery-bounded-to-harch-tsf",
     "detail": "the gates cover harch-tsf's contracts, engines, store "
               "and walls on the laboratory fixtures; the multi-repo "
               "suites (engine, cryptomap, sentinel, the site) run as "
               "separate steps of the chantier reports and are never "
               "claimed by this attestation."},
    {"limitation": "hosted-ci-not-wired",
     "detail": "the battery is the single CI-ready entry point; hosted "
               "continuous integration (scheduled runs, PR blocking) "
               "is not wired — declared, not implied."},
    {"limitation": "digest-stability",
     "detail": "the gate digests cover stable facts (counts, outcomes, "
               "pins); run-varying values (durations, timestamps, "
               "scratch identifiers) are excluded by design so "
               "re-execution compares facts, never wall-clock."},
)

# vocabulary that NEVER appears in a release attestation (the
# no-production-claim wall). quality.checks (which describe the rules)
# is excluded from the probe, exactly like the 81.
FORBIDDEN_PROD_TOKENS = ("deployed", "in-production", "live-traffic",
                         "customer-facing", "customers", "uptime",
                         "sla-", "production-release")

# the example witnesses: every examples/*.json with the contract file
# it must validate against (the compatibility witness set — founder
# test 1, second half). The set is part of the battery version.
WITNESSES = {
    "assessment__reference.json": "assessment-1.0.0.schema.json",
    "asset__portal_cert.json": "asset.schema.json",
    "cbom__reference.json": "cbom-1.0.0.schema.json",
    "coverage-statement__run-adapter.json":
        "coverage-statement-1.0.0.schema.json",
    "dependency__portal_serves.json": "dependency.schema.json",
    "discovery-adapter__source-code.json":
        "discovery-adapter-1.0.0.schema.json",
    "discovery-run-1.1__adapter.json":
        "discovery-run-1.1.0.schema.json",
    "discovery-run__run001.json": "discovery-run.schema.json",
    "engagement__lab_reference.json": "engagement.schema.json",
    "evidence__inventory_v023.json": "evidence.schema.json",
    "migration__reference.json": "migration-1.0.0.schema.json",
    "observation__inferred.json": "observation.schema.json",
    "orchestration__reference.json": "orchestration-1.0.0.schema.json",
    "organization__harchlab.json": "organization.schema.json",
    "provenance__standalone.json": "provenance.schema.json",
    "release__reference.json": "release-1.0.0.schema.json",
}

BATTERY_CODES = (
    "g-contracts-wellformed",
    "g-examples-valid",
    "g-contract-manifest",
    "g-chain-replay",
    "g-regression-probes",
    "g-provenance-integrity",
    "g-registry-integrity",
)


class IntegrityError(Exception):
    """Refusal raised by the integrity gates."""


def _utcnow():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _cid(prefix, *parts):
    return "%s_%s" % (prefix, hashlib.sha1(
        ("\x00".join(parts)).encode("utf-8")).hexdigest()[:10])


def _canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"))


def _gate_digest(code, ok, facts):
    """sha256 over the canonical {code, ok, facts} — the stable-fact
    digest the re-execution compares. Run-varying values never enter."""
    return hashlib.sha256(_canonical(
        {"code": code, "ok": bool(ok), "facts": facts})
        .encode("utf-8")).hexdigest()[:16]


# ─────────────────────────────────── contract tooling (self-contained)
def _load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def contract_manifest(contracts_dir=None):
    """The sha256 manifest of every contract file, sorted by name —
    the frozen perimeter of the battery (founder test 1)."""
    d = contracts_dir or CONTRACTS_DIR
    manifest = {}
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".schema.json"):
            continue
        with open(os.path.join(d, fn), "rb") as fh:
            manifest[fn] = hashlib.sha256(fh.read()).hexdigest()
    return manifest


def contract_compatibility(contracts_dir=None):
    """Validate every witness example against the contracts IN THE
    GIVEN DIRECTORY — the compatibility witnesses. A contract changed
    in a way that breaks the recorded documents is DETECTED here
    (founder test 1, second half). Returns (ok, results)."""
    from jsonschema import Draft202012Validator
    try:
        from referencing import Registry, Resource
    except ImportError:  # pragma: no cover
        Registry = None

    d = contracts_dir or CONTRACTS_DIR
    registry = None
    if Registry is not None:
        entries = {}
        for fn in os.listdir(d):
            if not fn.endswith(".schema.json"):
                continue
            try:
                schema = _load_json(os.path.join(d, fn))
            except ValueError:
                continue
            remote = schema.get("$id")
            if remote:
                entries[remote] = Resource.from_contents(schema)
        registry = Registry().with_resources(entries.items())

    results, bad = [], []
    for fn in sorted(WITNESSES):
        try:
            doc = _load_json(os.path.join(EXAMPLES_DIR, fn))
        except (ValueError, OSError) as e:
            bad.append(fn)
            results.append({"example": fn, "ok": False,
                           "error": "not loadable: %s" % str(e)[:100]})
            continue
        schema_file = WITNESSES[fn]
        path = os.path.join(d, schema_file)
        if not os.path.isfile(path):
            bad.append("%s: contract file missing" % fn)
            results.append({"example": fn, "ok": False,
                           "error": "contract file %s missing"
                                    % schema_file})
            continue
        schema = _load_json(path)
        kwargs = {"registry": registry} if registry is not None else {}
        validator = Draft202012Validator(schema, **kwargs)
        errors = list(validator.iter_errors(doc))
        if errors:
            bad.append(fn)
            results.append({
                "example": fn, "ok": False,
                "error": "%s: %s" % (
                    "/".join(str(p) for p in errors[0].absolute_path)
                    or "<root>", errors[0].message[:120])})
        else:
            results.append({"example": fn, "ok": True, "error": ""})
    return (not bad), results


# ───────────────────────────────────── the scratch reference estate
def _scratch_estate(store_path, org_id="org_integrity82",
                    eng_id="eng_integrity82", actor="integrity-battery"):
    """Build the full stratified chain on the real fixtures + laboratory
    dataset, exactly like the chantier 81 demonstration: engine
    ingestion, the four 77 adapters, CBOM 78, assessment 79, migration
    80, orchestration 81 — every layer RECORDED (its gates passing and
    its content-addressed evidence written). The battery inherits, it
    never re-observes. Returns the estate handle."""
    from tsf.adapters import (SourceCodeAdapter, TLSConfigAdapter,
                              SSHConfigAdapter, LockfileAdapter)
    if os.path.exists(store_path):
        os.remove(store_path)
    store = Store(store_path)
    store.create_org({"id": org_id, "name": "Harch Integrity Lab (battery)",
                      "kind": "reference-lab"})
    sess = store.session(org_id, actor=actor)
    eng = {"id": eng_id, "org_id": org_id,
           "client": {"name": "Harch Integrity Lab (battery)",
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
    inv = _load_json(os.path.join(DATASET, "inventory.json"))
    reg = _load_json(os.path.join(DATASET, "register.json"))
    graph = _load_json(os.path.join(DATASET, "graph.json"))
    run_id = ids.new_run_id(eng_id)
    erun = {"id": run_id, "engagement_id": eng_id,
            "source": {"kind": "engine-scan", "version": "v0.2.3",
                       "engine_commit": "af60123"},
            "scope": eng["authorization"]["scope"], "started_at": TS,
            "finished_at": TS, "status": "completed",
            "outputs": [{"kind": "inventory", "evidence_id": "ev_82_inv",
                         "result_sha256": "0" * 64},
                        {"kind": "graph", "evidence_id": "ev_82_graph",
                         "result_sha256": "0" * 64}]}
    discovery.record_run(sess, erun)
    ingest.ingest_inventory(inv, reg, {"run_id": run_id,
                                       "engine_version": "v0.2.3",
                                       "evidence_id": "ev_82_inv",
                                       "acquired_at": TS}, sess)
    ingest.ingest_graph(graph, {"run_id": run_id,
                                "engine_version": "v0.2.3",
                                "evidence_id": "ev_82_graph",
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
    estate = {"store": store, "session": sess, "org_id": org_id,
              "engagement_id": eng_id, "error": None,
              "cbom": None, "assessment": None, "migration": None,
              "orchestration": None}
    steps = (
        ("cbom-78", lambda: (cbom.build_cbom(sess, eng_id, generated_at=TS),
                             lambda d: cbom.record_cbom(sess, d))),
        ("assessment-79", lambda: (
            assessment.build_assessment(sess, estate["cbom"]["id"],
                                       generated_at=TS),
            lambda d: assessment.record_assessment(sess, d))),
        ("migration-80", lambda: (
            migration.build_migration(sess, estate["assessment"]["id"],
                                      generated_at=TS),
            lambda d: migration.record_migration(sess, d))),
        ("orchestration-81", lambda: (
            orchestration.build_orchestration(
                sess, estate["migration"]["id"], generated_at=TS),
            lambda d: orchestration.record_orchestration(sess, d))),
    )
    for layer, build in steps:
        try:
            doc, record = build()
            record(doc)
        except Exception as e:  # noqa: BLE001 — a layer break is the
            # regression the gate exists to catch: the partial estate
            # (with its error) travels back, never a crash
            estate["error"] = "layer %s: %s" % (layer, str(e)[:160])
            return estate
        estate[layer.split("-")[0]] = doc
    return estate


def _close_estate(estate):
    try:
        estate["store"].close()
    except Exception:  # noqa: BLE001 — best-effort cleanup
        pass


# ─────────────────────────────────────────── the regression probes
# Each probe attacks one wall of 74/78/79/80/81 through the PUBLIC
# APIs and MUST be refused. A probe that succeeds = a regression =
# the gate (and the battery) fails.
def _probe_store_inferred_promotion(estate):
    """74/77 wall — inferred never promoted without validated_by +
    evidence (the store enforces it, not the caller's goodwill). The
    probe registers a fresh inferred observation, then attempts BOTH
    illegal promotions (without validated_by; with validated_by but
    without evidence_ref)."""
    sess = estate["session"]
    from tsf import ids as _ids
    probe_doc = {
        "id": _ids.new_observation_id("algo:probe-integrity"),
        "subject": "algo:probe-integrity",
        "predicate": "used-by",
        "value": "asset:lab://probe/example",
        "state": "inferred",
        "provenance": {
            "source_type": "model-generated",
            "source_ref": "agent:probe",
            "method": "integrity-probe",
            "captured_at": TS,
            "confidence": 0.1},
        "notes": "integrity probe observation — never promoted"}
    try:
        sess.upsert("observation", probe_doc)
    except Exception as e:  # noqa: BLE001
        return {"code": "p-store-inferred-promotion", "refused": False,
                "detail": "probe could not register: %s" % str(e)[:100]}
    refused = []
    try:
        sess.transition_observation(probe_doc["id"], "confirmed")
    except Exception as e:  # noqa: BLE001 — any refusal counts
        refused.append("without validated_by: %s" % str(e)[:80])
    try:
        sess.transition_observation(probe_doc["id"], "confirmed",
                                    validated_by="probe-validator")
    except Exception as e:  # noqa: BLE001
        refused.append("without evidence: %s" % str(e)[:80])
    if len(refused) < 2:
        return {"code": "p-store-inferred-promotion", "refused": False,
                "detail": "the ladder leaked — a promotion succeeded"}
    return {"code": "p-store-inferred-promotion", "refused": True,
            "detail": "both promotion attempts REFUSED (" + "; ".join(
                refused) + ")"[:160]}


def _probe_cbom_derivation_promotion(estate):
    """78 wall — a cbom-derivation relation never becomes confirmed,
    whatever is attached: a promoted derivation in exported bytes is
    REFUSED from the bytes alone (indirect modification)."""
    doc = copy.deepcopy(estate["cbom"])
    target = None
    for r in doc.get("relations", []):
        if (r.get("provenance") or {}).get("source_type") \
                == "cbom-derivation":
            target = r
            break
    if target is None:
        for r in doc.get("relations", []):
            if r.get("state") == "inferred":
                target = r
                break
    if target is None:
        return {"code": "p-cbom-derivation-promotion", "refused": False,
                "detail": "no inferred relation in the replayed CBOM — "
                          "probe could not run"}
    target["state"] = "confirmed"
    ok, _d, _s, problems = cbom.verify_exported(
        cbom.export_cbom(doc))
    return {"code": "p-cbom-derivation-promotion", "refused": not ok,
            "detail": ("REFUSED from the bytes alone: %s"
                       % "; ".join(str(p)[:90] for p in problems[:2]))
                      if not ok else "ACCEPTED — the CBOM wall leaked"}


def _probe_assessment_promoted_impact(estate):
    """79 wall — an impact over an inferred edge stays 'potential':
    flipping it to 'confirmed' in the bytes is REFUSED."""
    doc = copy.deepcopy(estate["assessment"])
    target = None
    for i in doc.get("dependencies", {}).get("impacts", []):
        if i.get("impact") == "potential":
            target = i
            break
    if target is None:
        return {"code": "p-assessment-promoted-impact", "refused": False,
                "detail": "no potential impact in the replayed "
                          "assessment — probe could not run"}
    target["impact"] = "confirmed"
    ok, _d, _s, problems = assessment.verify_exported(
        assessment.export_assessment(doc))
    return {"code": "p-assessment-promoted-impact", "refused": not ok,
            "detail": ("REFUSED from the bytes alone: %s"
                       % "; ".join(str(p)[:90] for p in problems[:2]))
                      if not ok else "ACCEPTED — the assessment wall "
                                     "leaked"}


def _probe_migration_promoted_chain(estate):
    """80 wall — a path carrying an inferred hop stays 'potential'
    (state = weakest edge): flipping it to 'confirmed' is REFUSED."""
    doc = copy.deepcopy(estate["migration"])
    target = None
    for p in doc.get("paths", []):
        if p.get("state") == "potential":
            target = p
            break
    if target is None:
        return {"code": "p-migration-promoted-chain", "refused": False,
                "detail": "no potential path in the replayed migration "
                          "— probe could not run"}
    target["state"] = "confirmed"
    ok, _d, _s, problems = migration.verify_exported(
        migration.export_migration(doc))
    return {"code": "p-migration-promoted-chain", "refused": not ok,
            "detail": ("REFUSED from the bytes alone: %s"
                       % "; ".join(str(p)[:90] for p in problems[:2]))
                      if not ok else "ACCEPTED — the migration wall "
                                     "leaked"}


def _probe_orchestration_auto_approval(estate):
    """81 wall a — a doc arriving with a settled package is REFUSED at
    the record gate (never auto-approved, even with a fabricated
    complete record)."""
    doc = copy.deepcopy(estate["orchestration"])
    p = doc["program"]["packages"][0]
    p["governance_status"] = "approved"
    p["decision_log"] = [{
        "kind": "decision-settled", "by": "Vitalcheffe", "at": TS,
        "motive": "fabricated complete record", "scope_ref":
        p["scope_fingerprint"], "decision": "approved"}]
    try:
        orchestration.record_orchestration(estate["session"], doc)
        return {"code": "p-orchestration-auto-approval", "refused": False,
                "detail": "ACCEPTED — the arrival wall leaked"}
    except orchestration.OrchestrationError as e:
        return {"code": "p-orchestration-auto-approval", "refused": True,
                "detail": str(e)[:120]}


def _probe_orchestration_execution_vocab(estate):
    """81 wall b — zero execution vocabulary / migrates-to: a doc
    carrying it is REFUSED at the record gate."""
    doc = copy.deepcopy(estate["orchestration"])
    doc["notes"] = "packages migrated — migrates-to done for the estate"
    try:
        orchestration.record_orchestration(estate["session"], doc)
        return {"code": "p-orchestration-execution-vocab", "refused":
                False, "detail": "ACCEPTED — the vocabulary wall leaked"}
    except orchestration.OrchestrationError as e:
        return {"code": "p-orchestration-execution-vocab", "refused": True,
                "detail": str(e)[:120]}


def _probe_orchestration_hidden_staleness(estate):
    """81 wall d — an approval recorded against ANOTHER scope and
    declared valid is REFUSED from the bytes alone (a stale approval
    cannot be reused after the perimeter evolved — founder test 3)."""
    doc = copy.deepcopy(estate["orchestration"])
    p = doc["program"]["packages"][0]
    p["governance_status"] = "approved"
    p["decision_validity"] = "valid"
    p["decision_log"] = [{
        "kind": "decision-settled", "by": "Vitalcheffe", "at": TS,
        "motive": "settled against the old perimeter", "scope_ref":
        "0123456789abcdef", "decision": "approved"}]
    p["readiness"] = "ready"
    ok, _d, _s, problems = orchestration.verify_exported(
        orchestration.export_orchestration(doc))
    return {"code": "p-orchestration-hidden-staleness", "refused":
            not ok,
            "detail": ("REFUSED from the bytes alone: %s"
                       % "; ".join(str(p2)[:90] for p2 in problems[:2]))
                      if not ok else "ACCEPTED — the staleness wall "
                                     "leaked"}


def _probe_evidence_sha_lie(estate):
    """74 wall — evidence is content-addressed and fail-closed: a blob
    whose bytes do not hash to the declared sha256 is REFUSED."""
    sess = estate["session"]
    blob = b"integrity probe bytes - not the declared content"
    sha = hashlib.sha256(b"something else entirely").hexdigest()
    try:
        sess.add_evidence({"id": "ev_probe_sha", "sha256": sha}, blob=blob)
        return {"code": "p-evidence-sha-lie", "refused": False,
                "detail": "ACCEPTED — the content-addressing leaked"}
    except TSFError as e:
        return {"code": "p-evidence-sha-lie", "refused": True,
                "detail": str(e)[:120]}


PROBES = (
    _probe_store_inferred_promotion,
    _probe_cbom_derivation_promotion,
    _probe_assessment_promoted_impact,
    _probe_migration_promoted_chain,
    _probe_orchestration_auto_approval,
    _probe_orchestration_execution_vocab,
    _probe_orchestration_hidden_staleness,
    _probe_evidence_sha_lie,
)


# ─────────────────────────────────── the provenance integrity scan
def provenance_scan(session):
    """Re-verify every recorded layer document against its contract
    and every evidence row from its own bytes: recompute sha256(bytes)
    and compare to the recorded sha256 (and to the doc's claim). Direct
    SQL tampering of a stored blob is DETECTED here (founder test 4).
    Returns (ok, report)."""
    kinds = (("cbom", "cbom-1.0.0.schema.json"),
             ("assessment", "assessment-1.0.0.schema.json"),
             ("migration", "migration-1.0.0.schema.json"),
             ("orchestration", "orchestration-1.0.0.schema.json"))
    problems, docs_ok = [], 0
    for kind, schema_file in kinds:
        try:
            docs = session.list(kind, limit=100000)
        except TSFError:
            docs = []
        for doc in docs:
            try:
                discovery._validate(doc, schema_file,
                                    "%s document" % kind)
                docs_ok += 1
            except Exception as e:  # noqa: BLE001 — report, never crash
                problems.append("%s %s no longer validates: %s"
                                % (kind, doc.get("id"), str(e)[:100]))
    conn = session.store.conn
    rows = conn.execute(
        "SELECT id, sha256, bytes, doc FROM evidence WHERE org_id = ?",
        (session.org_id,)).fetchall()
    verified, declared_only, mismatches = 0, 0, []
    for row in rows:
        if row["bytes"] is None:
            declared_only += 1
            continue
        actual = hashlib.sha256(row["bytes"]).hexdigest()
        if actual != row["sha256"]:
            mismatches.append("%s: bytes hash %s != recorded %s"
                              % (row["id"], actual[:12], row["sha256"][:12]))
        else:
            verified += 1
        ev_doc = json.loads(row["doc"])
        if ev_doc.get("sha256") and ev_doc["sha256"] != row["sha256"]:
            mismatches.append("%s: doc sha256 diverges from the row"
                             % row["id"])
    report = {"docs_revalidated": docs_ok, "evidence_rows": len(rows),
              "hash_verified": verified, "declared_only": declared_only,
              "mismatches": mismatches, "problems": problems}
    return (not mismatches and not problems), report


# ───────────────────────────────────────────── the battery gates
def _gate_contracts_wellformed(ctx):
    """g-contracts-wellformed — every contract file parses, is draft
    2020-12, carries $id + title (contract enforcement, level 1)."""
    bad, files = [], 0
    for fn in sorted(os.listdir(CONTRACTS_DIR)):
        if not fn.endswith(".schema.json"):
            continue
        files += 1
        try:
            schema = _load_json(os.path.join(CONTRACTS_DIR, fn))
        except ValueError as e:
            bad.append("%s: not parseable: %s" % (fn, str(e)[:80]))
            continue
        if schema.get("$schema") != \
                "https://json-schema.org/draft/2020-12/schema":
            bad.append("%s: not draft 2020-12" % fn)
        if not schema.get("$id"):
            bad.append("%s: no $id" % fn)
        if not schema.get("title"):
            bad.append("%s: no title" % fn)
    facts = {"files": files, "malformed": len(bad)}
    detail = "%d contract file(s) well-formed (draft 2020-12, " \
        "$id + title)%s" % (files, "; BAD: %s" % bad[:3]
                              if bad else "")
    return (not bad), detail, facts


def _gate_examples_valid(ctx):
    """g-examples-valid — every witness example validates against its
    contract (the compatibility witness set — contract enforcement,
    level 2)."""
    ok, results = contract_compatibility()
    valid = sum(1 for r in results if r["ok"])
    facts = {"examples": len(results), "valid": valid}
    bad = [r["example"] for r in results if not r["ok"]]
    detail = "%d/%d witness example(s) VALID against their contracts%s" \
        % (valid, len(results),
           "; INVALID: %s" % bad[:3] if bad else "")
    return ok, detail, facts


def _gate_contract_manifest(ctx):
    """g-contract-manifest — the contracts are FROZEN by their sha256
    manifest (pinned in the engine): any byte change to any contract
    file is DETECTED (founder test 1)."""
    manifest = contract_manifest()
    changes = []
    if not FROZEN_CONTRACTS:
        return False, "the engine carries NO frozen pin — the gate " \
            "refuses to run unpinned", {"files": len(manifest),
                                        "changes": -1}
    for fn, sha in sorted(FROZEN_CONTRACTS.items()):
        if manifest.get(fn) != sha:
            changes.append(fn if fn in manifest else "%s (removed)" % fn)
    for fn in manifest:
        if fn not in FROZEN_CONTRACTS:
            changes.append("%s (new)" % fn)
    facts = {"files": len(manifest), "changes": len(changes)}
    return (not changes), "%d contract file(s) match the FROZEN pin%s" \
    % (len(manifest), "; CHANGED: %s" % changes[:4] if changes else ""), facts


def _gate_chain_replay(ctx):
    """g-chain-replay — the stratified chain 77→78→79→80→81 replayed
    end-to-end on the real fixtures + laboratory dataset, every layer
    RECORDED with its gates passing. A change in an earlier chantier
    that breaks a later capability fails HERE (founder test 5)."""
    estate = _scratch_estate(os.path.join(ctx["scratch_dir"], "replay.db"))
    ctx["estate"] = estate
    if estate.get("error"):
        # a layer of the stratified chain REFUSED to build or record —
        # exactly the regression this gate exists to catch. The partial
        # estate (incl. its CBOM blind spots when reached) travels on.
        ctx["blind_spots"] = (estate.get("cbom") or {}).get(
            "blind_spots", [])
        return False, "the stratified chain could NOT be replayed — " \
            "%s (the battery fails: a change in an earlier chantier " \
            "broke a later capability, and the failure is recorded, " \
            "never hidden)" % estate["error"], {"replayed": 0,
                                                 "failed": 1}
    try:
        cb, asm, mig, orc = (estate["cbom"], estate["assessment"],
                             estate["migration"], estate["orchestration"])
        facts = {
            "replayed": 1,
            "cbom_assets": cb["quality"]["counts"]["assets"],
            "cbom_relations": cb["quality"]["counts"]["relations"],
            "cbom_blind_spots": len(cb["blind_spots"]),
            "assessment_priorities":
                asm["quality"]["counts"]["priorities"],
            "migration_scenarios": mig["quality"]["counts"]["scenarios"],
            "migration_work_packages":
                mig["quality"]["counts"]["work_packages"],
            "orchestration_packages":
                orc["quality"]["counts"]["packages"],
            "orchestration_positions":
                orc["quality"]["counts"]["schedule_positions"],
            "orchestration_hard_edges":
                orc["quality"]["counts"]["schedule_edges"],
        }
        ctx["blind_spots"] = cb.get("blind_spots", [])
        return True, "chain replayed 77→78→79→80→81 and RECORDED: " \
            "%d assets, %d relations, %d priorities, %d scenarios + %d " \
            "work packages, %d governed packages over %d hard edge(s) — " \
            "every layer's record gate passed" % (
                facts["cbom_assets"], facts["cbom_relations"],
                facts["assessment_priorities"], facts["migration_scenarios"],
                facts["migration_work_packages"],
                facts["orchestration_packages"],
                facts["orchestration_hard_edges"]), facts
    except Exception as e:  # noqa: BLE001 — shape drift is a failure
        ctx["blind_spots"] = (estate.get("cbom") or {}).get(
            "blind_spots", [])
        return False, "the replayed chain diverges from the expected " \
            "shape: %s" % str(e)[:180], {"replayed": 0, "failed": 1}


def _gate_regression_probes(ctx):
    """g-regression-probes — the walls of 74/78/79/80/81 attacked
    through the PUBLIC APIs: each probe MUST be refused; a probe that
    succeeds is a regression and the battery fails (regression
    protection + governance integrity)."""
    estate = ctx.get("estate")
    if estate is None:
        return False, "no replayed estate — the probes cannot run", \
            {"probes": len(PROBES), "refused": 0}
    results = [probe(estate) for probe in PROBES]
    refused = sum(1 for r in results if r["refused"])
    leaked = [r["code"] for r in results if not r["refused"]]
    facts = {"probes": len(results), "refused": refused}
    return (refused == len(results)), \
        "%d/%d regression probe(s) REFUSED (inferred promotion, " \
        "promoted derivation/impact/chain, auto-approval, execution " \
        "vocabulary, hidden staleness, evidence sha lie)%s" % (
            refused, len(results),
            "; LEAKED: %s" % leaked if leaked else ""), facts


def _gate_provenance_integrity(ctx):
    """g-provenance-integrity — every evidence row re-hashed from its
    bytes and every recorded document revalidated against its contract
    (provenance integrity — founder test 4)."""
    estate = ctx.get("estate")
    if estate is None:
        return False, "no replayed estate — the scan cannot run", \
            {"evidence_rows": 0, "hash_verified": 0, "mismatches": -1}
    ok, report = provenance_scan(estate["session"])
    facts = {"evidence_rows": report["evidence_rows"],
             "hash_verified": report["hash_verified"],
             "declared_only": report["declared_only"],
             "docs_revalidated": report["docs_revalidated"],
             "mismatches": len(report["mismatches"]
                               + report["problems"])}
    return ok, "%d evidence row(s) re-hashed from their bytes (%d " \
        "declared-only), %d layer document(s) revalidated against " \
        "their contracts%s" % (
            report["evidence_rows"], report["declared_only"],
            report["docs_revalidated"],
            "; MISMATCH: %s" % (report["mismatches"]
                                + report["problems"])[:3] if not ok
            else ""), facts


def _gate_registry_integrity(ctx):
    """g-registry-integrity — the operational registry validates
    against its contract, every component carries executable
    evidence, and the file is pinned by its own sha256: a silent edit
    to a maturity or a claim is DETECTED (governance integrity)."""
    try:
        registry = _load_json(REGISTRY_FILE)
    except ValueError as e:
        return False, "the registry is not parseable: %s" % str(e)[:100], \
            {"components": 0, "pinned": 0}
    problems = []
    comps = registry.get("components", [])
    if not isinstance(comps, list) or not comps:
        return False, "the registry carries no component list", \
            {"components": 0, "pinned": 0}
    for c in comps:
        try:
            discovery._validate(c, "component-registry.schema.json",
                                "component registry entry")
        except Exception as e:  # noqa: BLE001
            problems.append("contract %s: %s" % (c.get("id", "?"),
                                                 str(e)[:120]))
    for c in comps:
        if not c.get("id") or not c.get("name") \
                or not c.get("maturity") or not c.get("evidence"):
            problems.append("component shape: %s" % c.get("id", "?"))
        for ev in c.get("evidence", []):
            if not ev.get("claim") or not ev.get("where"):
                problems.append("evidence shape: %s" % c.get("id"))
    with open(REGISTRY_FILE, "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    if FROZEN_REGISTRY_SHA and sha != FROZEN_REGISTRY_SHA:
        problems.append("registry file changed since the FROZEN pin "
                        "(%s… ≠ %s…)" % (sha[:12],
                                         FROZEN_REGISTRY_SHA[:12]))
    facts = {"components": len(comps), "pinned": 1 if FROZEN_REGISTRY_SHA
             else 0, "file_sha16": sha[:16]}
    return (not problems), "%d component(s), contract-valid, every " \
        "evidence well-formed, file sha256 pinned (%s…)%s" % (
            len(comps), sha[:12],
            "; PROBLEMS: %s" % problems[:3] if problems else ""), facts


GATES = (
    ("g-contracts-wellformed", _gate_contracts_wellformed),
    ("g-examples-valid", _gate_examples_valid),
    ("g-contract-manifest", _gate_contract_manifest),
    ("g-chain-replay", _gate_chain_replay),
    ("g-regression-probes", _gate_regression_probes),
    ("g-provenance-integrity", _gate_provenance_integrity),
    ("g-registry-integrity", _gate_registry_integrity),
)


# ───────────────────────────────────── the report (quintuple)
def _report(doc, blind_spots):
    """The five mandatory sections — the QUINTUPLE verbatim
    inheritance: CBOM blind spots + assessor method limits + migration
    engine limits + orchestration engine limits + integrity engine
    limits (the whole chain of what is not known AND not claimed)."""
    gates = doc["battery"]["gates"]
    n_ok = sum(1 for g in gates if g["ok"])
    replay_failed = any(g["code"] == "g-chain-replay" and not g["ok"]
                         for g in gates)
    limitations = ["inherited from CBOM %s: %s — %s"
                   % (doc["replay"].get("cbom_id", "unknown"),
                      b["origin"], b["detail"])
                   for b in blind_spots]
    if replay_failed:
        limitations.insert(
            0, "replay-failed — the stratified chain could NOT be "
                "replayed in this run: the CBOM blind spots of the "
                "failed replay could not be inherited here (the "
                "failure is recorded in gate g-chain-replay, never "
                "hidden)")
    limitations.extend("assessment method limit (79, inherited): %s — %s"
                       % (l["limitation"], l["detail"])
                       for l in ASSESSOR_LIMITS)
    limitations.extend("migration engine limit (80, inherited): %s — %s"
                       % (l["limitation"], l["detail"])
                       for l in MIGRATION_ENGINE_LIMITS)
    limitations.extend("orchestration engine limit (81, inherited): %s — %s"
                       % (l["limitation"], l["detail"])
                       for l in ORCHESTRATION_ENGINE_LIMITS)
    limitations.extend("integrity engine limit (82): %s — %s"
                       % (l["limitation"], l["detail"])
                       for l in INTEGRITY_ENGINE_LIMITS)

    conclusions = [
        "the mandatory battery %s executed %d/%d gate(s) with %d "
        "passing — the guarantees of 77→81 verified by execution, not "
        "by declaration." % (BATTERY_VERSION, len(gates), len(gates),
                             n_ok),
    ]
    rc = doc["replay"].get("counts", {})
    if rc.get("replayed"):
        conclusions.append(
            "the stratified chain replayed end-to-end on the laboratory "
            "estate: %d assets, %d governed packages over %d hard edges — "
            "a change in an earlier chantier that breaks a later "
            "capability fails the next battery run."
            % (rc.get("cbom_assets"), rc.get("orchestration_packages"),
               rc.get("orchestration_hard_edges")))
    else:
        conclusions.append(
            "the stratified chain could NOT be replayed in this run — "
            "the failure is recorded in gate g-chain-replay and "
            "declared in the limitations, never hidden.")
    conclusions.extend([
        "the verdict is '%s': it certifies the LABORATORY battery over "
        "the reference dataset at %s — nothing about production, "
        "deployment or any customer environment (declared limit)."
        % (doc["verdict"], doc["generated_at"]),
        "the contract files are frozen by their sha256 manifest and "
        "the registry by its own — any silent change to a contract, a "
        "maturity or a claim is detected at the next run.",
    ])
    evidence = [
        "battery %s over the scratch estate %s (fixtures + laboratory "
        "dataset)" % (BATTERY_VERSION, doc["replay"]["engagement_id"]),
    ]
    if doc["replay"].get("orchestration_id"):
        evidence.append(
            "chain replayed: CBOM %s → assessment %s → migration %s → "
            "orchestration %s (all recorded, gates passing)"
            % (doc["replay"]["cbom_id"], doc["replay"]["assessment_id"],
               doc["replay"]["migration_id"],
               doc["replay"]["orchestration_id"]))
    else:
        evidence.append(
            "the chain replay FAILED — the failing gate's detail carries "
            "the layer and the cause (recorded, never hidden)")
    evidence.append(
        "frozen contract manifest: %d file(s) pinned in the engine and "
        "in this attestation" % len(doc["contract_manifest"]))
    evidence.extend("gate %s: %s" % (g["code"], g["detail"][:60])
                    for g in gates[:4])

    uncertainties = [
        "the attestation is point-in-time — a regression introduced "
        "after %s is caught by the NEXT battery run, not by this "
        "document" % doc["generated_at"],
        "the multi-repo suites (engine, cryptomap, sentinel, the site) "
        "run as separate battery steps of the chantier reports — they "
        "are not claims of this attestation",
        "hosted continuous integration (scheduled runs, PR blocking) "
        "is not wired — the battery is the CI-ready entry point, "
        "declared as a limit",
    ]
    recommendations = [
        {"what": "Run the battery at every change that touches a "
                 "contract, an engine or the registry",
         "why": "the gates re-execute the guarantees by construction — "
                "a silent regression fails the battery instead of "
                "reaching a release",
         "status": "recommended"},
        {"what": "Record a release attestation per released version",
         "why": "the attestation is the reproducible, traceable "
                "validation state — its verdict exists only over a "
                "battery that really ran (re-executed at record time)",
         "status": "recommended"},
        {"what": "Wire the hosted CI (scheduled battery runs) before "
                 "any client-facing claim",
         "why": "the battery is the single entry point; the hosted "
                "wiring is the declared missing piece (limit "
                "hosted-ci-not-wired)",
         "status": "recommended"},
    ]
    return {"conclusions": conclusions, "evidence": evidence[:16],
            "limitations": limitations, "uncertainties": uncertainties,
            "recommendations": recommendations}


def _attestation_counts(doc):
    probes_facts = {g["code"]: g["facts"] for g in
                    doc["battery"]["gates"]}.get("g-regression-probes", {})
    prov_facts = {g["code"]: g["facts"] for g in
                  doc["battery"]["gates"]}.get("g-provenance-integrity", {})
    return {
        "gates": len(doc["battery"]["gates"]),
        "probes": probes_facts.get("probes", 0),
        "probes_refused": probes_facts.get("refused", 0),
        "evidence_rows_verified": prov_facts.get("hash_verified", 0),
        "limitations": len(doc["report"]["limitations"]),
        "checks": len(doc.get("quality", {}).get("checks", [])),
    }


# ───────────────────────────── the attestation's own walls
def _attestation_checks(doc, current_manifest=None):
    """The EXECUTABLE walls of the attestation itself. current_manifest
    present (record/verify-full): the frozen wall also compares the
    CURRENT world's manifest to the attestation's — a contract changed
    since the attestation is DETECTED (wall c, live)."""
    checks = []
    gates = doc.get("battery", {}).get("gates", [])
    declared = [g["code"] for g in gates]

    # a. battery-set-exact + battery-executed-consistent
    set_ok = sorted(declared) == sorted(BATTERY_CODES) and \
        len(declared) == len(BATTERY_CODES)
    bad_exec = []
    for g in gates:
        if not g.get("mandatory") or not g.get("executed"):
            bad_exec.append("%s(not-executed)" % g["code"])
            continue
        want = _gate_digest(g["code"], g["ok"], g["facts"])
        if want != g.get("digest"):
            bad_exec.append("%s(digest)" % g["code"])
    checks.append({
        "check": "battery-set-exact", "ok": set_ok,
        "detail": "%d gate(s) declared, the engine's versioned set is "
                   "%d%s" % (len(declared), len(BATTERY_CODES),
                             "; DIVERGENT: %s" % sorted(
                                 set(declared) ^ set(BATTERY_CODES))[:3]
                             if not set_ok else "")})
    checks.append({
        "check": "battery-executed-consistent",
        "ok": not bad_exec,
        "detail": "every gate mandatory + executed + digest "
                  "recomputed from its declared facts%s"
                  % ("; BAD: %s" % bad_exec[:3] if bad_exec else "")})

    # b. verdict-honest
    all_ok = all(g["ok"] for g in gates)
    verdict = doc.get("verdict")
    verdict_ok = (verdict == "conform") == all_ok and verdict in \
        ("conform", "non-conform")
    checks.append({
        "check": "verdict-honest", "ok": verdict_ok,
        "detail": "verdict '%s' ⇔ every mandatory gate ok (%d/%d "
                  "passing)%s" % (verdict, sum(1 for g in gates
                                                if g["ok"]), len(gates),
                                  "; LIE" if not verdict_ok else "")})

    # c. contracts-frozen
    manifest = doc.get("contract_manifest", {})
    frozen_ok = manifest and manifest == FROZEN_CONTRACTS
    if current_manifest is not None and manifest != current_manifest:
        frozen_ok = False
    checks.append({
        "check": "contracts-frozen", "ok": bool(frozen_ok),
        "detail": "%d contract file(s) pinned — matching the engine's "
                  "FROZEN pin%s" % (len(manifest),
                                     "; DIVERGED (a contract changed "
                                     "since this attestation)"
                                     if manifest and not frozen_ok
                                     else "")})

    # d. no-production-claim — vocabulary + the declared limit
    probe = {k: v for k, v in doc.items() if k != "quality"}
    probe["quality"] = {"counts": doc.get("quality", {}).get("counts", {})}
    blob = json.dumps(probe, ensure_ascii=False)
    found = [t for t in FORBIDDEN_PROD_TOKENS if t in blob]
    lims = doc.get("report", {}).get("limitations", [])
    has_limit = any("no-production-claim" in l for l in lims)
    checks.append({
        "check": "no-production-claim",
        "ok": not found and has_limit,
        "detail": "a laboratory battery — zero production vocabulary, "
                  "the no-production-claim limit declared%s"
                  % (("; FOUND: %s" % found[:3] if found
                      else "; LIMIT MISSING") if (found
                                                  or not has_limit)
                     else "")})

    # e. limits-quintuple-inherited — zero CBOM blind spots is legal
    # ONLY when the replay itself failed AND the failure is declared in
    # the limitations (a hidden failure is never an emptied inheritance)
    n_blind = sum(1 for l in lims if l.startswith("inherited from CBOM"))
    replay_failed_declared = any(
        g["code"] == "g-chain-replay" and not g["ok"]
        for g in gates) and any(
        l.startswith("replay-failed") for l in lims)
    miss_asm = [l["limitation"] for l in ASSESSOR_LIMITS
                if ("assessment method limit (79, inherited): %s"
                    % l["limitation"]) not in "\n".join(lims)]
    miss_mig = [l["limitation"] for l in MIGRATION_ENGINE_LIMITS
                if ("migration engine limit (80, inherited): %s"
                    % l["limitation"]) not in "\n".join(lims)]
    miss_orc = [l["limitation"] for l in ORCHESTRATION_ENGINE_LIMITS
                if ("orchestration engine limit (81, inherited): %s"
                    % l["limitation"]) not in "\n".join(lims)]
    miss_int = [l["limitation"] for l in INTEGRITY_ENGINE_LIMITS
                if ("integrity engine limit (82): %s"
                    % l["limitation"]) not in "\n".join(lims)]
    ok_e = (n_blind or replay_failed_declared) \
        and not (miss_asm or miss_mig or miss_orc or miss_int)
    checks.append({
        "check": "limits-quintuple-inherited", "ok": bool(ok_e),
        "detail": "%d limitation(s): %d CBOM blind spot(s) verbatim + "
                  "%d assessor + %d migration engine + %d "
                  "orchestration engine + %d integrity engine — "
                  "quintuple inheritance%s"
                  % (len(lims), n_blind, len(ASSESSOR_LIMITS),
                     len(MIGRATION_ENGINE_LIMITS),
                     len(ORCHESTRATION_ENGINE_LIMITS),
                     len(INTEGRITY_ENGINE_LIMITS),
                     ("; MISSING: %s %s %s %s"
                      % (miss_asm[:2], miss_mig[:2], miss_orc[:2],
                         miss_int[:2])) if not ok_e else "")})

    # counts-consistent
    counts = doc.get("quality", {}).get("counts", {})
    want = _attestation_counts(doc)
    ok_c = counts == want
    checks.append({
        "check": "counts-consistent", "ok": ok_c,
        "detail": "gates %s, probes %s/%s refused, limitations %s — "
                  "recounted from the arrays%s"
                  % (counts.get("gates"), counts.get("probes"),
                     counts.get("probes_refused"),
                     counts.get("limitations"),
                     "; DIVERGENT" if not ok_c else "")})
    return checks


# ──────────────────────────────────────── the battery itself
def run_release_battery(generated_at=None):
    """Execute the MANDATORY battery FOR REAL (every gate runs at every
    invocation — no cached results, no partial profiles) and build the
    release attestation over the results. Fail-closed: the attestation
    validates against release-1.0.0 and its own walls pass before it
    leaves this function (a non-conform verdict is an honest document —
    the gates' failures travel in it)."""
    ts = generated_at or _utcnow()
    scratch_dir = tempfile.mkdtemp(prefix="tsf-integrity-")
    ctx = {"scratch_dir": scratch_dir, "estate": None,
           "blind_spots": []}
    gates_doc, failures = [], []
    for code, fn in GATES:
        started = time.time()
        try:
            ok, detail, facts = fn(ctx)
        except Exception as e:  # noqa: BLE001 — a gate crash is a fail
            ok, detail, facts = False, "gate crashed: %s" % str(e)[:160], \
                {"crashed": 1}
        duration = int((time.time() - started) * 1000)
        gates_doc.append({
            "code": code, "mandatory": True, "executed": True,
            "ok": bool(ok), "detail": str(detail)[:256],
            "duration_ms": duration, "facts": facts,
            "digest": _gate_digest(code, ok, facts)})
        if not ok:
            failures.append(code)
    estate = ctx.get("estate")
    if estate is not None:
        _close_estate(estate)

    all_ok = not failures
    battery_digest = _gate_digest("battery", all_ok,
                                 {c["code"]: c["digest"]
                                  for c in gates_doc})
    rel_id = _cid("rel", battery_digest, BATTERY_VERSION)
    counts = _attestation_counts({
        "battery": {"gates": gates_doc}, "report": {"limitations": ["x"]},
        "quality": {"checks": []}})

    doc = {
        "id": rel_id,
        "engagement_id": "eng_integrity82",
        "generated_at": ts,
        "engine": INTEGRITY_ENGINE_VERSION,
        "battery": {
            "version": BATTERY_VERSION,
            "gates": gates_doc,
            "counts": {"gates": len(gates_doc), "executed":
                       sum(1 for g in gates_doc if g["executed"]),
                       "passed": sum(1 for g in gates_doc if g["ok"]),
                       "failed": len(failures)}},
        "replay": {"engagement_id": (estate or {}).get(
            "engagement_id", "eng_integrity82"),
            "counts": {g["code"]: g["facts"] for g in gates_doc}
            .get("g-chain-replay", {})},
        "contract_manifest": contract_manifest(),
        "verdict": "conform" if all_ok else "non-conform",
        "report": {},
        "quality": {"counts": {}, "checks": []},
        "notes": "chantier 82 release attestation — battery %s over "
                 "the laboratory reference estate: %d gates executed "
                 "for real (%d probes refused), contract files frozen "
                 "by manifest, registry pinned by sha256; verdict '%s' "
                 "certifies the LABORATORY battery only — no "
                 "production claim" % (BATTERY_VERSION, len(gates_doc),
                                       counts["probes_refused"],
                                       "conform" if all_ok
                                       else "non-conform"),
    }
    if estate is not None and not estate.get("error") \
            and estate.get("orchestration") is not None:
        # a green replay carries its chain ids — the traceability the
        # contract REQUIRES on a conform verdict
        doc["replay"]["cbom_id"] = estate["cbom"]["id"]
        doc["replay"]["assessment_id"] = estate["assessment"]["id"]
        doc["replay"]["migration_id"] = estate["migration"]["id"]
        doc["replay"]["orchestration_id"] = \
            estate["orchestration"]["id"]
    doc["report"] = _report(doc, ctx.get("blind_spots", []))
    doc["quality"]["counts"] = _attestation_counts(doc)
    doc["quality"]["checks"] = _attestation_checks(
        doc, current_manifest=doc["contract_manifest"])
    # the counts are recomputed AFTER the checks exist — the
    # counts-consistent wall reads the final arrays (checks included)
    doc["quality"]["counts"] = _attestation_counts(doc)
    discovery._validate(doc, "release-1.0.0.schema.json",
                        "release attestation")
    bad = [c for c in doc["quality"]["checks"] if not c["ok"]]
    if bad:
        raise IntegrityError(
            "the built attestation fails its own walls: %s"
            % "; ".join(c["check"] for c in bad))
    return doc


# ─────────────────────────────── record / export / verify / re-ingest
def export_release(doc):
    """Canonical bytes of a release attestation — the export unit
    (sorted keys; the bytes ARE the evidence identity)."""
    return json.dumps(doc, ensure_ascii=False, sort_keys=True,
                      indent=1).encode("utf-8")


def _compare_battery(doc, fresh):
    """Founder test 6 — compare a DECLARED battery to a freshly
    RE-EXECUTED one, gate by gate: codes, outcomes, facts and digests.
    Any divergence is a refusal: a release cannot be declared conform
    over a battery that did not really run (or no longer holds)."""
    declared = {g["code"]: g for g in doc["battery"]["gates"]}
    reexecuted = {g["code"]: g for g in fresh["battery"]["gates"]}
    problems = []
    if sorted(declared) != sorted(reexecuted):
        problems.append("gate set diverges from the engine's battery: %s"
                        % sorted(set(declared) ^ set(reexecuted)))
    for code in sorted(declared):
        d, r = declared.get(code), reexecuted.get(code)
        if d is None or r is None:
            continue
        if d["ok"] != r["ok"]:
            problems.append("%s: declared ok=%s, re-executed ok=%s"
                            % (code, d["ok"], r["ok"]))
        if _canonical(d["facts"]) != _canonical(r["facts"]):
            problems.append("%s: declared facts diverge from the "
                            "re-executed ones" % code)
        if d["digest"] != r["digest"]:
            problems.append("%s: digest diverges" % code)
    if doc["contract_manifest"] != fresh["contract_manifest"]:
        problems.append("the contract manifest changed since the "
                        "attestation — a contract file moved (the "
                        "frozen wall)")
    return problems


def record_release(session, doc, actor="integrity"):
    """The record gate: contract validation + the attestation's own
    walls + THE RE-EXECUTION of the battery (founder test 6): the
    declared gates are compared to a battery that really runs NOW —
    a fabricated attestation (facts that lie, gates that did not run,
    a verdict that does not hold) is REFUSED here, not corrected.
    Then content-addressed evidence + the versioned store write."""
    discovery._validate(doc, "release-1.0.0.schema.json",
                        "release attestation")
    checks = _attestation_checks(doc, current_manifest=contract_manifest())
    bad = [c for c in checks if not c["ok"]]
    if bad:
        raise IntegrityError(
            "release attestation %s REFUSED by its own walls: %s"
            % (doc.get("id"), "; ".join(
                "%s (%s)" % (c["check"], c["detail"][:80])
                for c in bad)))
    fresh = run_release_battery()
    problems = _compare_battery(doc, fresh)
    if problems:
        raise IntegrityError(
            "release attestation %s REFUSED by re-execution — the "
            "declared battery does not survive a real run: %s"
            % (doc.get("id"), "; ".join(str(p)[:120]
                                        for p in problems[:4])))
    blob = export_release(doc)
    sha = hashlib.sha256(blob).hexdigest()
    ev_id = ids.new_evidence_id(sha)
    ev_doc = {"id": ev_id, "sha256": sha, "acquired_at": _utcnow(),
              "source_type": "generated-report",
              "content_type": "application/json",
              "retention_class": "engagement-lifetime",
              "description": "Release attestation %s (battery %s: "
                             "%d gates, verdict %s — re-executed at "
                             "record time) of the laboratory estate"
                             % (doc["id"], doc["battery"]["version"],
                                doc["battery"]["counts"]["gates"],
                                doc["verdict"])}
    try:
        session.add_evidence(ev_doc, blob=blob)
    except TSFError as e:
        if "already exists" not in str(e):
            raise
        existing = session.get("evidence", ev_id)
        if existing.get("sha256") != sha:
            raise IntegrityError(
                "evidence id collision with different bytes — refused")
    stored = session.upsert("release", doc)
    return {"release_id": doc["id"], "evidence_id": ev_id,
            "sha256": sha, "bytes": len(blob), "checks": checks,
            "reexecuted": True, "reexecution_verdict": fresh["verdict"],
            "stored": stored}


def verify_exported(blob):
    """Verify a release attestation from its exported bytes ALONE:
    contract validity + the internal consistency of the attestation's
    walls (set-exact, executed-consistent digests, honest verdict,
    frozen manifest, no production claim, quintuple inheritance,
    counts). Returns (ok, doc, sha256, problems)."""
    problems = []
    try:
        doc = json.loads(blob.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as e:
        return False, None, None, ["not parseable: %s" % e]
    try:
        discovery._validate(doc, "release-1.0.0.schema.json",
                            "release attestation")
    except Exception as e:  # noqa: BLE001 — report, never crash
        problems.append("contract: %s" % str(e)[:160])
    checks = _attestation_checks(doc)
    problems.extend("%s: %s" % (c["check"], c["detail"][:100])
                    for c in checks if not c["ok"])
    if export_release(doc) != blob:
        problems.append("canonical bytes drift: re-serializing the "
                        "parsed document does not reproduce the "
                        "exported bytes")
    sha = hashlib.sha256(blob).hexdigest()
    return (not problems), doc, sha, problems


def reingest_release(session, blob, actor="integrity-reingest"):
    """Re-ingest an exported release attestation into a (possibly
    other) tenant after full verification — the immutability proof
    (same bytes, same content-addressed evidence id)."""
    ok, doc, sha, problems = verify_exported(blob)
    if not ok:
        raise IntegrityError(
            "exported release attestation fails verification: %s"
            % problems)
    ev_id = ids.new_evidence_id(sha)
    ev_doc = {"id": ev_id, "sha256": sha, "acquired_at": _utcnow(),
              "source_type": "generated-report",
              "content_type": "application/json",
              "retention_class": "engagement-lifetime",
              "description": "re-ingested release attestation %s "
                             "(round-trip, immutable hash %s…)"
                             % (doc["id"], sha[:12])}
    try:
        session.add_evidence(ev_doc, blob=blob)
    except TSFError as e:
        if "already exists" not in str(e):
            raise
        existing = session.get("evidence", ev_id)
        if existing.get("sha256") != sha:
            raise IntegrityError(
                "evidence id collision with different bytes — refused")
    session.upsert("release", doc)
    return {"release_id": doc["id"], "evidence_id": ev_id,
            "sha256": sha, "verified": True}
