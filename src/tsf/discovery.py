"""tsf.discovery — the chantier 77 discovery pipeline.

Implements the three gates the brief demands, executable:

 1. PERIMETER  — submit_adapter_run refuses any path outside the
    engagement's authorized scope (authorization is first-class: no
    discovery outside a granted scope, ever — engagement-1.1 contract).
 2. COVERAGE   — record_run REFUSES an adapter/import run without its
    coverage statement, validates it against coverage-statement-1.0.0 and
    checks the linkage (run_id, adapter_id). No coverage, no run.
 3. VALIDATION — every asset/observation written by the adapter path is
    validated against the contracts BEFORE storage (the 74 engine path
    kept this at the validator level; the adapter path fails closed).

Pipeline (submit_adapter_run): read authorized inputs -> input
fingerprint (tsf.ingest.fingerprint_inputs — the 74 reproducibility unit
extended to non-engine sources) -> adapter.run (deterministic findings) ->
findings preserved verbatim as content-addressed evidence -> coverage
statement (sees / does-not-see / per-file sha256 manifest / skips with
reasons) -> discovery-run-1.1 record (adapter identity + coverage +
result hash) -> findings ingested as assets+observations with the
adapter's provenance stamp and finding state (inferred/declared — never
confirmed).
"""
import fnmatch
import hashlib
import json
import os

from tsf import ids
from tsf.ingest import fingerprint_inputs

try:  # contracts are local to the repo — no network, ever
    import jsonschema
    _HAS_JSONSCHEMA = True
except ImportError:  # pragma: no cover — dependency declared in pyproject
    _HAS_JSONSCHEMA = False

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CONTRACTS_DIR = os.path.join(ROOT, "contracts")


class DiscoveryError(Exception):
    """Refusal raised by the discovery pipeline gates."""


# ────────────────────────────────────────────────────────────── schema gate
def _load(name):
    return json.load(open(os.path.join(CONTRACTS_DIR, name),
                          encoding="utf-8"))


_SCHEMAS = {}
_REGISTRY = None


def _schema(name):
    if not _HAS_JSONSCHEMA:  # pragma: no cover
        return None
    if name not in _SCHEMAS:
        _SCHEMAS[name] = _load(name)
    return _SCHEMAS[name]


def _registry():
    """Offline $id resolution: every contract in contracts/ registers
    by its own $id (same rule as validator/tsfvalidate.py — no network
    fetch, ever)."""
    global _REGISTRY
    if _REGISTRY is not None:
        return _REGISTRY
    from referencing import Registry, Resource
    entries = {}
    for fn in sorted(os.listdir(CONTRACTS_DIR)):
        if not fn.endswith(".schema.json"):
            continue
        doc = _load(fn)
        rid = doc.get("$id")
        if rid:
            entries[rid] = Resource.from_contents(doc)
    _REGISTRY = Registry().with_resources(entries.items())
    return _REGISTRY


def _validate(doc, schema_file, label):
    """Fail-closed contract validation (chantier 77 gate #3)."""
    if not _HAS_JSONSCHEMA:  # pragma: no cover
        raise DiscoveryError("jsonschema unavailable — refusing to store")
    validator = jsonschema.Draft202012Validator(
        _schema(schema_file), registry=_registry())
    errors = list(validator.iter_errors(doc))
    if errors:
        raise DiscoveryError(
            "%s violates %s: %s" % (
                label, schema_file,
                "; ".join("/".join(str(p) for p in e.absolute_path) + ": "
                          + e.message[:120] for e in errors[:3])))


# ──────────────────────────────────────────────────────────── store gate
def record_run(session, run, coverage=None):
    """The acceptance gate for discovery runs (store side).

    Adapter/import runs REQUIRE their coverage statement (validated,
    linked). Engine runs (engine-scan/engine-tls, the chantier 74 path)
    pass through the same v1.1 validation (additive — every 1.0 run
    remains valid). Returns the stored run."""
    kind = (run.get("source") or {}).get("kind", "")
    if kind in ("adapter", "import"):
        if not coverage:
            raise DiscoveryError(
                "run %s (source.kind=%s) carries NO coverage statement — "
                "refused. No coverage, no run (chantier 77 rule)" % (
                    run.get("id"), kind))
        _validate(coverage, "coverage-statement-1.0.0.schema.json",
                  "coverage statement")
        if coverage.get("run_id") != run.get("id"):
            raise DiscoveryError(
                "coverage.run_id %r != run.id %r — linkage refused"
                % (coverage.get("run_id"), run.get("id")))
        if coverage.get("adapter_id") != run.get("adapter_id"):
            raise DiscoveryError(
                "coverage.adapter_id %r != run.adapter_id %r — linkage "
                "refused" % (coverage.get("adapter_id"),
                             run.get("adapter_id")))
        run = dict(run, coverage=coverage)
    _validate(run, "discovery-run-1.1.0.schema.json", "discovery run")
    return session.upsert("discovery-run", run)


# ─────────────────────────────────────────────────────────── perimeter
def check_perimeter(paths, engagement, root=None):
    """Gate #1: every input path must match an authorized scope entry.

    Scope entries are glob patterns (or exact paths) from the
    engagement's authorization.scope, matched against BOTH the given
    path form and its repo-root-relative form (scope entries are
    conventionally repo-relative: 'qa/.../fixtures/*'). An ungranted
    path is refused BEFORE any byte is read. Also refuses an ungranted
    engagement.

    Chantier 78 hardening (founder audit axis #1): matching the path
    STRING is not enough — a symlink INSIDE the granted scope can point
    outside it, and an in-pattern '..' traversal ('scope/*' globs match
    slashes) can name a file outside the perimeter. The fully resolved
    path (os.path.realpath — all links followed, traversal normalized)
    must ALSO match the granted scope, still BEFORE any byte is read.
    """
    auth = engagement.get("authorization") or {}
    if not auth.get("granted", False):
        raise DiscoveryError(
            "engagement %s is not granted — discovery refused"
            % engagement.get("id"))
    scope = auth.get("scope") or []
    if not scope:
        raise DiscoveryError(
            "engagement %s declares an EMPTY scope — discovery refused"
            % engagement.get("id"))
    root = root or ROOT

    def candidates(p):
        cands = [p]
        try:
            rel = os.path.relpath(p, root)
            if not rel.startswith("..") and p != rel:
                cands.append(rel)
        except ValueError:  # different drives / mixed forms
            pass
        return cands

    def in_scope(p):
        return any(fnmatch.fnmatch(c, s) or c == s
                   for s in scope for c in candidates(p))

    outside = [p for p in paths if not in_scope(p)]
    if outside:
        raise DiscoveryError(
            "%d input(s) outside the authorized perimeter: %s (scope: %s)"
            % (len(outside), outside[:3], scope[:3]))
    # realpath escape gate — BEFORE reading a single byte
    escapes = []
    for p in paths:
        real = os.path.realpath(p)
        if real != p and not in_scope(real):
            escapes.append((p, real))
    if escapes:
        raise DiscoveryError(
            "%d input(s) resolve OUTSIDE the authorized perimeter "
            "(symlink/traversal escape): %s -> %s (scope: %s)"
            % (len(escapes), escapes[0][0], escapes[0][1], scope[:2]))
    return True


# ────────────────────────────────────────────────────── coverage builder
def _findings_summary(findings):
    by_context, by_algorithm = {}, {}
    for f in findings:
        by_context[f["context"]] = by_context.get(f["context"], 0) + 1
        alg = f.get("algorithm") or "unclassified"
        by_algorithm[alg] = by_algorithm.get(alg, 0) + 1
    return {"total": len(findings), "by_context": by_context,
            "by_algorithm": by_algorithm}


def build_coverage(adapter, run_id, files, skipped, findings, scope,
                   generated_at):
    """The run's coverage statement: adapter declaration mirrored (sees /
    does-not_see), per-file sha256 manifest, skips with reasons, findings
    summary. Validated by record_run against coverage-statement-1.0.0."""
    decl = adapter.declaration()
    scanned_files = []
    for path in sorted(files):
        raw = files[path]
        entry = {"path": path,
                 "sha256": hashlib.sha256(raw).hexdigest()}
        lang = getattr(adapter, "_lang_of", lambda p: None)(path)
        if lang:
            entry["language"] = lang
        scanned_files.append(entry)
    does_not_see = [dict(x) for x in decl["does_not_see"]]
    for sk in skipped:
        does_not_see.append({
            "limitation": "file-skipped",
            "detail": "%s skipped: %s (declared blind spot, never silence)"
            % (sk["path"], sk["reason"])})
    cov_id = "cov_%s" % hashlib.sha1(
        ("%s\x00%s" % (run_id, adapter.ID)).encode("utf-8")).hexdigest()[:10]
    return {
        "id": cov_id, "run_id": run_id, "adapter_id": adapter.ID,
        "scope": list(scope),
        "files": {"considered": len(files) + len(skipped),
                  "scanned": len(files),
                  "scanned_files": scanned_files,
                  "skipped": [dict(s) for s in skipped]},
        "sees": [dict(s) for s in decl["sees"]],
        "does_not_see": does_not_see,
        "findings_summary": _findings_summary(findings),
        "generated_at": generated_at,
    }


# ───────────────────────────────────────────────────────── findings → TSF
def ingest_adapter_findings(findings, run_meta, session,
                            environment="lab"):
    """Findings -> assets + observations, validated before storage.

    Modeling (ADR-T008):
      source-code  : one 'source-reference' asset per (file, algorithm)
                     — the engine's own identity convention (#algorithm
                     suffix); observations use-algorithm / has-key-size /
                     has-curve / uses-library, state inferred.
      tls/ssh conf : one 'config-file' asset per file; observations
                     has-protocol / uses-algorithm / declared-by, state
                     declared (the file is client-authored).
      lockfiles    : crypto-relevant dependencies as 'library' assets
                     with a declared-by observation; NON-crypto deps stay
                     in findings/evidence only (a non-crypto dependency is
                     not a cryptographic asset — reported, not invented).
    Returns a conversion report."""
    base_prov = {
        "source_type": run_meta["source_type"],
        "source_ref": run_meta["adapter_id"],
        "method": run_meta["method"],
        "captured_at": run_meta["acquired_at"],
        "source_version": run_meta["adapter_version"],
        "evidence_ref": "run:%s/evidence:%s" % (
            run_meta["run_id"], run_meta["evidence_id"]),
    }
    report = {"adapter_id": run_meta["adapter_id"], "assets": 0,
              "observations": 0, "non_crypto_dependencies": 0,
              "groups": {}}
    # group findings by asset identity
    groups = {}
    for f in findings:
        ident, kind, preds = _asset_identity(f)
        if ident is None:  # non-crypto dependency — evidence only
            report["non_crypto_dependencies"] += 1
            continue
        groups.setdefault(ident, {"kind": kind, "preds": preds,
                                  "findings": []})["findings"].append(f)
    for ident in sorted(groups):
        g = groups[ident]
        asset_id = "asset:%s" % hashlib.sha1(
            ident.encode("utf-8")).hexdigest()[:12]
        obs, seen_preds = [], set()
        key_sizes, curves, algo = [], None, None
        for f in g["findings"]:
            algo = algo or f.get("algorithm")
            if f.get("key_size"):
                key_sizes.append(f["key_size"])
            if f.get("curve"):
                curves.append(f["curve"])
            for pred, value in _observations_for(f):
                if (pred, json.dumps(value, sort_keys=True)) in seen_preds:
                    continue
                seen_preds.add((pred, json.dumps(value, sort_keys=True)))
                prov = dict(base_prov)
                if f.get("context") == "code" or f.get("context") in (
                        "import", "directive", "dependency",
                        "config-literal"):
                    prov["confidence"] = f.get("confidence")
                obs.append(_obs(asset_id, pred, value,
                                state=run_meta["finding_state"],
                                prov=prov,
                                notes=_obs_notes(f)))
        doc = {
            "id": asset_id, "kind": g["kind"], "environment": environment,
            "location": ident, "first_seen": run_meta["acquired_at"],
            "last_seen": run_meta["acquired_at"], "lifecycle": "active",
            "observations": obs,
        }
        if algo and g["kind"] in ("source-reference", "library",
                                  "config-file"):
            doc["algorithm"] = str(algo)[:64]
        if key_sizes:
            doc["key_size"] = min(key_sizes)  # conservative: smallest
        if curves:
            doc["curve"] = str(curves[0])[:32]
        _validate(doc, "asset-1.2.0.schema.json", "adapter asset")
        for o in obs:
            _validate(o, "observation.schema.json", "adapter observation")
        session.upsert("asset", doc)
        report["assets"] += 1
        report["observations"] += len(obs)
        report["groups"][ident] = len(g["findings"])
    return report


def _asset_identity(f):
    """(identity, asset-kind, predicates) for a finding, or (None,...)
    for non-crypto dependencies (not TSF assets)."""
    cat = f.get("category")
    if cat == "dependency":
        return None, None, None          # non-crypto — evidence only
    if f.get("adapter_id") == "adapter-source-code":
        algo = f.get("algorithm") or f.get("category")
        return ("%s#%s" % (f["file"], algo), "source-reference", None)
    if f.get("adapter_id") in ("adapter-tls-config", "adapter-ssh-config"):
        return (f["file"], "config-file", None)
    if f.get("adapter_id") == "adapter-lockfiles":
        # only crypto-relevant packages are library assets
        if f.get("category") != "dependency":
            return ("%s:%s" % (f["file"], f.get("value")),
                    "library", None)
        return None, None, None
    return (f["file"], "config-file", None)


def _observations_for(f):
    """The (predicate, value) pairs a finding asserts — bounded by the
    observation-1.0.0 vocabulary, never invented."""
    cat = f.get("category")
    out = []
    if cat in ("protocol", "config-protocol"):
        out.append(("has-protocol", f.get("value")))
    if cat == "protocol-list":
        out.append(("has-protocol", f.get("value")))
    if f.get("algorithm") and cat not in ("hostkey-file-ref", "key-file-ref",
                                          "certificate-ref", "key-ref",
                                          "rekey-limit", "dependency"):
        out.append(("uses-algorithm", f.get("algorithm")))
    if f.get("key_size"):
        out.append(("has-key-size", f["key_size"]))
    if f.get("curve"):
        out.append(("has-curve", f["curve"]))
    LIBRARY_CATS = ("library-import", "crypto-library-usage",
                    "crypto-library", "jwt-library", "ssh-library",
                    "asymmetric-library", "password-hash", "kdf",
                    "pki-library")
    if cat in LIBRARY_CATS:
        out.append(("uses-library", f.get("value")))
    if f.get("adapter_id") == "adapter-lockfiles" and cat in LIBRARY_CATS:
        # the dependency declaration itself, file:line — the verbatim
        # provenance of the library asset
        out.append(("declared-by", "%s:%s" % (f["file"], f.get("line"))))
    if cat in ("certificate-ref", "key-ref", "hostkey-file-ref",
               "rekey-limit"):
        out.append(("declared-by", "%s: %s" % (cat, f.get("value"))))
    if not out and f.get("value") is not None:
        out.append(("declared-by", f.get("value")))
    return out


def _obs(subject, predicate, value, state, prov, notes=None):
    doc = {
        "id": ids.new_observation_id(subject), "subject": subject,
        "predicate": predicate, "value": value, "state": state,
        "provenance": {k: v for k, v in prov.items() if v is not None},
    }
    if notes:
        doc["notes"] = notes[:1024]
    return doc


def _obs_notes(f):
    bits = ["file=%s" % f.get("file"), "line=%s" % f.get("line"),
            "context=%s" % f.get("context"),
            "category=%s" % f.get("category")]
    if f.get("value") is not None:
        bits.append("value=%s" % f.get("value"))
    if f.get("snippet"):
        bits.append("snippet=%r" % f["snippet"][:80])
    return "; ".join(bits)


# ─────────────────────────────────────────────────────────────── submit
def submit_adapter_run(adapter, paths, session, engagement_id,
                       actor="discovery", environment="lab",
                       acquired_at=None, engine_commit=None):
    """The full per-source pipeline (BRIEF-77 deliverable #3):
    perimeter -> fingerprint -> adapter run -> evidence -> coverage ->
    gated run record -> findings ingested. Returns the run report."""
    from tsf.store import TSFError
    import time
    ts = acquired_at or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    # gate 1 — perimeter (BEFORE reading a single byte)
    engagement = session.get("engagement", engagement_id)
    check_perimeter(paths, engagement)

    # inputs
    files = {}
    for p in paths:
        try:
            with open(p, "rb") as fh:
                files[p] = fh.read()
        except OSError as e:
            raise DiscoveryError("cannot read authorized input %s: %s"
                                 % (p, e))
    # adapters only consider their formats — others are declared skips
    considered, skipped = [], []
    for p in sorted(files):
        if adapter.accepts(p):
            considered.append(p)
        else:
            skipped.append({"path": p,
                            "reason": "format not accepted by %s"
                            % adapter.ID})
    scoped = {p: files[p] for p in considered}

    # fingerprint (reproducibility key — ingest.fingerprint_inputs, 74)
    fingerprint = fingerprint_inputs(
        [(p, scoped[p]) for p in sorted(scoped)] or [(adapter.ID, b"")])

    # run the adapter on real bytes
    findings, run_report = adapter.run(scoped)
    run_report["skipped"].extend(skipped)

    # evidence — the findings, preserved verbatim, content-addressed.
    # Same-bytes re-submission is IDEMPOTENT: the evidence already
    # exists (immutable), so the run reuses it (74 rule: the content
    # hash decides — same inputs, same evidence).
    payload = json.dumps(
        {"adapter": adapter.declaration(), "fingerprint": fingerprint,
         "findings": findings, "run_report": run_report},
        ensure_ascii=False, sort_keys=True, indent=1).encode("utf-8")
    sha = hashlib.sha256(payload).hexdigest()
    ev_id = ids.new_evidence_id(sha)
    ev_doc = {
        "id": ev_id, "sha256": sha, "acquired_at": ts,
        "source_type": "scan-result", "content_type": "application/json",
        "retention_class": "engagement-lifetime",
        "description": "%s findings on %d file(s), fingerprint %s"
        % (adapter.ID, len(scoped), fingerprint[:16])}
    from tsf.store import TSFError as _TSFError
    try:
        session.add_evidence(ev_doc, blob=payload)
    except _TSFError as e:
        if "already exists" not in str(e):
            raise
        existing = session.get("evidence", ev_id)
        if existing.get("sha256") != sha:
            raise DiscoveryError(
                "evidence id collision with different bytes — refused")
        ev_doc = existing

    # coverage statement
    run_id = ids.new_run_id(engagement_id)
    coverage = build_coverage(adapter, run_id, scoped, run_report["skipped"],
                              findings, engagement["authorization"]["scope"],
                              ts)

    # the run record (discovery-run-1.1) — through the gate
    run = {
        "id": run_id, "engagement_id": engagement_id,
        "source": {"kind": "adapter", "version": adapter.VERSION,
                   "fingerprint": fingerprint},
        "scope": engagement["authorization"]["scope"],
        "started_at": ts, "finished_at": ts, "status": "completed",
        "outputs": [{"kind": "adapter-findings", "evidence_id": ev_id,
                     "result_sha256": sha}],
        "adapter_id": adapter.ID,
        "notes": "chantier 77 discovery pipeline: %d finding(s), %d "
                 "file(s), coverage %s" % (len(findings), len(scoped),
                                           coverage["id"]),
    }
    if engine_commit:
        run["source"]["engine_commit"] = engine_commit
    stored = record_run(session, run, coverage)

    # findings -> assets + observations (validated)
    ing = ingest_adapter_findings(findings, {
        "run_id": run_id, "adapter_id": adapter.ID,
        "adapter_version": adapter.VERSION,
        "source_type": adapter.SOURCE_TYPE, "method": adapter.METHOD,
        "finding_state": adapter.FINDING_STATE,
        "evidence_id": ev_id, "acquired_at": ts}, session,
        environment=environment)

    return {"run_id": run_id, "adapter_id": adapter.ID,
            "engagement_id": engagement_id, "fingerprint": fingerprint,
            "result_sha256": sha, "evidence_id": ev_id,
            "files_scanned": len(scoped), "files_skipped":
                len(run_report["skipped"]), "findings": len(findings),
            "coverage_id": coverage["id"], "stored_run": stored,
            "ingest": ing}
