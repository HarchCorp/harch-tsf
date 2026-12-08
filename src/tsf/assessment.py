"""tsf.assessment — the chantier 79 Assessment layer (ADR-T010).

The founder's verdict on 78 set the frontier: the Assessment must be a
REAL analysis and decision process, not a report generated from the CBOM
— « passer de “voici ce que nous avons découvert” à “voici ce que cela
signifie pour votre organisation, pourquoi cela compte et ce qu'il
faudrait faire ensuite” ». Six transformations (exposure, risk,
dependencies, PQC readiness, justified prioritization, five-section
report) and FIVE confusions the machine must refuse to make:

  1. missing discovery != absent exposure — the unknown-exposure zone
     INHERITS the CBOM blind spots; a non-discovered asset is never
     counted 'not exposed';
  2. an inferred relation != a confirmed dependency — impact states are
     inherited from the CBOM edge states (confirmed -> evidence_ref,
     potential -> basis), never promoted;
  3. a detected algorithm != a demonstrated vulnerability — exposure
     classes are PUBLISHED properties of the algorithm families (NIST IR
     8547 classes projected on the 78 normalization map), never exploit
     claims; no field of this document ever says vulnerability;
  4. a computed priority != a validated business decision — every
     priority is born decision_status 'computed'; 'validated' requires
     the human passage (request -> settle), and a doc arriving with a
     directly-'validated' priority is REFUSED at the record gate;
  5. a migration recommendation != a performed migration —
     recommendations carry status 'recommended', the 79 emits NO
     migrates-to (the migration layer, chantier 80+, does not exist),
     and nothing is 'accomplished' because a plan exists.

The assessment consumes a RECORDED CBOM (by id — discovery 77 ->
CBOM 78 -> assessment 79, stratified; it never re-observes, it
inherits). Determinism: the score is a pure function of the observed
factors; the queue is totally ordered by (score, asset_id).

What this layer does NOT prove (conserved from the founder's verdict on
78): real-client operation — results stay bounded to the fixtures and
the laboratory dataset.
"""
import hashlib
import json
import re
import time

from tsf import ids
from tsf.discovery import _validate  # the shared fail-closed gate

ASSESSOR_VERSION = "assessment-engine-1.0.0"

# ─────────────────────────────────────────────────── versioned exposure map
# CBOM normalization family (chantier 78) -> exposure class. Published
# algorithm-family properties (NIST IR 8547 classes) — NEVER an exploit
# claim about the client estate. A family outside this map is
# 'unclassified' — never guessed.
EXPOSURE_BY_FAMILY = {
    # public-key families: Shor-exposed (published property)
    "asymmetric": "quantum-exposed",      # RSA, EC, ECDSA, DSA, Ed25519…
    "key-exchange": "quantum-exposed",    # DH, DHE, ECDHE, X25519…
    "signature": "quantum-exposed",      # any public-key signature family
    "jwt-signature": "quantum-exposed",  # RS*/ES*/PS* — RSA/EC inside
    # post-quantum present on the estate
    "kem": "quantum-resistant-present",   # ML-KEM
    # classical weaknesses (not quantum-specific, still deprecated)
    "legacy-hash": "legacy-deprecated",   # SHA-1, MD5
    "legacy-symmetric": "legacy-deprecated",  # 3DES, DES
    # quantum-safe per published guidance (Grover halves, margins hold)
    "hash": "quantum-safe",               # SHA-2, SHA-3
    "symmetric": "quantum-safe",          # AES, ChaCha20
    "mac": "quantum-safe",                # HMAC, Poly1305
    "jwt-authentication": "quantum-safe", # HS* — HMAC inside
    "random": "quantum-safe",             # CSPRNG
    # the honest unknowns
    "library": "unclassified",             # what a library does inside is
    # a declared lockfile-adapter blind spot — never guessed here
    "protocol": "unclassified",           # negotiated crypto unknown
    "unclassified": "unclassified",
}

# published minimum parameter sizes for the exposed public-key families
# (NIST IR 8547 alignment; parity with the engine risk KB min_ok)
PUBLISHED_KEY_MINIMUMS = {
    "RSA": 2048, "EC": 256, "ECDSA": 256, "DSA": 2048,
    "Ed25519": 256, "Ed448": 456, "DH": 2048,
    "RS256": 2048, "RS384": 2048, "RS512": 2048,
    "ES256": 256, "ES384": 384, "ES512": 521,
    "PS256": 2048, "PS384": 2048, "PS512": 2048,
}

# harvest-now-decrypt-later window: data protected today with a
# quantum-exposed family that must stay confidential beyond this year
# is harvest-relevant (a PUBLISHED projection, not a demonstrated attack).
CRQS_WINDOW_START = 2030

# factor weights (versioned, deterministic — same factors, same score)
FACTOR_WEIGHTS = {
    "f-exposure-class": 30,
    "f-key-size-below-published-minimum": 25,
    "f-confidentiality-horizon-beyond-crqs-window": 20,
    "f-lifecycle-deprecated": 10,
    "f-business-criticality-high": 10,
    "f-confirmed-dependency-breadth": 5,
    "f-unclassified-family": 15,
}
PRIORITY_CAP = 100

# the assessor's OWN declared method limits — the assessment layer has
# blind spots too, and says which (the chantier 77/78 rule, extended to
# the analysis layer; these go into report.limitations verbatim)
ASSESSOR_LIMITS = (
    {"limitation": "exposure-map-bounded",
     "detail": "exposure classes come from the versioned family map "
               "(assessment-engine-1.0.0); a family outside it stays "
               "'unclassified' — never guessed."},
    {"limitation": "score-deterministic-bounded",
     "detail": "the priority score is a pure function of the observed "
               "factors (weights versioned with the assessor); it ranks "
               "exposure, it does not measure business impact."},
    {"limitation": "no-client-environment",
     "detail": "analysis runs over the laboratory CBOM fixtures and "
               "dataset — no real client estate is proven (founder's "
               "reserve on 78, conserved)."},
    {"limitation": "impact-one-hop",
     "detail": "impact propagation follows the CBOM relations one hop "
               "from each exposed asset; multi-hop blast radius is the "
               "risk-intelligence layer (chantier 80+)."},
    {"limitation": "no-vulnerability-claims",
     "detail": "an exposure class is a published algorithm-family "
               "property; NO field of this document claims a "
               "demonstrated vulnerability on the estate."},
)

# lifecycle values that raise the rotation factor
_DEPRECATED_LIFECYCLE = ("deprecated", "retired")

# the business-criticality threshold raising the factor
CRITICALITY_HIGH = 4

# fields that carry impact evidence, by impact state (the discipline)
_IMPACT_FIELDS = {
    "confirmed": "evidence_ref",
    "potential": "basis",
}


class AssessmentError(Exception):
    """Refusal raised by the assessment builder / anti-confusion gates."""


def _utcnow():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


# ───────────────────────────────────────────────── livrable 1 : exposure
def _exposure_entry(asset):
    """(entry) — the exposure class of ONE CBOM asset, derived from its
    family, never guessed. Assets without algorithm stay
    'not-assessable' (an endpoint is not an algorithm)."""
    family = asset.get("family")
    if not family or not asset.get("algorithm"):
        return {
            "asset_id": asset["id"],
            "kind": asset.get("kind", ""),
            "exposure_class": "not-assessable",
            "basis": "no algorithm/family observed on the CBOM entry",
        }
    klass = EXPOSURE_BY_FAMILY.get(family, "unclassified")
    entry = {
        "asset_id": asset["id"],
        "kind": asset.get("kind", ""),
        "algorithm": asset.get("algorithm"),
        "family": family,
        "exposure_class": klass,
        "basis": "family:%s (CBOM %s normalization, published class)"
                 % (family, asset.get("algorithm")),
    }
    return entry


def _exposure(cbom):
    """Livrable 1 — one entry per CBOM asset (exactly), classes counted,
    and the unknown zone INHERITED verbatim from the CBOM blind spots
    (anti-confusion wall #1: a non-discovered asset is never counted
    'not exposed')."""
    entries = [_exposure_entry(a) for a in cbom.get("assets", [])]
    classes = {}
    for e in entries:
        classes[e["exposure_class"]] = \
            classes.get(e["exposure_class"], 0) + 1
    unknown = [{"origin": b["origin"], "detail": b["detail"]}
               for b in cbom.get("blind_spots", [])]
    return {
        "entries": sorted(entries, key=lambda e: e["asset_id"]),
        "classes": classes,
        "unknown_exposure": unknown,
    }


# ───────────────────────────────────────────────────── livrable 2 : risk
def _risk_factors(asset, entry, confirmed_breadth):
    """The traceable factors of ONE exposed asset — each observed on the
    CBOM entry (basis cites it), none invented, none claiming a
    vulnerability."""
    factors = [{
        "code": "f-exposure-class",
        "detail": "exposure class %s (published family property of %s)"
                  % (entry["exposure_class"], entry.get("algorithm", "?")),
        "observed": entry["exposure_class"],
        "basis": "asset:%s family=%s" % (asset["id"], entry.get("family")),
    }]
    kmin = PUBLISHED_KEY_MINIMUMS.get(asset.get("algorithm"))
    if kmin and asset.get("key_size") is not None \
            and asset["key_size"] < kmin:
        factors.append({
            "code": "f-key-size-below-published-minimum",
            "detail": "key_size %d < published minimum %d for %s"
                      % (asset["key_size"], kmin, asset["algorithm"]),
            "observed": "key_size %d < %d"
                        % (asset["key_size"], kmin),
            "basis": "asset:%s key_size=%d" % (asset["id"],
                                              asset["key_size"]),
        })
    horizon = asset.get("confidentiality_horizon")
    if isinstance(horizon, int) and horizon > CRQS_WINDOW_START:
        factors.append({
            "code": "f-confidentiality-horizon-beyond-crqs-window",
            "detail": "confidentiality horizon %d beyond the CRQS window "
                      "(%d) — harvest-now-decrypt-later relevant data"
                      % (horizon, CRQS_WINDOW_START),
            "observed": "horizon %d > %d" % (horizon, CRQS_WINDOW_START),
            "basis": "asset:%s confidentiality_horizon=%d"
                     % (asset["id"], horizon),
        })
    if asset.get("lifecycle") in _DEPRECATED_LIFECYCLE:
        factors.append({
            "code": "f-lifecycle-deprecated",
            "detail": "lifecycle %s while still carried on the estate"
                      % asset["lifecycle"],
            "observed": "lifecycle %s" % asset["lifecycle"],
            "basis": "asset:%s lifecycle=%s" % (asset["id"],
                                                asset["lifecycle"]),
        })
    crit = asset.get("business_criticality")
    if isinstance(crit, int) and crit >= CRITICALITY_HIGH:
        factors.append({
            "code": "f-business-criticality-high",
            "detail": "business criticality %d/%d observed on the asset"
                      % (crit, 5),
            "observed": "criticality %d" % crit,
            "basis": "asset:%s business_criticality=%d"
                     % (asset["id"], crit),
        })
    if confirmed_breadth:
        factors.append({
            "code": "f-confirmed-dependency-breadth",
            "detail": "%d confirmed relation(s) carry the asset — "
                      "transformation blast radius" % confirmed_breadth,
            "observed": "%d confirmed edges" % confirmed_breadth,
            "basis": "CBOM relations of asset:%s (state confirmed)"
                     % asset["id"],
        })
    if entry["exposure_class"] == "unclassified":
        factors.append({
            "code": "f-unclassified-family",
            "detail": "family outside the versioned exposure map — the "
                      "unknown is ranked, not hidden",
            "observed": "unclassified",
            "basis": "asset:%s family=%s" % (asset["id"],
                                             entry.get("family")),
        })
    return factors


def _risk(cbom, exposure, confirmed_breadths):
    """Livrable 2 — analyses for the classes that carry analytical
    factors (exposed, deprecated, unclassified); each factor cites the
    observed basis. No field claims a demonstrated vulnerability."""
    by_id = {a["id"]: a for a in cbom.get("assets", [])}
    analyses = []
    for e in exposure["entries"]:
        if e["exposure_class"] not in ("quantum-exposed",
                                       "legacy-deprecated",
                                       "unclassified"):
            continue
        asset = by_id.get(e["asset_id"], {})
        factors = _risk_factors(asset, e,
                               confirmed_breadths.get(e["asset_id"], 0))
        if factors:
            analyses.append({
                "asset_id": e["asset_id"],
                "exposure_class": e["exposure_class"],
                "factors": factors,
            })
    return {"analyses": sorted(analyses, key=lambda x: x["asset_id"])}


# ───────────────────────────────────────── livrable 3 : dependencies
def _dependencies(cbom, exposure):
    """Livrable 3 — impact propagation over the CBOM relations, one hop
    from each exposed (quantum-exposed / legacy-deprecated /
    unclassified) asset. The impact state INHERITS the edge state
    (anti-confusion wall #2): confirmed edge -> confirmed impact with
    the edge's evidence_ref at the back; inferred edge -> potential
    impact with the derivation basis. Never conflated."""
    exposed = {e["asset_id"] for e in exposure["entries"]
               if e["exposure_class"] in ("quantum-exposed",
                                           "legacy-deprecated",
                                           "unclassified")}
    confirmed_breadths = {}
    impacts = []
    for rel in cbom.get("relations", []):
        f, t = rel["from"], rel["to"]
        root, other = (f, t) if f in exposed else \
            ((t, f) if t in exposed else (None, None))
        if root is None:
            continue
        if rel.get("state") == "confirmed":
            confirmed_breadths[root] = confirmed_breadths.get(root, 0) + 1
            impacts.append({
                "exposed_asset_id": root,
                "impacted_id": other,
                "impact": "confirmed",
                "evidence_ref": (rel.get("provenance") or {})
                .get("evidence_ref", ""),
                "chain": [rel.get("id") or "%s->%s" % (f, t)],
            })
        elif rel.get("state") == "inferred":
            impacts.append({
                "exposed_asset_id": root,
                "impacted_id": other,
                "impact": "potential",
                "basis": rel.get("basis", ""),
                "chain": [rel.get("id") or "%s->%s" % (f, t)],
            })
        # other states (declared/unknown/…) carry no impact claim yet
    return {"impacts": sorted(impacts, key=lambda i: (
        i["exposed_asset_id"], i["impacted_id"]))}, confirmed_breadths


# ─────────────────────────────────────── livrable 4 : PQC readiness
def _pqc_readiness(cbom, exposure):
    """Livrable 4 — symmetrical: the PQC capacities actually observed on
    the CBOM, AND the constraints that limit them. Each side carries a
    basis; neither is invented."""
    classes = exposure["classes"]
    q = cbom.get("quality", {}).get("counts", {})
    caps, cons = [], []

    pqc_assets = classes.get("quantum-resistant-present", 0)
    if pqc_assets:
        caps.append({
            "capability": "pqc-asset-present",
            "detail": "%d quantum-resistant asset(s) (kem family) "
                      "already observed on the estate" % pqc_assets,
            "basis": "exposure entries (family kem)",
        })
    qsafe = classes.get("quantum-safe", 0)
    if qsafe:
        caps.append({
            "capability": "quantum-safe-families",
            "detail": "%d asset(s) in quantum-safe families (hash, "
                      "symmetric, mac, random) — Grover margins hold"
                      % qsafe,
            "basis": "exposure entries (families hash/symmetric/mac/"
                     "random/jwt-authentication)",
        })
    exposed = classes.get("quantum-exposed", 0)
    if exposed:
        cons.append({
            "constraint": "quantum-exposed-estate",
            "detail": "%d asset(s) in public-key families exposed per "
                      "published NIST IR 8547 classes — transformation "
                      "scope" % exposed,
            "basis": "exposure entries (families asymmetric/"
                     "key-exchange/jwt-signature)",
        })
    unclass = classes.get("unclassified", 0)
    if unclass:
        cons.append({
            "constraint": "unclassified-families",
            "detail": "%d asset(s) outside the versioned exposure map — "
                      "libraries/protocols whose internals are a "
                      "declared blind spot" % unclass,
            "basis": "exposure entries (family library/protocol/"
                     "unclassified)",
        })
    dangling = q.get("dangling_references", 0)
    if dangling:
        cons.append({
            "constraint": "dangling-references",
            "detail": "%d declared reference(s) unresolved by discovery "
                      "— transformation scope is incomplete where they "
                      "sit" % dangling,
            "basis": "CBOM quality.dangling_references",
        })
    unmapped = q.get("unmapped_algorithms", 0)
    if unmapped:
        cons.append({
            "constraint": "unmapped-algorithms",
            "detail": "%d raw algorithm name(s) outside the 78 "
                      "normalization map — kept verbatim, never guessed"
                      % unmapped,
            "basis": "CBOM quality.unmapped_algorithms",
        })
    return {"capabilities": caps, "constraints": cons}


# ─────────────────────────────────────── livrable 5 : prioritisation
def _score_of(factors):
    return min(PRIORITY_CAP, sum(FACTOR_WEIGHTS[f["code"]]
                                 for f in factors))


def _priorities(risk):
    """Livrable 5 — deterministic score (pure function of the observed
    factors, cap 100), total order by (score desc, asset_id asc), the
    justification IS the factor chain, and every priority is BORN
    'computed' (anti-confusion wall #4)."""
    out = []
    for a in risk["analyses"]:
        out.append({
            "asset_id": a["asset_id"],
            "score": _score_of(a["factors"]),
            "justification": [f["code"] for f in a["factors"]],
            "decision_status": "computed",
        })
    out.sort(key=lambda p: (-p["score"], p["asset_id"]))
    return out


# ───────────────────────────────────────────── livrable 6 : report
def _report(cbom, exposure, risk, deps, pqc, priorities):
    """Livrable 6 — the five mandatory sections. The limitations INHERIT
    the CBOM blind spots verbatim (the assessment knows what it does not
    know) PLUS the assessor's own method limits."""
    classes = exposure["classes"]
    n_assets = len(exposure["entries"])
    n_unknown = len(exposure["unknown_exposure"])
    impacts = deps["impacts"]
    n_conf = sum(1 for i in impacts if i["impact"] == "confirmed")
    n_pot = sum(1 for i in impacts if i["impact"] == "potential")
    origins = sorted({u["origin"] for u in exposure["unknown_exposure"]})

    conclusions = [
        "%d CBOM asset(s) assessed: %d quantum-exposed, %d "
        "legacy-deprecated, %d quantum-resistant-present, %d "
        "quantum-safe, %d unclassified, %d not-assessable."
        % (n_assets, classes.get("quantum-exposed", 0),
           classes.get("legacy-deprecated", 0),
           classes.get("quantum-resistant-present", 0),
           classes.get("quantum-safe", 0),
           classes.get("unclassified", 0),
           classes.get("not-assessable", 0)),
        "Top exposure queue: %s." % ("; ".join(
            "%s (score %d, %s)" % (p["asset_id"], p["score"],
                                   ", ".join(p["justification"][:3]))
            for p in priorities[:3]) or "no exposed asset"),
        "%d confirmed impact(s) + %d potential impact(s) over the "
        "consumed relations — the potential ones lean on inferred "
        "relations and are never presented as confirmed dependencies."
        % (n_conf, n_pot),
        "PQC readiness: %d capacity(ies) observed, %d constraint(s) "
        "declared — the estate carries %s."
        % (len(pqc["capabilities"]), len(pqc["constraints"]),
           "some quantum-resistant capacity" if pqc["capabilities"]
           else "no quantum-resistant asset"),
        "%d unknown-exposure zone(s) inherited from the CBOM blind spots "
        "— non-discovered is not non-exposed." % n_unknown,
    ]

    evidence = []
    for s in cbom.get("sources", []):
        evidence.append("run:%s (%s %s)" % (s["run_id"], s["kind"],
                                            s.get("version", "?")))
    evidence.extend(sorted({i["evidence_ref"] for i in impacts
                            if i["impact"] == "confirmed"})[:5])
    evidence.append("CBOM %s (consumed, blind spots inherited)"
                    % cbom["id"])

    limitations = ["inherited from CBOM %s: %s — %s"
                  % (cbom["id"], b["origin"], b["detail"])
                  for b in cbom.get("blind_spots", [])]
    limitations.extend("assessor method limit: %s — %s"
                       % (l["limitation"], l["detail"])
                       for l in ASSESSOR_LIMITS)

    uncertainties = []
    if n_unknown:
        uncertainties.append(
            "%d unknown-exposure zone(s) (origins: %s) — assets NOT "
            "discovered cannot be counted non-exposed"
            % (n_unknown, ", ".join(origins[:6])))
    if n_pot:
        uncertainties.append(
            "%d potential impact(s) rest on inferred relations (name "
            "joins, path joins) — chains, not confirmed dependencies"
            % n_pot)
    if classes.get("unclassified", 0):
        uncertainties.append(
            "%d asset(s) in unclassified families (libraries, "
            "protocols) — their internals are a declared adapter blind "
            "spot" % classes["unclassified"])
    for c in pqc["constraints"]:
        if c["constraint"] == "dangling-references":
            uncertainties.append(
                "declared references unresolved by discovery — "
                "transformation scope incomplete where they sit")

    recommendations = []
    for p in priorities[:3]:
        rec_why = ("score %d from %s — exposure, not a demonstrated "
                   "vulnerability; decision status computed (the "
                   "business call stays human)"
                   % (p["score"], ", ".join(p["justification"])))
        recommendations.append({
            "what": "Assess transformation options for %s"
                    % p["asset_id"],
            "why": rec_why,
            "status": "recommended",
        })
    small_keys = [a for a in risk["analyses"]
                  if any(f["code"] ==
                         "f-key-size-below-published-minimum"
                         for f in a["factors"])]
    if small_keys:
        recommendations.append({
            "what": "Rotate the %d asset(s) below published key-size "
                    "minimums" % len(small_keys),
            "why": "f-key-size-below-published-minimum observed on the "
                   "CBOM entries — classical weakness independent of "
                   "any quantum timeline",
            "status": "recommended",
        })
    if pqc["capabilities"]:
        recommendations.append({
            "what": "Pilot the transformation on the quantum-resistant "
                    "capacity already present",
            "why": "capacity observed on the estate (kem family) — build "
                   "from what exists before migrating the exposed core",
            "status": "recommended",
        })
    return {
        "conclusions": conclusions,
        "evidence": evidence[:16],
        "limitations": limitations,
        "uncertainties": uncertainties,
        "recommendations": recommendations,
    }


# ─────────────────────────────────────────────────────── build (79 core)
def build_assessment(session, cbom_id, generated_at=None):
    """Build the assessment of a RECORDED CBOM (by id — the layer is
    stratified: discovery 77 -> CBOM 78 -> assessment 79; it inherits,
    it never re-observes). Fail-closed: contract validation + every
    anti-confusion gate must pass before the doc leaves this function.
    """
    ts = generated_at or _utcnow()
    try:
        cbom = session.get("cbom", cbom_id)
    except Exception as e:  # store raises its own errors
        raise AssessmentError("CBOM %s not found in the tenant store — "
                              "an assessment never invents its input: %s"
                              % (cbom_id, e))
    if not cbom.get("blind_spots"):
        raise AssessmentError(
            "CBOM %s declares no blind spot — a CBOM without blind spot "
            "is invalid (78), and an assessment over it would claim "
            "knowledge it does not have" % cbom_id)

    exposure = _exposure(cbom)
    deps, confirmed_breadths = _dependencies(cbom, exposure)
    risk = _risk(cbom, exposure, confirmed_breadths)
    pqc = _pqc_readiness(cbom, exposure)
    priorities = _priorities(risk)
    report = _report(cbom, exposure, risk, deps, pqc, priorities)

    asm_id = "asm_%s" % hashlib.sha1(
        ("\x00".join([cbom_id, ASSESSOR_VERSION,
                      cbom.get("engagement_id", "")])
         ).encode("utf-8")).hexdigest()[:10]

    imp_by_state = {}
    for i in deps["impacts"]:
        imp_by_state[i["impact"]] = imp_by_state.get(i["impact"], 0) + 1

    doc = {
        "id": asm_id,
        "engagement_id": cbom["engagement_id"],
        "cbom_id": cbom_id,
        "generated_at": ts,
        "assessor": ASSESSOR_VERSION,
        "exposure": exposure,
        "risk": risk,
        "dependencies": deps,
        "pqc_readiness": pqc,
        "priorities": priorities,
        "report": report,
        "quality": {
            "counts": {
                "cbom_assets": len(cbom.get("assets", [])),
                "exposure_entries": len(exposure["entries"]),
                "exposure_classes": exposure["classes"],
                "unknown_exposure": len(exposure["unknown_exposure"]),
                "risk_analyses": len(risk["analyses"]),
                "impacts": len(deps["impacts"]),
                "impacts_by_state": imp_by_state,
                "priorities": len(priorities),
                "recommendations": len(report["recommendations"]),
            },
            "checks": [],
        },
        "notes": "chantier 79 assessment of CBOM %s: %d asset(s) "
                 "assessed, %d impact(s) (%d confirmed / %d potential), "
                 "unknown zone inherited (%d blind spot origin(s))"
                 % (cbom_id, len(exposure["entries"]),
                    len(deps["impacts"]), n_conf_pub(deps),
                    imp_by_state.get("potential", 0),
                    len({u["origin"] for u in exposure["unknown_exposure"]})),
    }
    doc["quality"]["checks"] = _quality_checks(
        doc, session, cbom, store_linkage=True)
    _validate(doc, "assessment-1.0.0.schema.json", "assessment document")
    bad = [c for c in doc["quality"]["checks"] if not c["ok"]]
    if bad:
        raise AssessmentError(
            "anti-confusion gates failed at build: %s"
            % "; ".join(c["check"] for c in bad))
    return doc


def n_conf_pub(deps):
    return sum(1 for i in deps["impacts"] if i["impact"] == "confirmed")


# ───────────────────────────────────── the five anti-confusion gates
def _iter_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _iter_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _iter_keys(v)


def _cbom_relations_index(cbom):
    """(from, to) -> relation — the edges the impacts must lean on."""
    idx = {}
    for r in cbom.get("relations", []):
        idx[(r["from"], r["to"])] = r
        idx[(r["to"], r["from"])] = r
    return idx


def _quality_checks(doc, session=None, cbom=None, store_linkage=False):
    """The EXECUTABLE anti-confusion gates — the five walls of the
    founder's verdict on 78, machine-checked. store_linkage=True
    (build/record): the consumed CBOM is verified in the STORE. False
    (verify/re-ingest): self-consistency from the bytes alone."""
    checks = []
    q = doc.get("quality", {})
    counts = q.get("counts", {})
    exposure = doc.get("exposure", {})

    # 1. the consumed CBOM exists (the assessment never invents input)
    if store_linkage and session is not None:
        try:
            session.get("cbom", doc.get("cbom_id"))
            found = True
        except Exception:
            found = False
        checks.append({
            "check": "cbom-consumed-exists",
            "ok": found,
            "detail": "CBOM %s %s in the tenant store"
                      % (doc.get("cbom_id"),
                         "found" if found else "NOT FOUND — the "
                         "assessment invents its input")})
    else:
        checks.append({
            "check": "cbom-consumed-exists",
            "ok": True,
            "detail": "self-consistency mode: store linkage proven at "
                      "build/record time"})

    # 2. exposure covers the CBOM assets EXACTLY (anti-invention)
    entries = exposure.get("entries", [])
    entry_ids = [e["asset_id"] for e in entries]
    cbom_ids = [a["id"] for a in (cbom or {}).get("assets", [])]
    if store_linkage and cbom is not None:
        missing = set(cbom_ids) - set(entry_ids)
        extra = set(entry_ids) - set(cbom_ids)
        ok2 = not missing and not extra and \
            len(entry_ids) == len(set(entry_ids))
        checks.append({
            "check": "exposure-covers-cbom-assets",
            "ok": ok2,
            "detail": "%d entry(ies) for %d CBOM asset(s)%s"
                      % (len(entry_ids), len(cbom_ids),
                         "; MISSING: %s; EXTRA: %s" % (
                             sorted(missing)[:3], sorted(extra)[:3])
                         if not ok2 else "")})
    else:
        ok2 = len(entry_ids) == len(set(entry_ids))
        checks.append({
            "check": "exposure-covers-cbom-assets",
            "ok": ok2,
            "detail": "self-consistency: %d entries, %d distinct ids"
                      % (len(entry_ids), len(set(entry_ids)))})

    # 3. the unknown zone is INHERITED (missing discovery != absent
    # exposure) — verbatim projection of the CBOM blind spots
    unknown = exposure.get("unknown_exposure", [])
    cbom_blinds = (cbom or {}).get("blind_spots", []) \
        if cbom is not None else None
    if cbom_blinds is not None:
        proj = {(b["origin"], b["detail"]) for b in cbom_blinds}
        got = {(u["origin"], u["detail"]) for u in unknown}
        ok3 = proj == got and len(unknown) >= 1
        checks.append({
            "check": "unknown-exposure-inherited",
            "ok": ok3,
            "detail": "%d inherited zone(s) for %d CBOM blind spot(s) — "
                      "an empty unknown zone while the CBOM declares "
                      "blind spots is REFUSED"
                      % (len(unknown), len(cbom_blinds))})
    else:
        ok3 = len(unknown) >= 1
        checks.append({
            "check": "unknown-exposure-inherited",
            "ok": ok3,
            "detail": "self-consistency: %d unknown zone(s) declared"
                      % len(unknown)})

    # 4. impacts inherit the edge states (inferred never confirmed)
    impacts = doc.get("dependencies", {}).get("impacts", [])
    idx = _cbom_relations_index(cbom) if cbom is not None else {}
    bad_impacts = []
    for i in impacts:
        rel = idx.get((i["exposed_asset_id"], i["impacted_id"]))
        if i["impact"] == "confirmed":
            if not i.get("evidence_ref"):
                bad_impacts.append(i["impacted_id"])
            elif rel is not None and rel.get("state") != "confirmed":
                bad_impacts.append(i["impacted_id"])
            elif rel is not None and (rel.get("provenance") or {}) \
                    .get("evidence_ref") != i.get("evidence_ref"):
                bad_impacts.append(i["impacted_id"])
        elif i["impact"] == "potential":
            if not i.get("basis"):
                bad_impacts.append(i["impacted_id"])
            elif rel is not None and rel.get("state") != "inferred":
                bad_impacts.append(i["impacted_id"])
        else:
            bad_impacts.append(i["impacted_id"])
    suffix4 = ("; BAD: %s" % bad_impacts[:3]) if bad_impacts else ""
    checks.append({
        "check": "impacts-inherit-edge-states",
        "ok": not bad_impacts,
        "detail": "%d impact(s): confirmed ones carry evidence_refs "
                  "matching confirmed CBOM edges; potential ones carry "
                  "the inferred basis — never conflated%s"
                  % (len(impacts), suffix4)})

    # 5. no vulnerability vocabulary (detected != demonstrated)
    vocab = [k for k in _iter_keys(doc)
             if "vulnerab" in str(k).lower()]
    bad_values = [e["exposure_class"] for e in entries
                  if "vulnerab" in str(e.get("exposure_class", "")).lower()]
    ok5 = not vocab and not bad_values
    checks.append({
        "check": "no-vulnerability-vocabulary",
        "ok": ok5,
        "detail": "exposure classes are published algorithm-family "
                  "properties — no field ever claims a demonstrated "
                  "vulnerability%s"
                  % ("; FOUND: %s" % (vocab + bad_values)[:3]
                     if (vocab or bad_values) else "")})

    # 6. priorities are computed (not validated) + deterministic scores
    priorities = doc.get("priorities", [])
    by_analysis = {a["asset_id"]: a
                   for a in doc.get("risk", {}).get("analyses", [])}
    bad_pr = [p["asset_id"] for p in priorities
              if p.get("decision_status") != "computed"]
    wrong_score = [p["asset_id"] for p in priorities
                   if p["asset_id"] in by_analysis
                   and p.get("score") != _score_of(
                       by_analysis[p["asset_id"]]["factors"])]
    ok6 = not bad_pr and not wrong_score
    if bad_pr or wrong_score:
        suffix6 = ("; BAD: %s; WRONG SCORES: %s"
                   % (bad_pr[:3], wrong_score[:3]))
    else:
        suffix6 = ""
    checks.append({
        "check": "priorities-computed",
        "ok": ok6,
        "detail": "%d priority(ies), all decision_status 'computed' with "
                  "deterministic scores — validation is a human "
                  "passage%s"
                  % (len(priorities), suffix6)})

    # 7. recommendations are recommended only (a plan is not a done
    # migration) + no migrates-to anywhere in this document
    recs = doc.get("report", {}).get("recommendations", [])
    bad_rec = [r["what"] for r in recs
               if r.get("status") != "recommended"]
    # the gates themselves DESCRIBE the rule (their detail text names
    # 'migrates-to') — probe the document WITHOUT the checks array
    probe = {k: val for k, val in doc.items() if k != "quality"}
    probe["quality"] = {"counts": doc.get("quality", {}).get("counts", {})}
    has_migrates = "migrates-to" in json.dumps(probe, ensure_ascii=False)
    ok7 = not bad_rec and not has_migrates
    if bad_rec:
        suffix7 = "; BAD: %s" % bad_rec[:2]
    elif has_migrates:
        suffix7 = "; MIGRATES-TO PRESENT"
    else:
        suffix7 = ""
    checks.append({
        "check": "recommendations-recommended-only",
        "ok": ok7,
        "detail": "%d recommendation(s), status 'recommended', zero "
                  "migrates-to — the migration layer (80+) does not "
                  "exist and a plan is not a performed migration%s"
                  % (len(recs), suffix7)})

    # 8. counts consistent with the arrays
    ok8 = (counts.get("cbom_assets") == len(cbom_ids if cbom is not None
                                             else entries)
           and counts.get("exposure_entries") == len(entries)
           and counts.get("unknown_exposure") == len(unknown)
           and counts.get("risk_analyses") == len(doc.get("risk", {})
                                                  .get("analyses", []))
           and counts.get("impacts") == len(impacts)
           and counts.get("priorities") == len(priorities)
           and counts.get("recommendations") == len(recs))
    checks.append({
        "check": "counts-consistent",
        "ok": ok8,
        "detail": "exposure %s==%d, impacts %s==%d, priorities %s==%d, "
                  "recommendations %s==%d"
                  % (counts.get("exposure_entries"), len(entries),
                     counts.get("impacts"), len(impacts),
                     counts.get("priorities"), len(priorities),
                     counts.get("recommendations"), len(recs))})
    return checks


# ─────────────────────────────── record / export / verify / re-ingest
def export_assessment(doc):
    """Canonical bytes of an assessment — the export unit (sorted keys,
    no reformatting surprises: the bytes ARE the evidence identity)."""
    return json.dumps(doc, ensure_ascii=False, sort_keys=True,
                      indent=1).encode("utf-8")


def record_assessment(session, doc, actor="assessment-engine"):
    """The record gate: contract validation + the five anti-confusion
    walls (store-linked) + content-addressed evidence + versioned store
    write. A dishonest assessment is REFUSED here, not corrected."""
    _validate(doc, "assessment-1.0.0.schema.json", "assessment document")
    try:
        cbom = session.get("cbom", doc.get("cbom_id"))
    except Exception as e:
        raise AssessmentError("CBOM %s not found — the assessment "
                              "invents its input: %s"
                              % (doc.get("cbom_id"), e))
    checks = _quality_checks(doc, session, cbom, store_linkage=True)
    bad = [c for c in checks if not c["ok"]]
    if bad:
        raise AssessmentError(
            "assessment %s REFUSED by the anti-confusion gates: %s"
            % (doc.get("id"), "; ".join(
                "%s (%s)" % (c["check"], c["detail"][:80])
                for c in bad)))
    blob = export_assessment(doc)
    sha = hashlib.sha256(blob).hexdigest()
    ev_id = ids.new_evidence_id(sha)
    ev_doc = {"id": ev_id, "sha256": sha, "acquired_at": _utcnow(),
              "source_type": "generated-report",
              "content_type": "application/json",
              "retention_class": "engagement-lifetime",
              "description": "Assessment %s (over CBOM %s: %d assets, "
                             "%d impacts) of engagement %s"
                             % (doc["id"], doc["cbom_id"],
                                doc["quality"]["counts"]
                                .get("exposure_entries", 0),
                                doc["quality"]["counts"]
                                .get("impacts", 0),
                                doc["engagement_id"])}
    from tsf.store import TSFError
    try:
        session.add_evidence(ev_doc, blob=blob)
    except TSFError as e:
        if "already exists" not in str(e):
            raise
        existing = session.get("evidence", ev_id)
        if existing.get("sha256") != sha:
            raise AssessmentError("evidence id collision with different "
                                  "bytes — refused")
    stored = session.upsert("assessment", doc)
    return {"assessment_id": doc["id"], "evidence_id": ev_id,
            "sha256": sha, "bytes": len(blob), "checks": checks,
            "stored": stored}


def verify_exported(blob):
    """Founder audit axis #4 — verify an assessment from its exported
    bytes ALONE: contract validity + internal self-consistency of the
    five walls. Returns (ok, doc, sha256, problems)."""
    problems = []
    try:
        doc = json.loads(blob.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as e:
        return False, None, None, ["not parseable: %s" % e]
    try:
        _validate(doc, "assessment-1.0.0.schema.json", "assessment "
                  "document")
    except Exception as e:  # noqa: BLE001 — report, never crash
        problems.append("contract: %s" % str(e)[:160])
    checks = _quality_checks(doc, store_linkage=False)
    bad = [c for c in checks if not c["ok"]]
    problems.extend("%s: %s" % (c["check"], c["detail"][:100])
                    for c in bad)
    if export_assessment(doc) != blob:
        problems.append("canonical bytes drift: re-serializing the "
                        "parsed document does not reproduce the "
                        "exported bytes")
    sha = hashlib.sha256(blob).hexdigest()
    return (not problems), doc, sha, problems


def reingest_assessment(session, blob, actor="assessment-reingest"):
    """Re-ingest an exported assessment into a (possibly other) tenant
    after full verification — the immutability proof (same bytes, same
    evidence id — content-addressed; the contract revalidates)."""
    ok, doc, sha, problems = verify_exported(blob)
    if not ok:
        raise AssessmentError("exported assessment fails verification: %s"
                              % problems)
    ev_id = ids.new_evidence_id(sha)
    ev_doc = {"id": ev_id, "sha256": sha, "acquired_at": _utcnow(),
              "source_type": "generated-report",
              "content_type": "application/json",
              "retention_class": "engagement-lifetime",
              "description": "re-ingested assessment %s (round-trip, "
                             "immutable hash %s…)"
                             % (doc["id"], sha[:12])}
    from tsf.store import TSFError
    try:
        session.add_evidence(ev_doc, blob=blob)
    except TSFError as e:
        if "already exists" not in str(e):
            raise
        existing = session.get("evidence", ev_id)
        if existing.get("sha256") != sha:
            raise AssessmentError("evidence id collision with different "
                                  "bytes — refused")
    session.upsert("assessment", doc)
    return {"assessment_id": doc["id"], "evidence_id": ev_id,
            "sha256": sha, "verified": True}


# ───────────────────────────── the human passage (wall #4's legal way)
def request_human_validation(session, asm_id, asset_id, requested_by):
    """computed -> requires-human-validation: the ONLY forward passage
    out of 'computed'. The audit trail records who asked."""
    doc = session.get("assessment", asm_id)
    pr = next((p for p in doc["priorities"] if p["asset_id"] == asset_id),
              None)
    if pr is None:
        raise AssessmentError("asset %s carries no priority in "
                              "assessment %s" % (asset_id, asm_id))
    if pr["decision_status"] != "computed":
        raise AssessmentError(
            "priority of %s is %s — only a computed priority can enter "
            "the human passage" % (asset_id, pr["decision_status"]))
    pr["decision_status"] = "requires-human-validation"
    pr["requested_by"] = requested_by[:64]
    return session.upsert("assessment", doc)


def settle_decision(session, asm_id, asset_id, validated_by, decision):
    """requires-human-validation -> validated|computed, BY A HUMAN. The
    settle refuses machine callerness: validated_by must be a person,
    not the assessor version — the founder's wall: a computed priority
    is never a validated business decision without the human passage."""
    if not validated_by or validated_by.strip().lower() \
            == ASSESSOR_VERSION:
        raise AssessmentError(
            "settling a business decision requires a human validator — "
            "the assessor %s cannot validate its own computation"
            % ASSESSOR_VERSION)
    if decision not in ("validated", "computed"):
        raise AssessmentError("decision must be 'validated' or "
                              "'computed' (returned to computation), "
                              "got %r" % decision)
    doc = session.get("assessment", asm_id)
    pr = next((p for p in doc["priorities"] if p["asset_id"] == asset_id),
              None)
    if pr is None:
        raise AssessmentError("asset %s carries no priority in "
                              "assessment %s" % (asset_id, asm_id))
    if pr["decision_status"] != "requires-human-validation":
        raise AssessmentError(
            "priority of %s is %s — only a priority in the human "
            "passage can be settled" % (asset_id, pr["decision_status"]))
    pr["decision_status"] = decision
    return session.upsert("assessment", doc)
