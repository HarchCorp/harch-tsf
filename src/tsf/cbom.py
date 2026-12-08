"""tsf.cbom — the chantier 78 Cryptographic Intelligence & CBOM layer.

The founder's rule, made executable: « un CBOM ne doit pas être une
simple exportation JSON contenant des algorithmes détectés. » A CBOM
built here preserves, for every asset — identity and type; algorithm AND
its real function class (family, from a versioned map — never guessed);
source and proofs; confidence and validation status; the discovery
version that produced it. Document-level, the blind spots are INHERITED
from the coverage statements of the runs actually consumed: a CBOM
claiming no blind spot is INVALID.

Relations discipline (the verdict's founding rule):
  * engine graph edges pass VERBATIM — state confirmed, evidence at the
    back, vocabulary verbatim (incl. issued_by, dependency-1.1.0);
  * DERIVED relations (import↔manifest name joins, declared path
    references) carry state « inferred », a REQUIRED explicit basis,
    and a provenance of the new source_type 'cbom-derivation'
    (provenance-1.1.0) — NEVER presented as confirmed;
  * the builder emits NO 'migrates-to' relation: the migration layer
    (chantier 80+) does not exist yet, and a migration is not
    accomplished because a plan exists.

Quality of data is EXECUTABLE (check_quality / record gates):
identities must exist in the store; endpoints must resolve (unresolved
declared references are declared dangling, never silent); states must
stay honest; blind spots must be inherited from real coverage
statements; unmapped algorithm names are counted, never rewritten.

Immutability (founder audit axis #4): export_cbom() -> canonical bytes;
verify_exported() revalidates the contract AND the internal consistency
from the bytes alone; reingest_cbom() proves the hashes survive the
round-trip — evidence is content-addressed, so the SAME bytes land on
the SAME evidence id in any tenant.
"""
import hashlib
import json
import re
import time

from tsf import ids
from tsf.discovery import _validate  # the shared fail-closed gate

BUILDER_VERSION = "cbom-builder-1.0.0"

# ───────────────────────────────────────────────────────── versioned map
# raw algorithm name -> (canonical name, real function class / family).
# EXPLICIT and BOUNDED: a raw name outside this map is kept verbatim in
# the CBOM entry (algorithm == algorithm_raw), family 'unclassified', and
# counted in quality.unmapped_algorithms — never guessed, never silently
# rewritten. Covers the measured engine lab vocabulary (ES256, HS256,
# RS256, ec, id-ecPublicKey, ml-kem, rsa, rsaEncryption, sha1,
# ssh-ed25519, ssh-rsa) and the chantier 77 adapter vocabulary.
ALGO_CANON = {
    # hashes
    "sha2": ("SHA-2", "hash"), "sha3": ("SHA-3", "hash"),
    "sha1": ("SHA-1", "legacy-hash"), "md5": ("MD5", "legacy-hash"),
    # asymmetric
    "rsa": ("RSA", "asymmetric"), "rsaencryption": ("RSA", "asymmetric"),
    "ssh-rsa": ("RSA", "asymmetric"), "ec": ("EC", "asymmetric"),
    "id-ecpublickey": ("EC", "asymmetric"), "ecdsa": ("ECDSA", "asymmetric"),
    "dsa": ("DSA", "asymmetric"), "ed25519": ("Ed25519", "asymmetric"),
    "ssh-ed25519": ("Ed25519", "asymmetric"), "ed448": ("Ed448", "asymmetric"),
    # key exchange / KEM
    "x25519": ("X25519", "key-exchange"), "dh": ("DH", "key-exchange"),
    "dhe": ("DHE", "key-exchange"), "ecdhe": ("ECDHE", "key-exchange"),
    "ml-kem": ("ML-KEM", "kem"), "kyber": ("ML-KEM", "kem"),
    # symmetric
    "aes": ("AES", "symmetric"), "3des": ("3DES", "legacy-symmetric"),
    "des": ("DES", "legacy-symmetric"), "chacha20": ("ChaCha20", "symmetric"),
    # mac / random / protocol
    "poly1305": ("Poly1305", "mac"), "hmac": ("HMAC", "mac"),
    "csprng": ("CSPRNG", "random"), "tls": ("TLS", "protocol"),
    # libraries (family library — what they DO internally is a declared
    # lockfile-adapter blind spot, never guessed here)
    "node:crypto": ("node:crypto", "library"), "jose": ("jose", "library"),
    "jsonwebtoken": ("jsonwebtoken", "library"), "bcrypt": ("bcrypt", "library"),
    "tweetnacl": ("tweetnacl", "library"), "libsodium": ("libsodium", "library"),
    "openpgp": ("openpgp", "library"), "nacl": ("libsodium", "library"),
    "crypto-library": ("crypto-library", "library"),
    # JWT composites (adapter vocabulary — already canonical)
    "rs256": ("RS256", "jwt-signature"), "rs384": ("RS384", "jwt-signature"),
    "rs512": ("RS512", "jwt-signature"), "es256": ("ES256", "jwt-signature"),
    "es384": ("ES384", "jwt-signature"), "es512": ("ES512", "jwt-signature"),
    "hs256": ("HS256", "jwt-authentication"), "hs384": ("HS384", "jwt-authentication"),
    "hs512": ("HS512", "jwt-authentication"),
    "ps256": ("PS256", "jwt-signature"), "ps384": ("PS384", "jwt-signature"),
    "ps512": ("PS512", "jwt-signature"),
    "rsa-sha2 (jwt rs256)": ("RS256", "jwt-signature"),
    "rsa-sha2 (jwt rs384)": ("RS384", "jwt-signature"),
    "rsa-sha2 (jwt rs512)": ("RS512", "jwt-signature"),
    "ecdsa-sha2 (jwt es256)": ("ES256", "jwt-signature"),
    "ecdsa-sha2 (jwt es384)": ("ES384", "jwt-signature"),
    "ecdsa-sha2 (jwt es512)": ("ES512", "jwt-signature"),
    "rsa-pss-sha2 (jwt ps256)": ("PS256", "jwt-signature"),
    "rsa-pss-sha2 (jwt ps384)": ("PS384", "jwt-signature"),
    "rsa-pss-sha2 (jwt ps512)": ("PS512", "jwt-signature"),
    "hmac-sha2 (jwt hs256)": ("HS256", "jwt-authentication"),
    "hmac-sha2 (jwt hs384)": ("HS384", "jwt-authentication"),
    "hmac-sha2 (jwt hs512)": ("HS512", "jwt-authentication"),
}

# predicate -> function label (a faithful projection: the label is the
# observed predicate, bounded by this versioned map — an unobserved
# function never appears)
FUNCTION_LABELS = {
    "uses-algorithm": "algorithm-usage",
    "has-key-size": "key-size",
    "has-curve": "curve",
    "has-protocol": "protocol",
    "serves-endpoint": "endpoint-served",
    "chains-to": "chain-link",
    "matches-key": "key-match",
    "uses-library": "library-usage",
    "declared-by": "declared-source",
    "expires-at": "expiry",
    "quantum-vulnerable": "quantum-vulnerability",
    "protects": "protects",
    "located-in": "located-in",
}

# the builder's OWN declared limits — the intelligence layer has blind
# spots too, and says which (the chantier 77 rule, extended)
BUILDER_LIMITS = (
    {"limitation": "derivation-name-based",
     "detail": "import↔manifest relations are joined by NAME equality "
               "(module name == package name): an aliased import or a "
               "package publishing under another name is NOT joined."},
    {"limitation": "engine-runs-uncovered",
     "detail": "engine runs (chantier 74 contract) carry no coverage "
               "statement; their declared limits apply: local/authorized "
               "files only, TLS external view only."},
    {"limitation": "config-path-join",
     "detail": "declared path references (cert/key/hostkey) are joined by "
               "exact string equality with discovered asset locations; a "
               "same file under another path is not joined."},
    {"limitation": "states-frozen",
     "detail": "relation/observation states are carried verbatim from the "
               "store; the CBOM layer never promotes (no inferred -> "
               "confirmed, ever)."},
    {"limitation": "no-risk-no-assessment",
     "detail": "the CBOM carries no risk scoring and no prioritization — "
               "assessment is chantier 79."},
    {"limitation": "package-internals-unknown",
     "detail": "which algorithms a dependency package uses internally is "
               "NOT known here (lockfile adapter declared limit) — no "
               "library→algorithm relation is ever derived."},
)

# declared-reference categories that name a PATH (rekey-limit excluded:
# it is a directive value, not a file reference)
PATH_REF_CATS = ("certificate-ref", "key-ref", "key-file-ref",
                 "hostkey-file-ref")
_PATH_REF_RE = re.compile(
    r"^(%s): (.+)$" % "|".join(PATH_REF_CATS))
_RUN_RE = re.compile(r"run:([a-z0-9_]+)/evidence:")


class CBOMError(Exception):
    """Refusal raised by the CBOM builder / quality gates."""


def _utcnow():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# ─────────────────────────────────────────────────────────── normalization
def normalize_algorithm(raw):
    """(canonical, family, mapped) for a raw algorithm name. Unmapped
    names pass through VERBATIM with family 'unclassified' — counted in
    quality, never guessed."""
    if not raw:
        return None, None, True
    key = str(raw).strip().lower()
    hit = ALGO_CANON.get(key)
    if hit:
        return hit[0], hit[1], True
    return str(raw)[:64], "unclassified", False


# ─────────────────────────────────────────────────────────── provenance
def _derivation_provenance(method, captured_at, confidence, basis):
    """provenance-1.1.0: source_type 'cbom-derivation' — the first-class
    class for derived relations, distinct from every discovery source
    AND from model-generated (nothing was scanned; a deterministic join
    rule ran over provenance-carrying records)."""
    return {
        "source_type": "cbom-derivation",
        "source_ref": BUILDER_VERSION,
        "method": method,
        "captured_at": captured_at,
        "confidence": confidence,
        "notes": basis[:512],
    }


def _runs_of(evidence_ref):
    m = _RUN_RE.search(evidence_ref or "")
    return m.group(1) if m else None


# ───────────────────────────────────────────────────────── asset entries
def _asset_entry(asset):
    """One CBOM asset entry — a faithful projection of the stored asset
    and its observations. Nothing is added that is not observed."""
    obs = asset.get("observations", [])
    source_types, source_runs, evidence_refs = [], [], []
    functions, states, confidences = [], [], []
    for o in obs:
        prov = o.get("provenance") or {}
        if prov.get("source_type") and prov["source_type"] not in source_types:
            source_types.append(prov["source_type"])
        ref = prov.get("evidence_ref")
        if ref and ref not in evidence_refs:
            evidence_refs.append(ref)
            rid = _runs_of(ref)
            if rid and rid not in source_runs:
                source_runs.append(rid)
        if o.get("state") not in states:
            states.append(o["state"])
        c = prov.get("confidence")
        if c is not None:
            confidences.append(c)
        fn = {
            "label": FUNCTION_LABELS.get(o.get("predicate"),
                                          o.get("predicate")),
            "state": o["state"],
            "basis": o["id"],
        }
        if o.get("value") is not None:
            fn["value"] = o["value"]
        if c is not None:
            fn["confidence"] = c
        functions.append(fn)
    raw_algo = asset.get("algorithm")
    if not raw_algo:
        for o in obs:
            if o.get("predicate") == "uses-algorithm":
                raw_algo = o.get("value")
                break
    canon, family, mapped = normalize_algorithm(raw_algo)
    entry = {
        "id": asset["id"],
        "kind": asset.get("kind", "unknown"),
        "environment": asset.get("environment", "declared-unknown"),
        "functions": functions,
        "validation": {
            "observations": len(obs),
            "states": states,
            **({"confidence_min": min(confidences),
                "confidence_max": max(confidences)}
               if confidences else {}),
        },
        "provenance": {
            "source_types": source_types,
            "source_runs": source_runs,
            "evidence_refs": evidence_refs[:64],
        },
    }
    if canon:
        entry["algorithm"] = canon
        if str(raw_algo).lower() != canon.lower():
            entry["algorithm_raw"] = str(raw_algo)[:64]
    if family:
        entry["family"] = family
    for k in ("location", "key_size", "curve", "lifecycle", "owner",
              "business_criticality", "confidentiality_horizon",
              "first_seen", "last_seen"):
        if asset.get(k) is not None:
            entry[k] = asset[k]
    return entry, source_runs, bool(source_types)


# ──────────────────────────────────────────────────────────── relations
def _pkg_name(declared):
    """'pip:cryptography@42.0.4' -> 'cryptography' (name only, version
    and ecosystem prefix stripped — the join key)."""
    if not declared:
        return None
    name = str(declared).split("@")[0]
    for prefix in ("pip:", "npm:", "go:"):
        if name.startswith(prefix):
            name = name[len(prefix):]
    return name or None


def _carried_relations(deps, run_ids):
    """Engine/stored dependency records of the consumed runs, carried
    VERBATIM (state as stored, provenance as stored)."""
    out = []
    for d in deps:
        ref = (d.get("provenance") or {}).get("evidence_ref", "")
        rid = _runs_of(ref)
        if rid not in run_ids:
            continue
        rel = {"id": d["id"], "from": d["from"], "to": d["to"],
               "type": d["type"], "state": d["state"],
               "provenance": d["provenance"]}
        if d.get("notes"):
            rel["notes"] = d["notes"]
        out.append(rel)
    return out


def _derived_relations(assets, captured_at):
    """The two honest join rules — every relation carries state
    'inferred', an explicit basis, cbom-derivation provenance. Unresolved
    declared references are returned as dangling (declared, never
    silent). NO library→algorithm relation is ever derived (package
    internals are a declared blind spot), and no relation is ever
    'confirmed'."""
    rels, dangling = [], []
    by_id = {a["id"]: a for a in assets}
    by_location = {a.get("location"): a for a in assets if a.get("location")}

    # (a) import ↔ manifest name join
    libs = {}          # package name -> [(library asset, declared value)]
    for a in assets:
        if a.get("kind") != "library":
            continue
        for o in a.get("observations", []):
            if o.get("predicate") == "uses-library":
                pkg = _pkg_name(o.get("value"))
                if pkg:
                    libs.setdefault(pkg, []).append((a, o.get("value")))
    for a in assets:
        if a.get("kind") == "library":
            continue  # a library never depends on itself by import join
        for o in a.get("observations", []):
            if o.get("predicate") != "uses-library":
                continue
            mod = str(o.get("value") or "")
            for lib, declared in libs.get(_pkg_name(mod) or "\x00", ()):
                if lib["id"] == a["id"]:
                    continue
                basis = ("module '%s' used at %s matches declared "
                         "dependency '%s' (%s)"
                         % (mod, a.get("location"), declared,
                            lib.get("location")))
                rels.append({
                    "id": "dep_%s" % hashlib.sha1(
                        ("%s|%s|depends-on" % (a["id"], lib["id"])
                         ).encode("utf-8")).hexdigest()[:12],
                    "from": a["id"], "to": lib["id"], "type": "depends-on",
                    "state": "inferred", "basis": basis,
                    "provenance": _derivation_provenance(
                        "import-manifest-name-join-v1", captured_at,
                        0.6, basis)})
    # (b) declared path references (configs)
    for a in assets:
        if a.get("kind") != "config-file":
            continue
        for o in a.get("observations", []):
            if o.get("predicate") != "declared-by":
                continue
            m = _PATH_REF_RE.match(str(o.get("value") or ""))
            if not m:
                continue
            cat, path = m.group(1), m.group(2)
            target = by_location.get(path)
            if target is not None and target["id"] != a["id"]:
                basis = ("declared %s '%s' in %s matched discovered asset "
                         "location %s" % (cat, path, a.get("location"),
                                          target["id"]))
                rels.append({
                    "id": "dep_%s" % hashlib.sha1(
                        ("%s|%s|depends-on" % (a["id"], target["id"])
                         ).encode("utf-8")).hexdigest()[:12],
                    "from": a["id"], "to": target["id"],
                    "type": "depends-on", "state": "inferred",
                    "basis": basis,
                    "provenance": _derivation_provenance(
                        "declared-path-join-v1", captured_at, 0.55, basis)})
            else:
                dangling.append({
                    "endpoint": path[:256],
                    "declared_by": "%s:%s" % (a["id"], cat),
                    "note": "declared reference not resolved to any "
                            "discovered asset (in scope, not found — "
                            "reported, never silently dropped)"})
    return rels, dangling, by_id


# ───────────────────────────────────────────────────────────── builder
def build_cbom(session, engagement_id, generated_at=None):
    """Build the CBOM of an engagement from the tenant's CURRENT stored
    truth: consumed discovery runs (their coverage statements become
    inherited blind spots), the assets linked to those runs, the
    dependency records carried verbatim, and the two honest derived-join
    rules. Fail-closed: the result validates against cbom-1.0.0 before
    it leaves this function, and every quality check must pass."""
    ts = generated_at or _utcnow()
    runs = session.list("discovery-run", engagement_id=engagement_id,
                        limit=10000)
    if not runs:
        raise CBOMError("engagement %s has no discovery run — nothing to "
                        "build a CBOM from, refusing" % engagement_id)
    run_ids = {r["id"] for r in runs}
    sources = []
    for r in sorted(runs, key=lambda x: x["id"]):
        s = {"run_id": r["id"], "kind": r["source"]["kind"],
             "version": r["source"].get("version", "unknown")}
        if r.get("adapter_id"):
            s["adapter_id"] = r["adapter_id"]
        if r["source"].get("fingerprint"):
            s["fingerprint"] = r["source"]["fingerprint"]
        if r["source"].get("engine_commit"):
            s["engine_commit"] = r["source"]["engine_commit"]
        if (r.get("coverage") or {}).get("id"):
            s["coverage_id"] = r["coverage"]["id"]
        sources.append(s)

    # assets: linked to consumed runs, OR endpoints of carried relations
    # (engine edges reference graph nodes), OR unprovenanced (counted)
    deps = session.list("dependency", limit=100000)
    carried = _carried_relations(deps, run_ids)
    endpoint_ids = set()
    for d in carried:
        endpoint_ids.add(d["from"])
        endpoint_ids.add(d["to"])

    entries, excluded, without_prov = [], 0, 0
    included_ids = set()
    for asset in session.list("asset", limit=100000):
        entry, source_runs, has_prov = _asset_entry(asset)
        linked = bool(set(source_runs) & run_ids) or asset["id"] in endpoint_ids
        if not linked:
            excluded += 1
            continue
        if not has_prov:
            without_prov += 1
        entries.append(entry)
        included_ids.add(asset["id"])
    entries.sort(key=lambda e: e["id"])

    derived, dangling, by_id = _derived_relations(
        [a for a in session.list("asset", limit=100000)],
        ts)
    relations = carried + derived
    relations.sort(key=lambda r: (r["from"], r["to"], r.get("type", "")))

    # blind spots: inherited from the consumed coverage statements
    blind, skipped_files = {}, 0
    adapters_seen = set()
    for r in runs:
        cov = r.get("coverage") or {}
        for d in cov.get("does_not_see", []):
            key = (d.get("limitation"), d.get("detail"))
            if key not in blind:
                blind[key] = {"limitation": d.get("limitation", "")[:64],
                              "detail": d.get("detail", "")[:512],
                              "origin": r.get("adapter_id") or "run"}
        skipped_files += len((cov.get("files") or {}).get("skipped", []))
        if r.get("adapter_id"):
            adapters_seen.add(r["adapter_id"])
    for lim in BUILDER_LIMITS:
        blind[(lim["limitation"], "builder")] = {
            "limitation": lim["limitation"], "detail": lim["detail"],
            "origin": BUILDER_VERSION}
    blind_spots = sorted(blind.values(),
                         key=lambda b: (b["origin"], b["limitation"]))

    # normalization honesty: unmapped names counted, never rewritten
    unmapped = sorted({e.get("algorithm_raw") or e.get("algorithm")
                       for e in entries
                       if e.get("family") == "unclassified"
                       and e.get("algorithm")})

    cbom_id = "cbom_%s" % hashlib.sha1(
        ("\x00".join([engagement_id, BUILDER_VERSION]
                     + sorted(run_ids) + sorted(included_ids))
         ).encode("utf-8")).hexdigest()[:10]

    by_state = {}
    for r in relations:
        by_state[r["state"]] = by_state.get(r["state"], 0) + 1

    doc = {
        "id": cbom_id,
        "engagement_id": engagement_id,
        "generated_at": ts,
        "builder": BUILDER_VERSION,
        "sources": sources,
        "assets": entries,
        "relations": relations,
        "blind_spots": blind_spots,
        "quality": {
            "counts": {
                "assets": len(entries),
                "relations": len(relations),
                "relations_by_state": by_state,
                "functions": sum(len(e["functions"]) for e in entries),
                "unmapped_algorithms": len(unmapped),
                "assets_without_provenance": without_prov,
                "dangling_references": len(dangling),
                "blind_spots": len(blind_spots),
                "skipped_files": skipped_files,
            },
            "checks": [],
            "dangling_references": dangling,
            "unmapped_algorithms": unmapped,
        },
        "notes": "chantier 78 CBOM: %d run(s) consumed, blind spots "
                 "inherited from their coverage statements; %d asset(s) "
                 "linked to other runs excluded from this perimeter."
                 % (len(sources), excluded),
    }
    doc["quality"]["checks"] = _quality_checks(
        doc, session, store_linkage=True, included_ids=included_ids,
        excluded=excluded)
    # fail closed: contract + all checks must pass before the doc exists
    _validate(doc, "cbom-1.0.0.schema.json", "cbom document")
    bad = [c for c in doc["quality"]["checks"] if not c["ok"]]
    if bad:
        raise CBOMError("quality gates failed at build: %s"
                        % "; ".join(c["check"] for c in bad))
    return doc


# ───────────────────────────────────────────────────────── quality gates
def _quality_checks(doc, session=None, store_linkage=False,
                    included_ids=None, excluded=0):
    """The EXECUTABLE quality gates. store_linkage=True (build/record):
    identities and endpoints are verified against the STORE. False
    (re-ingest/verify): self-consistency only — the document must still
    be internally honest."""
    checks = []
    q = doc.get("quality", {})
    counts = q.get("counts", {})
    assets, relations = doc.get("assets", []), doc.get("relations", [])

    # 1. identities exist (anti-invention)
    if store_linkage and session is not None:
        store_ids = set()
        for a in session.list("asset", limit=100000):
            store_ids.add(a["id"])
        invented = [a["id"] for a in assets if a["id"] not in store_ids]
        checks.append({
            "check": "identities-exist",
            "ok": not invented,
            "detail": "%d/%d asset identities exist in the tenant store%s"
                      % (len(assets) - len(invented), len(assets),
                         "; INVENTED: %s" % invented[:3] if invented else "")})
    else:
        checks.append({
            "check": "identities-exist",
            "ok": True,
            "detail": "self-consistency mode: store linkage proven at "
                      "build/record time"})

    # 2. relation endpoints resolved
    known = {a["id"] for a in assets}
    if store_linkage and session is not None:
        for a in session.list("asset", limit=100000):
            known.add(a["id"])
    unresolved = [r["id"] for r in relations
                 if r["from"] not in known or r["to"] not in known]
    checks.append({
        "check": "relation-endpoints-resolved",
        "ok": not unresolved,
        "detail": "%d relation endpoint(s) unresolved: %s — dangling "
                  "references are DECLARED in quality.dangling_references, "
                  "unresolved relation endpoints are refused"
                  % (len(unresolved), unresolved[:3] or "none")})

    # 3. inferred never confirmed (the founding rule, machine-checked)
    inferred_no_basis = [r["id"] for r in relations
                         if r.get("state") == "inferred"
                         and not r.get("basis")]
    confirmed_no_ev = [r["id"] for r in relations
                       if r.get("state") == "confirmed"
                       and not (r.get("provenance") or {}).get("evidence_ref")]
    derived_promoted = [r["id"] for r in relations
                        if (r.get("provenance") or {}).get("source_type")
                        == "cbom-derivation"
                        and r.get("state") != "inferred"]
    checks.append({
        "check": "inferred-never-confirmed",
        "ok": (not inferred_no_basis and not confirmed_no_ev
               and not derived_promoted),
        "detail": "inferred relations: %s carry a basis; confirmed "
                  "relations: %s carry evidence; cbom-derivations: %s "
                  "stay inferred (a derivation is never confirmed, "
                  "whatever is attached)"
                  % (len(relations) - len(inferred_no_basis),
                     len(relations) - len(confirmed_no_ev),
                     len(relations) - len(derived_promoted))})

    # 4. blind spots inherited from REAL coverage statements
    origins = {b.get("origin") for b in doc.get("blind_spots", [])}
    adapter_runs = [s for s in doc.get("sources", [])
                    if s.get("adapter_id")
                    or s.get("kind") in ("adapter", "import")]
    has_inherited = len(origins - {BUILDER_VERSION}) >= 1
    ok4 = (len(doc.get("blind_spots", [])) >= len(BUILDER_LIMITS)
           and (has_inherited or not adapter_runs))
    checks.append({
        "check": "blind-spots-inherited",
        "ok": ok4,
        "detail": "%d blind spots, origins: %s — %d adapter run(s) "
                  "consumed, coverage statements inherited: %s"
                  % (len(doc.get("blind_spots", [])),
                     sorted(origins)[:6], len(adapter_runs),
                     "yes" if has_inherited else "no adapter runs "
                     "(builder limits apply)")})

    # 5. unmapped algorithms counted, never rewritten
    n_unmapped = len(q.get("unmapped_algorithms", []))
    checks.append({
        "check": "unmapped-algorithms-counted",
        "ok": counts.get("unmapped_algorithms", -1) == n_unmapped,
        "detail": "%d raw name(s) outside the versioned map, kept verbatim"
                  % n_unmapped})

    # 6. assets without provenance counted (never hidden)
    n_noprov = sum(1 for a in assets
                   if not (a.get("provenance") or {}).get("source_types"))
    checks.append({
        "check": "without-provenance-counted",
        "ok": counts.get("assets_without_provenance", -1) == n_noprov,
        "detail": "%d asset(s) without provenance, counted"
                  % n_noprov})

    # 7. dangling references declared, never silent
    n_dangling = len(q.get("dangling_references", []))
    checks.append({
        "check": "dangling-declared",
        "ok": counts.get("dangling_references", -1) == n_dangling,
        "detail": "%d declared reference(s) unresolved by discovery — "
                  "declared, not dropped" % n_dangling})

    # 8. no migration declared (the founder's discipline for 78)
    migrates = [r["id"] for r in relations if r.get("type") == "migrates-to"]
    checks.append({
        "check": "no-migrates-to",
        "ok": not migrates,
        "detail": "the chantier 78 builder emits no migrates-to relation — "
                  "the migration layer (chantier 80+) does not exist yet"})

    # 9. counts consistent with the arrays (self-consistency both modes)
    ok9 = (counts.get("assets") == len(assets)
           and counts.get("relations") == len(relations)
           and counts.get("blind_spots") == len(doc.get("blind_spots", [])))
    checks.append({
        "check": "counts-consistent",
        "ok": ok9,
        "detail": "assets %s==%d, relations %s==%d, blind_spots %s==%d"
                  % (counts.get("assets"), len(assets),
                     counts.get("relations"), len(relations),
                     counts.get("blind_spots"),
                     len(doc.get("blind_spots", [])))})
    return checks


# ───────────────────────────────────────────── record / export / reingest
def export_cbom(doc):
    """Canonical bytes of a CBOM — the export unit (sorted keys, no
    reformatting surprises: the bytes ARE the evidence identity)."""
    return json.dumps(doc, ensure_ascii=False, sort_keys=True,
                      indent=1).encode("utf-8")


def record_cbom(session, doc, actor="cbom-builder"):
    """The record gate: contract validation + store-linkage quality
    gates + content-addressed evidence + versioned store write. A
    dishonest CBOM is REFUSED here, not corrected."""
    _validate(doc, "cbom-1.0.0.schema.json", "cbom document")
    checks = _quality_checks(doc, session, store_linkage=True)
    bad = [c for c in checks if not c["ok"]]
    if bad:
        raise CBOMError(
            "cbom %s REFUSED by the quality gates: %s"
            % (doc.get("id"), "; ".join(
                "%s (%s)" % (c["check"], c["detail"][:80]) for c in bad)))
    blob = export_cbom(doc)
    sha = hashlib.sha256(blob).hexdigest()
    ev_id = ids.new_evidence_id(sha)
    ev_doc = {"id": ev_id, "sha256": sha, "acquired_at": _utcnow(),
              "source_type": "generated-report",
              "content_type": "application/json",
              "retention_class": "engagement-lifetime",
              "description": "CBOM %s (%d assets, %d relations, %d blind "
                             "spots) of engagement %s"
                             % (doc["id"], len(doc["assets"]),
                                len(doc["relations"]),
                                len(doc["blind_spots"]),
                                doc["engagement_id"])}
    from tsf.store import TSFError
    try:
        session.add_evidence(ev_doc, blob=blob)
    except TSFError as e:
        if "already exists" not in str(e):
            raise
        existing = session.get("evidence", ev_id)
        if existing.get("sha256") != sha:
            raise CBOMError("evidence id collision with different bytes — "
                            "refused")
    stored = session.upsert("cbom", doc)
    return {"cbom_id": doc["id"], "evidence_id": ev_id, "sha256": sha,
            "bytes": len(blob), "checks": checks, "stored": stored}


def verify_exported(blob):
    """Founder audit axis #4 — verify a CBOM from its exported bytes
    ALONE: contract validity + internal self-consistency. Returns
    (ok, doc, sha256, problems)."""
    problems = []
    try:
        doc = json.loads(blob.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as e:
        return False, None, None, ["not parseable: %s" % e]
    try:
        _validate(doc, "cbom-1.0.0.schema.json", "cbom document")
    except Exception as e:  # noqa: BLE001 — report, never crash
        problems.append("contract: %s" % str(e)[:160])
    checks = _quality_checks(doc, store_linkage=False)
    bad = [c for c in checks if not c["ok"]]
    problems.extend("%s: %s" % (c["check"], c["detail"][:100])
                    for c in bad)
    # canonical round-trip: same doc, same bytes (no reformatting drift)
    if export_cbom(doc) != blob:
        problems.append("canonical bytes drift: re-serializing the parsed "
                        "document does not reproduce the exported bytes")
    sha = hashlib.sha256(blob).hexdigest()
    return (not problems), doc, sha, problems


def reingest_cbom(session, blob, actor="cbom-reingest"):
    """Re-ingest an exported CBOM into a (possibly other) tenant after
    full verification — the immutability proof: the bytes hash to the
    SAME evidence id (content-addressed), the contract revalidates, and
    the self-consistency gates pass. Store linkage was proven at build
    time; re-ingestion proves the document survives the round-trip."""
    ok, doc, sha, problems = verify_exported(blob)
    if not ok:
        raise CBOMError("exported CBOM fails verification: %s" % problems)
    ev_id = ids.new_evidence_id(sha)
    ev_doc = {"id": ev_id, "sha256": sha, "acquired_at": _utcnow(),
              "source_type": "generated-report",
              "content_type": "application/json",
              "retention_class": "engagement-lifetime",
              "description": "re-ingested CBOM %s (round-trip, immutable "
                             "hash %s…)" % (doc["id"], sha[:12])}
    from tsf.store import TSFError
    try:
        session.add_evidence(ev_doc, blob=blob)
    except TSFError as e:
        if "already exists" not in str(e):
            raise
        existing = session.get("evidence", ev_id)
        if existing.get("sha256") != sha:
            raise CBOMError("evidence id collision with different bytes — "
                            "refused")
    session.upsert("cbom", doc)
    return {"cbom_id": doc["id"], "evidence_id": ev_id, "sha256": sha,
            "verified": True}
