"""tsf.migration — the chantier 80 Multi-hop Dependency Intelligence &
Migration Foundations layer (ADR-T011).

The founder's verdict on 79 set the frontier: « passer de l'analyse
d'actifs à la compréhension de l'architecture et des conséquences de
sa transformation. » Five capabilities, and ONE rule: ne pas construire
prématurément un moteur qui prétend planifier et exécuter toutes les
migrations — the 80 builds FOUNDATIONS, never a migration engine.

The engine consumes a RECORDED assessment (by id — discovery 77 ->
CBOM 78 -> assessment 79 -> migration intelligence 80, stratified; it
inherits, it never re-observes) and its CBOM's relation graph:

  1. multi-hop propagation — the blast radius of each exposed source
     beyond the 79's one-hop, walk depth-bounded (the bound declared);
  2. dependency paths — every path EXPLICIT: each hop cites ITS real
     CBOM relation (id, endpoints, state, the edge's proof or basis at
     the back); the propagation READS the graph, it fabricates no edge;
  3. impact propagation without promotion — a path's state is its
     weakest edge's state (an inferred hop keeps the chain 'potential',
     inferred_hops >= 1); an impact is 'confirmed' ONLY when an
     entirely-confirmed path exists — never by accumulation;
  4. migration constraints — derived from OBSERVED facts only
     (exposure class, key size, horizon, unknown internals, dangling
     references, missing standardization, existing capacity), each
     with its observed basis; the constraint vocabulary is versioned
     with the engine;
  5. migration foundations — one consequence scenario per exposed
     source (its blast radius, activated constraints, inherited
     uncertainties, a PROPOSED target at the published-class level)
     and one proposed work package per scenario; statuses 'drafted' /
     'proposed' at birth, approval ONLY through the human passage
     (request -> settle), and the engine can never settle its own.

The SIX anti-confusion walls (machine-enforced, chantier 80):
  a. an uncertain chain stays uncertain (path state = weakest edge;
     impact confirmed only via an entirely-confirmed path — a promoted
     state is refused at the record gate, even with a fabricated proof);
  b. the propagation fabricates no relation (a hop citing a relation
     the CBOM does not carry is REFUSED);
  c. a scenario / a work package is never a performed migration (no
     execution vocabulary, no migrates-to ever — a proposed class is a
     proposal, not a migration; an approval is a human decision, not a
     delivery);
  d. the limitations inherit the CBOM blind spots AND the assessment
     method limits verbatim, plus the engine's own — the whole chain
     of what is not known travels to the migration layer;
  e. the 80 never contradicts the 79 (the one-hop impacts of the
     consumed assessment are preserved; a state upgrade only ever
     comes from a NEW entirely-confirmed multi-hop path, cited);
  f. a scenario with an uncertain blast radius declares its inherited
     uncertainties (the founder's rule: « une chaîne comportant une
     relation incertaine doit rester explicitement incertaine »).

What this layer does NOT prove (conserved): real-client operation —
results stay bounded to the fixtures and the laboratory dataset.
"""
import hashlib
import json
import time

from tsf import ids
from tsf.discovery import _validate  # the shared fail-closed gate
from tsf.assessment import (ASSESSOR_LIMITS, CRQS_WINDOW_START,
                            PUBLISHED_KEY_MINIMUMS)

MIGRATION_ENGINE_VERSION = "migration-intelligence-1.0.0"

# propagation bounds — declared, counted, never silent
DEFAULT_MAX_DEPTH = 4          # walks deeper than this are NOT seen
MAX_PATHS_PER_PAIR = 8         # paths kept per (source, reached) pair
MAX_PATHS_TOTAL = 2000         # global exploration guard (lab scale)

# the classes that propagate (the 79's own roots — same perimeter)
PROPAGATING_CLASSES = ("quantum-exposed", "legacy-deprecated",
                       "unclassified")

# ─────────────────────────────────────── versioned proposed-replacement map
# exposed family -> (proposed target CLASS, published basis). PROPOSAL
# level only: a class of replacement published for the family — never
# an implementation pin (algorithm version, parameters, library), never
# a decided migration, never a relation on the estate. A family outside
# this map gets NO proposed target — the scenario says investigate
# first. (FIPS 203 = ML-KEM, FIPS 204 = ML-DSA: published classes.)
PROPOSED_REPLACEMENTS = {
    "key-exchange": ("kem class (ML-KEM, FIPS 203)",
                     "published replacement class for quantum-exposed "
                     "key exchange / encapsulation (NIST FIPS 203)"),
    "signature": ("pqc-signature class (ML-DSA, FIPS 204)",
                  "published replacement class for quantum-exposed "
                  "signatures (NIST FIPS 204)"),
    "asymmetric": ("pqc-signature-or-kem classes (ML-DSA / ML-KEM, "
                    "FIPS 204/203) by usage context",
                    "published replacement classes for quantum-exposed "
                    "public-key families (NIST FIPS 204/203) — the "
                    "usage context decides signature vs encapsulation"),
    "jwt-signature": ("pqc-signature class (ML-DSA, FIPS 204) via "
                      "composite JOSE usage — standardization pending",
                      "published replacement class for JWT signature "
                      "families (NIST FIPS 204); the JOSE/PQC "
                      "standardization track is a declared constraint"),
    "legacy-hash": ("hash class (SHA-2/SHA-3)",
                    "published replacement classes for deprecated "
                    "digest families (SHA-2, SHA-3)"),
    "legacy-symmetric": ("symmetric class (AES-256)",
                         "published replacement class for deprecated "
                         "block ciphers (AES-256)"),
}

# constraint codes — the versioned migration-constraint vocabulary
CONSTRAINT_CODES = (
    "c-exposure-requires-replacement",
    "c-key-below-published-minimum",
    "c-internals-unknown-no-compatibility-claim",
    "c-confirmed-coordination-breadth",
    "c-uncertain-relation-in-blast-radius",
    "c-horizon-beyond-crqs-window",
    "c-standardization-pending",
    "c-dangling-references-estate",
    "c-unmapped-algorithms-estate",
    "c-existing-pqc-capacity",
    "c-not-assessable-dependents",
)

# the engine's OWN declared limits — the migration layer has blind
# spots too, and says which (the chantier 77/78/79 rule, extended to
# the consequence layer; these go into report.limitations verbatim)
MIGRATION_ENGINE_LIMITS = (
    {"limitation": "multi-hop-depth-bounded",
     "detail": "propagation walks are depth-bounded (default 4) — an "
               "impact beyond the bound is NOT seen and the bound is "
               "declared in the document."},
    {"limitation": "paths-truncated",
     "detail": "at most 8 paths are kept per (source, reached) pair — "
               "the dropped ones are counted in quality.paths_truncated, "
               "never hidden."},
    {"limitation": "propagation-reading-not-discovery",
     "detail": "the propagation reads the CBOM relations, it discovers "
               "nothing: an absent path is never proof of an absent "
               "dependency (the CBOM blind spots are inherited)."},
    {"limitation": "foundations-not-execution",
     "detail": "scenarios are drafted, work packages proposed — the 80 "
               "plans nothing, schedules nothing (chantier 81) and "
               "migrates nothing; an approval is a human decision, "
               "not a delivery."},
    {"limitation": "targets-are-classes",
     "detail": "proposed targets stay at the published-class level of "
               "the versioned map — no algorithm version, parameter set "
               "or library is ever pinned by this layer."},
    {"limitation": "no-client-environment",
     "detail": "analysis runs over the laboratory CBOM and assessment "
               "fixtures — no real enterprise architecture is proven "
               "(founder's reserve, conserved)."},
)

# work-package action vocabulary (versioned)
WP_ACTIONS = ("replace-crypto-family-target",
              "coordinate-confirmed-dependents",
              "verify-unknown-internals",
              "rotate-below-minimum-keys")


class MigrationError(Exception):
    """Refusal raised by the migration-intelligence gates."""


def _utcnow():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _cid(prefix, *parts):
    return "%s_%s" % (prefix, hashlib.sha1(
        ("\x00".join(parts)).encode("utf-8")).hexdigest()[:10])


# ─────────────────────────────────────────────────────── the graph walk
def _adjacency(cbom):
    """node -> [(neighbour, relation)] — only confirmed/inferred edges
    are traversable (the other states carry no impact claim, exactly
    like the 79). Deterministic order: relation id, then neighbour."""
    adj = {}
    for r in cbom.get("relations", []):
        if r.get("state") not in ("confirmed", "inferred"):
            continue
        adj.setdefault(r["from"], []).append((r["to"], r))
        adj.setdefault(r["to"], []).append((r["from"], r))
    for k in adj:
        adj[k].sort(key=lambda x: (x[1]["id"], x[0]))
    return adj


def _walk_paths(source, adj, max_depth, cap_pair, cap_total):
    """All simple paths from source up to max_depth — deterministic
    DFS. Returns {reached: [(depth, [relation, ...])]} and the number
    of paths dropped by the global guard (never silent)."""
    results = {}
    dropped = 0
    budget = [cap_total]

    def dfs(node, visited, rels):
        if budget[0] <= 0:
            return
        if rels:
            results.setdefault(node, []).append(
                (len(rels), list(rels)))
            budget[0] -= 1
        if len(rels) >= max_depth:
            return
        for nbr, rel in adj.get(node, ()):
            if nbr in visited or budget[0] <= 0:
                continue
            dfs(nbr, visited | {nbr}, rels + [rel])

    dfs(source, {source}, [])
    # per-pair cap: keep the cap_pair shallowest, deterministically
    for reached in results:
        lst = sorted(results[reached],
                     key=lambda t: (t[0], [r["id"] for r in t[1]]))
        if len(lst) > cap_pair:
            dropped += len(lst) - cap_pair
            results[reached] = lst[:cap_pair]
        else:
            results[reached] = lst
    return results, dropped


def _hop_of(rel):
    """One explicit hop — the relation's own identity, endpoints,
    state, and the edge's proof or basis carried at the back."""
    hop = {"relation_id": rel["id"], "from": rel["from"],
           "to": rel["to"], "state": rel["state"]}
    if rel["state"] == "confirmed":
        hop["evidence_ref"] = (rel.get("provenance") or {}) \
            .get("evidence_ref", "")
    else:
        hop["basis"] = rel.get("basis", "")
    return hop


def _path_doc(source, reached, rels):
    hops = [_hop_of(r) for r in rels]
    inferred = sum(1 for h in hops if h["state"] == "inferred")
    state = "potential" if inferred else "confirmed"
    pid = _cid("path", source, reached, *[r["id"] for r in rels])
    return {"id": pid, "source_asset_id": source, "reached_id": reached,
            "depth": len(rels), "state": state,
            "inferred_hops": inferred, "hops": hops}


# ─────────────────────────── livrables 1+3 : propagation multi-sauts
def _propagation(cbom, sources, max_depth):
    """The blast radius of every exposed source, path by path, state by
    state. An impact is 'confirmed' ONLY when an entirely-confirmed
    path exists; an inferred hop anywhere keeps the chain 'potential' —
    the founder's rule, machine-checked twice (build + record)."""
    adj = _adjacency(cbom)
    paths, radius = [], []
    dropped_total = 0
    for src, klass in sources:
        reached_map, dropped = _walk_paths(
            src, adj, max_depth, MAX_PATHS_PER_PAIR, MAX_PATHS_TOTAL)
        dropped_total += dropped
        kept = {}
        for reached, plist in sorted(reached_map.items()):
            pdocs = [_path_doc(src, reached, rels)
                     for _d, rels in plist]
            paths.extend(pdocs)
            kept[reached] = pdocs
        for reached, pdocs in sorted(kept.items()):
            state = ("confirmed"
                     if any(p["state"] == "confirmed" for p in pdocs)
                     else "potential")
            radius.append({
                "source_asset_id": src,
                "impacted_id": reached,
                "state": state,
                "min_depth": min(p["depth"] for p in pdocs),
                "via_paths": [p["id"] for p in pdocs],
            })
    paths.sort(key=lambda p: (p["source_asset_id"], p["reached_id"],
                             p["depth"], p["id"]))
    radius.sort(key=lambda e: (e["source_asset_id"], e["impacted_id"]))
    return {"sources": [{"asset_id": s, "exposure_class": k}
                        for s, k in sources],
            "blast_radius": radius}, paths, dropped_total


# ───────────────────────────── livrable 4 : migration constraints
def _constraints(cbom, asm, radius, sources, asset_by_id):
    """Technical migration constraints and incompatibilities, each
    derived from an observed fact with its basis — nothing invented,
    no constraint without its source."""
    out = []

    def add(code, detail, observed, basis, scope=None):
        c = {"id": _cid("c", code, scope or "estate"),
             "code": code, "detail": detail[:256],
             "observed": observed[:128], "basis": basis[:256]}
        if scope:
            c["scope_asset_id"] = scope
        out.append(c)

    # per-source constraints
    for src, klass in sources:
        a = asset_by_id.get(src, {})
        entries = [e for e in radius
                   if e["source_asset_id"] == src]
        conf = [e for e in entries if e["state"] == "confirmed"]
        pots = [e for e in entries if e["state"] == "potential"]
        if klass in ("quantum-exposed", "legacy-deprecated"):
            add("c-exposure-requires-replacement",
                "exposed family on the estate requires replacement — "
                "transformation scope",
                "class %s" % klass,
                "assessment exposure entry of %s (family %s)"
                % (src, a.get("family", "?")), scope=src)
        kmin = PUBLISHED_KEY_MINIMUMS.get(a.get("algorithm"))
        if kmin and a.get("key_size") is not None \
                and a["key_size"] < kmin:
            add("c-key-below-published-minimum",
                "key_size %d < published minimum %d — rotation "
                "required" % (a["key_size"], kmin),
                "key_size %d < %d" % (a["key_size"], kmin),
                "asset:%s key_size=%d" % (src, a["key_size"]),
                scope=src)
        horizon = a.get("confidentiality_horizon")
        if isinstance(horizon, int) and horizon > CRQS_WINDOW_START:
            add("c-horizon-beyond-crqs-window",
                "confidentiality horizon %d beyond the CRQS window "
                "(%d) — harvest-relevant data sets the pace"
                % (horizon, CRQS_WINDOW_START),
                "horizon %d > %d" % (horizon, CRQS_WINDOW_START),
                "asset:%s confidentiality_horizon=%d" % (src, horizon),
                scope=src)
        if a.get("family") in ("library", "protocol", "unclassified") \
                or klass == "unclassified":
            add("c-internals-unknown-no-compatibility-claim",
                "internals of the family are a declared blind spot — "
                "no compatibility claim with any proposed target",
                "family %s" % a.get("family", "unclassified"),
                "CBOM blind spots (lockfile/adapter declared limit) "
                "over asset:%s" % src, scope=src)
        if a.get("family") == "jwt-signature":
            add("c-standardization-pending",
                "the JOSE/PQC standardization track is pending — a "
                "proposed signature class needs composite usage",
                "family jwt-signature",
                "asset:%s family=jwt-signature" % src, scope=src)
        if conf:
            add("c-confirmed-coordination-breadth",
                "%d confirmed impacted asset(s) — transformation "
                "coordination scope" % len(conf),
                "%d confirmed in radius" % len(conf),
                "blast radius of %s over entirely-confirmed chains"
                % src, scope=src)
        if pots:
            add("c-uncertain-relation-in-blast-radius",
                "%d potential impacted asset(s) — the radius is "
                "partially uncertain, never presented as certain"
                % len(pots),
                "%d potential in radius" % len(pots),
                "degraded chains of %s (inferred hops)" % src,
                scope=src)
        na = [e["impacted_id"] for e in entries
              if (asset_by_id.get(e["impacted_id"], {})
                  .get("kind") in ("system", "service", "endpoint",
                                   "application", "host"))
              and not asset_by_id.get(e["impacted_id"], {})
              .get("algorithm")]
        if na:
            add("c-not-assessable-dependents",
                "%d impacted asset(s) carry no algorithm/family — not "
                "plannable until observed" % len(na),
                "%d not-assessable in radius" % len(na),
                "CBOM entries of %s" % ", ".join(na[:4]), scope=src)

    # estate-level constraints (observed on the CBOM / assessment)
    q = cbom.get("quality", {}).get("counts", {})
    if q.get("dangling_references", 0):
        add("c-dangling-references-estate",
            "%d declared reference(s) unresolved by discovery — the "
            "transformation scope is incomplete where they sit"
            % q["dangling_references"],
            "%d dangling" % q["dangling_references"],
            "CBOM %s quality.dangling_references" % cbom["id"])
    if q.get("unmapped_algorithms", 0):
        add("c-unmapped-algorithms-estate",
            "%d raw algorithm name(s) outside the 78 normalization map "
            "— no replacement class is proposed for a name the map "
            "does not carry" % q["unmapped_algorithms"],
            "%d unmapped" % q["unmapped_algorithms"],
            "CBOM %s quality.unmapped_algorithms" % cbom["id"])
    classes = asm.get("exposure", {}).get("classes", {})
    if classes.get("quantum-resistant-present", 0):
        add("c-existing-pqc-capacity",
            "%d quantum-resistant asset(s) already observed — build "
            "from what exists before migrating the exposed core"
            % classes["quantum-resistant-present"],
            "%d kem assets" % classes["quantum-resistant-present"],
            "assessment exposure entries (family kem)")
    out.sort(key=lambda c: (c.get("scope_asset_id") or "zzz", c["code"]))
    return out


# ────────────────────── livrable 5 : scenarios (consequence analysis)
def _scenarios(cbom, asm, radius, paths, constraints, asset_by_id):
    """One drafted consequence scenario per exposed source — the blast
    radius a transformation of that source would propagate, the
    constraints it activates, the uncertainties it inherits, and a
    proposed target at the published-class level. Drafted: nothing
    here claims a migration."""
    priorities = {p["asset_id"]: p for p in asm.get("priorities", [])}
    cons_by_scope = {}
    for c in constraints:
        cons_by_scope.setdefault(c.get("scope_asset_id"), []).append(c)
    out = []
    for entry in asm.get("exposure", {}).get("entries", []):
        if entry["exposure_class"] not in PROPAGATING_CLASSES:
            continue
        src = entry["asset_id"]
        a = asset_by_id.get(src, {})
        radius_of = [e for e in radius if e["source_asset_id"] == src]
        conf = sum(1 for e in radius_of if e["state"] == "confirmed")
        pots = sum(1 for e in radius_of if e["state"] == "potential")
        max_reach = max((e["min_depth"] for e in radius_of), default=0)

        pr = priorities.get(src, {})
        priority_basis = {
            "score": pr.get("score", 0),
            "justification": pr.get("justification", []),
            "decision_status": pr.get("decision_status", "computed"),
        }

        target = None
        fam = a.get("family")
        if fam in PROPOSED_REPLACEMENTS:
            target_class, target_basis = PROPOSED_REPLACEMENTS[fam]
            target = {"target_class": target_class,
                      "basis": target_basis,
                      "proposal_status": "proposed"}

        impacted_ids = {e["impacted_id"] for e in radius_of}
        activated = [c["id"] for scope in [src] + sorted(impacted_ids)
                     for c in cons_by_scope.get(scope, [])]

        uncertainties = []
        degraded = [p for p in paths
                    if p["source_asset_id"] == src
                    and p["state"] == "potential"]
        if degraded:
            uncertainties.append(
                "%d degraded chain(s) (inferred hop on the route): %s — "
                "the impact stays explicitly uncertain, never promoted"
                % (len(degraded),
                   ", ".join(p["id"] for p in degraded[:4])))
        if target is None:
            uncertainties.append(
                "no published replacement class for family %s in the "
                "versioned map — investigate before any target "
                "(proposal discipline)" % (fam or "?",))
        uncertainties.append(
            "CBOM blind spots inherited (%d zones) — a non-discovered "
            "asset is never counted non-impacted"
            % len(cbom.get("blind_spots", [])))
        uncertainties.append(
            "assessment method limits inherited (%d) — the 79's own "
            "unknowns travel with the scenario"
            % len(ASSESSOR_LIMITS))

        out.append({
            "id": _cid("scn", src, asm["id"]),
            "source_asset_id": src,
            "exposure_class": entry["exposure_class"],
            "status": "drafted",
            "priority_basis": priority_basis,
            **({"proposed_target": target} if target else {}),
            "blast_radius_summary": {
                "confirmed": conf, "potential": pots,
                "max_depth_reached": max_reach},
            "constraints_activated": sorted(set(activated)),
            "inherited_uncertainties": uncertainties,
        })
    return out


# ─────────────────────── livrable 5 : work packages (foundations)
def _work_packages(scenarios, radius, asset_by_id, asm):
    """One proposed work package per scenario — the decomposition the
    human decision will lean on. Proposed at birth; approved/declined
    exist only through the human passage; nothing here is run."""
    out = []
    for sc in scenarios:
        src = sc["source_asset_id"]
        a = asset_by_id.get(src, {})
        radius_of = [e for e in radius if e["source_asset_id"] == src]
        confirmed = [e["impacted_id"] for e in radius_of
                    if e["state"] == "confirmed"]
        uncertain = [e["impacted_id"] for e in radius_of
                     if e["state"] == "potential"]
        actions = []
        tgt = sc.get("proposed_target")
        if tgt:
            actions.append({
                "action": "replace-crypto-family-target",
                "target": tgt["target_class"],
                "basis": "published class proposed for family %s "
                         "(map %s)" % (a.get("family", "?"),
                                       MIGRATION_ENGINE_VERSION)})
        if confirmed:
            actions.append({
                "action": "coordinate-confirmed-dependents",
                "target": "%d impacted asset(s) (%s)"
                          % (len(confirmed),
                             ", ".join(sorted(confirmed)[:4])),
                "basis": "blast radius of %s over entirely-confirmed "
                         "chains" % src})
        kmin = PUBLISHED_KEY_MINIMUMS.get(a.get("algorithm"))
        if kmin and a.get("key_size") is not None \
                and a["key_size"] < kmin:
            actions.append({
                "action": "rotate-below-minimum-keys",
                "target": "asset %s (key_size %d < %d)"
                          % (src, a["key_size"], kmin),
                "basis": "published minimums map (assessment-engine "
                         "1.0.0)"})
        if uncertain or a.get("family") in ("library", "protocol",
                                           "unclassified"):
            actions.append({
                "action": "verify-unknown-internals",
                "target": "%d uncertain asset(s) + family internals"
                          % len(uncertain),
                "basis": "declared blind spots (CBOM inherited) — no "
                         "compatibility claim possible before "
                         "verification"})
        out.append({
            "id": _cid("wp", src, sc["id"]),
            "scenario_id": sc["id"],
            "title": "Transformation foundation for %s (%s)"
                     % (src, sc["exposure_class"]),
            "scope_confirmed": sorted(set([src] + confirmed)),
            "scope_uncertain": sorted(set(uncertain)),
            "proposed_actions": actions,
            "status": "proposed",
        })
    return out


# ─────────────────────────────────────────────────────── the report
def _report(cbom, asm, radius, paths, constraints, scenarios,
            packages, max_depth):
    """The five mandatory sections — limitations inherit the CBOM blind
    spots AND the assessment method limits verbatim, plus the engine's
    own (the whole chain of what is not known)."""
    n_conf = sum(1 for e in radius if e["state"] == "confirmed")
    n_pot = sum(1 for e in radius if e["state"] == "potential")
    n_multi = sum(1 for e in radius if e["min_depth"] >= 2)
    p_conf = sum(1 for p in paths if p["state"] == "confirmed")
    p_pot = sum(1 for p in paths if p["state"] == "potential")

    conclusions = [
        "%d exposed source(s) propagated over at most %d hops: %d "
        "impacted pair(s) (%d confirmed, %d potential), of which %d at "
        "two hops or more — beyond the 79's one-hop."
        % (len(scenarios), max_depth, len(radius), n_conf, n_pot,
           n_multi),
        "%d explicit dependency path(s) (%d entirely confirmed, %d "
        "degraded by at least one inferred hop — kept potential, never "
        "promoted)." % (len(paths), p_conf, p_pot),
        "%d migration constraint(s) identified, each carrying its "
        "observed fact and basis — nothing invented."
        % len(constraints),
        "%d drafted scenario(s) + %d proposed work package(s): "
        "FOUNDATIONS — nothing is run here, and every approval "
        "requires the human passage (the engine never settles its own)."
        % (len(scenarios), len(packages)),
    ]

    evidence = ["assessment %s (consumed, its impacts preserved at one "
                "hop)" % asm["id"],
                "CBOM %s (the relation graph the propagation reads)"
                % cbom["id"]]
    evidence.extend(sorted({h["evidence_ref"] for p in paths
                            for h in p["hops"]
                            if h["state"] == "confirmed"})[:5])
    evidence.extend(p["id"] for p in paths[:2])

    limitations = ["inherited from CBOM %s: %s — %s"
                   % (cbom["id"], b["origin"], b["detail"])
                   for b in cbom.get("blind_spots", [])]
    limitations.extend("assessment method limit (79, inherited): %s — %s"
                       % (l["limitation"], l["detail"])
                       for l in ASSESSOR_LIMITS)
    limitations.extend("migration engine limit (80): %s — %s"
                       % (l["limitation"], l["detail"])
                       for l in MIGRATION_ENGINE_LIMITS)

    uncertainties = []
    if n_pot:
        uncertainties.append(
            "%d impacted pair(s) rest on degraded chains (inferred "
            "relations) — never presented as confirmed dependencies"
            % n_pot)
    q = cbom.get("quality", {}).get("counts", {})
    if q.get("dangling_references", 0):
        uncertainties.append(
            "%d declared reference(s) unresolved by discovery — the "
            "radius is incomplete where they sit"
            % q["dangling_references"])
    if q.get("unmapped_algorithms", 0):
        uncertainties.append(
            "%d unmapped algorithm name(s) — no target class is "
            "proposed for a name the versioned map does not carry"
            % q["unmapped_algorithms"])
    uncertainties.append(
        "propagation is bounded to %d hops — deeper impacts are not "
        "seen (declared limit), and an absent path is never proof of "
        "an absent dependency" % max_depth)

    recommendations = [
        {"what": "Run the human decision passage on the %d proposed "
                 "work package(s) (request -> settle by a human)"
                 % len(packages),
         "why": "a computed scenario is never a validated business "
                "decision — the 79's wall, extended to the migration "
                "foundations",
         "status": "recommended"},
        {"what": "Investigate the unclassified families before any "
                 "target",
         "why": "library/protocol internals are a declared blind spot "
                "(CBOM inherited) — no compatibility claim is "
                "possible before verification",
         "status": "recommended"},
        {"what": "Treat potential impacts as uncertain until the "
                 "inferred relations are confirmed by discovery",
         "why": "%d degraded chain(s) carry the radius — promoting "
                "them without new confirmed evidence would fabricate "
                "certainty" % p_pot,
         "status": "recommended"},
    ]
    classes = asm.get("exposure", {}).get("classes", {})
    if classes.get("quantum-resistant-present", 0):
        recommendations.append({
            "what": "Pilot the transformation on the "
                    "quantum-resistant capacity already present",
            "why": "%d kem-family asset(s) observed on the estate — "
                   "build from what exists" 
                   % classes["quantum-resistant-present"],
            "status": "recommended"})
    return {"conclusions": conclusions, "evidence": evidence[:16],
            "limitations": limitations, "uncertainties": uncertainties,
            "recommendations": recommendations}


# ─────────────────────────────────────────────────────── build (80 core)
def build_migration(session, assessment_id, generated_at=None,
                    max_depth=DEFAULT_MAX_DEPTH):
    """Build the migration intelligence of a RECORDED assessment (by
    id — stratified: 77 -> 78 -> 79 -> 80; it inherits, it never
    re-observes). Fail-closed: contract validation + every
    anti-confusion gate must pass before the doc leaves this function."""
    ts = generated_at or _utcnow()
    try:
        asm = session.get("assessment", assessment_id)
    except Exception as e:
        raise MigrationError("assessment %s not found in the tenant "
                              "store — the migration intelligence never "
                              "invents its input: %s" % (assessment_id, e))
    try:
        cbom = session.get("cbom", asm["cbom_id"])
    except Exception as e:
        raise MigrationError("CBOM %s of assessment %s not found: %s"
                             % (asm.get("cbom_id"), assessment_id, e))
    if not cbom.get("blind_spots"):
        raise MigrationError("CBOM %s declares no blind spot — the "
                             "inheritance chain would claim knowledge it "
                             "does not have" % cbom["id"])

    asset_by_id = {a["id"]: a for a in cbom.get("assets", [])}
    sources = [(e["asset_id"], e["exposure_class"])
               for e in asm.get("exposure", {}).get("entries", [])
               if e["exposure_class"] in PROPAGATING_CLASSES]
    sources.sort()

    propagation, paths, dropped = _propagation(cbom, sources, max_depth)
    constraints = _constraints(cbom, asm, propagation["blast_radius"],
                              sources, asset_by_id)
    scenarios = _scenarios(cbom, asm, propagation["blast_radius"],
                           paths, constraints, asset_by_id)
    packages = _work_packages(scenarios, propagation["blast_radius"],
                              asset_by_id, asm)
    report = _report(cbom, asm, propagation["blast_radius"], paths,
                     constraints, scenarios, packages, max_depth)

    mig_id = _cid("mig", assessment_id, cbom["id"],
                  MIGRATION_ENGINE_VERSION)

    by_state = {}
    for e in propagation["blast_radius"]:
        by_state[e["state"]] = by_state.get(e["state"], 0) + 1
    p_by_state = {}
    for p in paths:
        p_by_state[p["state"]] = p_by_state.get(p["state"], 0) + 1
    wp_by_status = {}
    for w in packages:
        wp_by_status[w["status"]] = wp_by_status.get(w["status"], 0) + 1
    n_conf = by_state.get("confirmed", 0)
    n_pot = by_state.get("potential", 0)

    doc = {
        "id": mig_id,
        "engagement_id": asm["engagement_id"],
        "assessment_id": assessment_id,
        "cbom_id": cbom["id"],
        "generated_at": ts,
        "engine": MIGRATION_ENGINE_VERSION,
        "max_depth": max_depth,
        "propagation": propagation,
        "paths": paths,
        "constraints": constraints,
        "scenarios": scenarios,
        "work_packages": packages,
        "report": report,
        "quality": {
            "counts": {
                "sources": len(sources),
                "blast_radius_entries": len(propagation["blast_radius"]),
                "blast_radius_by_state": by_state,
                "multi_hop_entries": sum(
                    1 for e in propagation["blast_radius"]
                    if e["min_depth"] >= 2),
                "paths": len(paths),
                "paths_by_state": p_by_state,
                "paths_truncated": dropped,
                "constraints": len(constraints),
                "scenarios": len(scenarios),
                "work_packages": len(packages),
                "work_packages_by_status": wp_by_status,
                "recommendations": len(report["recommendations"]),
            },
            "checks": [],
        },
        "notes": "chantier 80 migration intelligence over assessment %s: "
                 "%d source(s), %d impacted pair(s) (%d confirmed / %d "
                 "potential, %d multi-hop), %d path(s), %d constraint(s), "
                 "%d drafted scenario(s), %d proposed package(s) — "
                 "foundations, nothing run"
                 % (assessment_id, len(sources),
                    len(propagation["blast_radius"]), n_conf,
                    n_pot,
                    sum(1 for e in propagation["blast_radius"]
                        if e["min_depth"] >= 2),
                    len(paths), len(constraints), len(scenarios),
                    len(packages)),
    }
    doc["quality"]["checks"] = _quality_checks(
        doc, session, asm, cbom, store_linkage=True)
    _validate(doc, "migration-1.0.0.schema.json", "migration document")
    bad = [c for c in doc["quality"]["checks"] if not c["ok"]]
    if bad:
        raise MigrationError("anti-confusion gates failed at build: %s"
                             % "; ".join(c["check"] for c in bad))
    return doc


# ───────────────────────────────── the anti-confusion gates (the walls)
def _iter_keys(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _iter_keys(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _iter_keys(v)


def _quality_checks(doc, session=None, asm=None, cbom=None,
                    store_linkage=False):
    """The EXECUTABLE anti-confusion walls. store_linkage=True
    (build/record): the consumed assessment and CBOM are verified in
    the STORE and the inheritance is checked against them. False
    (verify/re-ingest): self-consistency from the bytes alone."""
    checks = []
    q = doc.get("quality", {})
    counts = q.get("counts", {})
    propagation = doc.get("propagation", {})
    radius = propagation.get("blast_radius", [])
    paths = doc.get("paths", [])
    scenarios = doc.get("scenarios", [])
    packages = doc.get("work_packages", [])

    # 1. the consumed inputs exist (the 80 never invents input)
    if store_linkage and session is not None:
        try:
            session.get("assessment", doc.get("assessment_id"))
            session.get("cbom", doc.get("cbom_id"))
            found = True
        except Exception:
            found = False
        checks.append({
            "check": "consumed-inputs-exist",
            "ok": found,
            "detail": "assessment %s + CBOM %s %s in the tenant store"
                      % (doc.get("assessment_id"), doc.get("cbom_id"),
                         "found" if found else "NOT FOUND — the "
                         "migration layer invents its input")})
    else:
        checks.append({
            "check": "consumed-inputs-exist",
            "ok": True,
            "detail": "self-consistency mode: store linkage proven at "
                      "build/record time"})

    # 2. hops carry REAL relations — the propagation reads, never writes
    rel_by_id = {}
    for r in (cbom or {}).get("relations", []):
        rel_by_id[r["id"]] = r
    bad_hops = []
    for p in paths:
        for h in p["hops"]:
            rel = rel_by_id.get(h["relation_id"])
            if rel is None:
                if store_linkage and cbom is not None:
                    bad_hops.append(h["relation_id"])
            elif store_linkage and (rel["from"] != h["from"]
                                    or rel["to"] != h["to"]
                                    or rel["state"] != h["state"]):
                bad_hops.append(h["relation_id"])
    # chain connectivity: each path must actually walk source -> reached
    for p in paths:
        node = p["source_asset_id"]
        for h in p["hops"]:
            if h["from"] == node:
                node = h["to"]
            elif h["to"] == node:
                node = h["from"]
            else:
                bad_hops.append(p["id"])
                break
        if node != p["reached_id"] and p["id"] not in bad_hops:
            bad_hops.append(p["id"])
    checks.append({
        "check": "hops-carry-real-relations",
        "ok": not bad_hops,
        "detail": "%d hop-relation(s) across %d path(s) — every hop "
                  "cites a CBOM relation with matching endpoints/state "
                  "and the chain actually walks%s"
                  % (sum(len(p["hops"]) for p in paths), len(paths),
                     "; FABRICATED: %s" % bad_hops[:3]
                     if bad_hops else "")})

    # 3. chain state = weakest edge; impact confirmed only via an
    # entirely-confirmed path (a. + the founder's core rule)
    bad_paths = []
    for p in paths:
        inferred = sum(1 for h in p["hops"] if h["state"] == "inferred")
        if p["state"] == "confirmed" and inferred != 0:
            bad_paths.append(p["id"])
        if p["state"] == "potential" and p["inferred_hops"] < 1:
            bad_paths.append(p["id"])
        if p["inferred_hops"] != inferred:
            bad_paths.append(p["id"])
    path_by_id = {p["id"]: p for p in paths}
    bad_radius = []
    for e in radius:
        via = [path_by_id[i] for i in e["via_paths"]
               if i in path_by_id]
        if len(via) != len(e["via_paths"]):
            bad_radius.append(e["impacted_id"])
        conf = any(p["state"] == "confirmed" for p in via)
        if e["state"] == "confirmed" and not conf:
            bad_radius.append(e["impacted_id"])
        if e["state"] == "potential" and conf:
            bad_radius.append(e["impacted_id"])
        if via and e["min_depth"] != min(p["depth"] for p in via):
            bad_radius.append(e["impacted_id"])
    checks.append({
        "check": "chain-state-is-weakest-edge",
        "ok": not bad_paths and not bad_radius,
        "detail": "%d path(s), %d radius entr(ies): confirmed only "
                  "via entirely-confirmed chains, inferred hops keep "
                  "everything potential — a promotion is refused%s"
                  % (len(paths), len(radius),
                     "; BAD: %s / %s" % (bad_paths[:3],
                                         bad_radius[:3])
                     if (bad_paths or bad_radius) else "")})

    # 4. the 80 does not contradict the 79 (one-hop preservation)
    if store_linkage and asm is not None:
        impacts79 = {(i["exposed_asset_id"], i["impacted_id"]):
                     i["impact"]
                     for i in asm.get("dependencies", {})
                     .get("impacts", [])}
        direct80 = {(e["source_asset_id"], e["impacted_id"]): e["state"]
                    for e in radius if e["min_depth"] == 1}
        missing = [k for k in impacts79 if k not in direct80]
        downgraded = [k for k, v in impacts79.items()
                     if k in direct80 and v == "confirmed"
                     and direct80[k] != "confirmed"]
        ok4 = not missing and not downgraded
        checks.append({
            "check": "one-hop-preserves-assessment",
            "ok": ok4,
            "detail": "%d one-hop impact(s) of the consumed assessment "
                      "preserved%s"
                      % (len(impacts79),
                         "; MISSING: %s; DOWNGRADED: %s"
                         % (missing[:3], downgraded[:3])
                         if not ok4 else " — upgrades only ever come "
                         "from a NEW entirely-confirmed multi-hop path")})
    else:
        checks.append({
            "check": "one-hop-preserves-assessment",
            "ok": True,
            "detail": "self-consistency mode: assessment linkage proven "
                      "at build/record time"})

    # 5. limits inherited: CBOM blind spots + assessment method limits
    # (verbatim) + engine limits
    limitations = "\n".join(doc.get("report", {}).get("limitations", []))
    miss_blind = [b["origin"] for b in (cbom or {}).get("blind_spots", [])
                  if b["origin"] not in limitations
                  or b["detail"] not in limitations]
    miss_asm = [l["limitation"] for l in ASSESSOR_LIMITS
                if l["limitation"] not in limitations]
    miss_own = [l["limitation"] for l in MIGRATION_ENGINE_LIMITS
                if l["limitation"] not in limitations]
    ok5 = not miss_blind and not miss_asm and not miss_own
    checks.append({
        "check": "limits-inherited",
        "ok": ok5,
        "detail": "%d limitation(s): CBOM blind spots verbatim + %d "
                  "assessment method limits verbatim + %d engine limits%s"
                  % (len(doc.get("report", {}).get("limitations", [])),
                     len(ASSESSOR_LIMITS), len(MIGRATION_ENGINE_LIMITS),
                     "; MISSING: %s %s %s"
                     % (miss_blind[:2], miss_asm[:2], miss_own[:2])
                     if not ok5 else "")})

    # 6. never-executed: no execution vocabulary, no migrates-to,
    # draft/proposed statuses at arrival
    probe = {k: v for k, v in doc.items() if k != "quality"}
    probe["quality"] = {"counts": doc.get("quality", {}).get("counts", {})}
    blob = json.dumps(probe, ensure_ascii=False)
    forbidden = [t for t in ("executed", "accomplished", "in-progress",
                             "completed", "migrates-to")
                 if t in blob]
    bad_status = [s["id"] for s in scenarios
                  if s["status"] != "drafted"] + \
                 [w["id"] for w in packages
                  if w["status"] != "proposed"]
    ok6 = not forbidden and not bad_status
    checks.append({
        "check": "never-executed",
        "ok": ok6,
        "detail": "scenarios drafted, packages proposed, zero "
                  "execution vocabulary, zero migrates-to — foundations "
                  "only%s"
                  % ("; FOUND: %s; BAD STATUS: %s"
                     % (forbidden[:2], bad_status[:2])
                     if not ok6 else "")})

    # 7. scenarios inherit their uncertainties (the founder's rule)
    bad_scn = [s["id"] for s in scenarios
               if s["blast_radius_summary"]["potential"] > 0
               and not any("degraded chain" in u for u in
                            s["inherited_uncertainties"])]
    empty_u = [s["id"] for s in scenarios
               if not s["inherited_uncertainties"]]
    checks.append({
        "check": "scenarios-inherit-uncertainty",
        "ok": not bad_scn and not empty_u,
        "detail": "%d scenario(s), each carrying its inherited "
                  "uncertainties — an uncertain radius stays explicitly "
                  "uncertain%s"
                  % (len(scenarios),
                     "; NO DEGRADED CHAIN DECLARED: %s; EMPTY: %s"
                     % (bad_scn[:3], empty_u[:3])
                     if (bad_scn or empty_u) else "")})

    # 8. via_paths resolve, and every path is reachable from a radius
    path_ids = {p["id"] for p in paths}
    cited = set()
    for e in radius:
        for i in e["via_paths"]:
            if i not in path_ids:
                cited.add("GHOST:" + i)
            cited.add(i)
    orphan = sorted(path_ids - cited)
    ok8 = not orphan and not [i for i in cited if i.startswith("GHOST:")]
    checks.append({
        "check": "via-paths-resolved",
        "ok": ok8,
        "detail": "%d path(s) referenced by %d radius entr(ies)%s"
                  % (len(path_ids), len(radius),
                     "; ORPHAN: %s" % orphan[:3] if not ok8 else "")})

    # 9. counts consistent with the arrays
    wp_by_status = {}
    for w in packages:
        wp_by_status[w["status"]] = wp_by_status.get(w["status"], 0) + 1
    ok9 = (counts.get("sources") == len(propagation.get("sources", []))
           and counts.get("blast_radius_entries") == len(radius)
           and counts.get("multi_hop_entries") ==
           sum(1 for e in radius if e["min_depth"] >= 2)
           and counts.get("paths") == len(paths)
           and counts.get("constraints") == len(doc.get("constraints", []))
           and counts.get("scenarios") == len(scenarios)
           and counts.get("work_packages") == len(packages)
           and counts.get("recommendations") ==
           len(doc.get("report", {}).get("recommendations", []))
           and counts.get("work_packages_by_status") == wp_by_status)
    checks.append({
        "check": "counts-consistent",
        "ok": ok9,
        "detail": "sources %s==%d, radius %s==%d, paths %s==%d, "
                  "scenarios %s==%d, packages %s==%d"
                  % (counts.get("sources"), len(propagation.get("sources", [])),
                     counts.get("blast_radius_entries"), len(radius),
                     counts.get("paths"), len(paths),
                     counts.get("scenarios"), len(scenarios),
                     counts.get("work_packages"), len(packages))})
    return checks


# ─────────────────────────────── record / export / verify / re-ingest
def export_migration(doc):
    """Canonical bytes of a migration-intelligence document — the
    export unit (sorted keys; the bytes ARE the evidence identity)."""
    return json.dumps(doc, ensure_ascii=False, sort_keys=True,
                      indent=1).encode("utf-8")


def record_migration(session, doc, actor="migration-intelligence"):
    """The record gate: contract validation + the anti-confusion walls
    (store-linked) + content-addressed evidence + versioned store
    write. A dishonest migration intelligence document is REFUSED here,
    not corrected."""
    _validate(doc, "migration-1.0.0.schema.json", "migration document")
    try:
        asm = session.get("assessment", doc.get("assessment_id"))
    except Exception as e:
        raise MigrationError("assessment %s not found — the migration "
                             "layer invents its input: %s"
                             % (doc.get("assessment_id"), e))
    try:
        cbom = session.get("cbom", doc.get("cbom_id"))
    except Exception as e:
        raise MigrationError("CBOM %s not found: %s"
                             % (doc.get("cbom_id"), e))
    checks = _quality_checks(doc, session, asm, cbom, store_linkage=True)
    bad = [c for c in checks if not c["ok"]]
    if bad:
        raise MigrationError(
            "migration %s REFUSED by the anti-confusion gates: %s"
            % (doc.get("id"), "; ".join(
                "%s (%s)" % (c["check"], c["detail"][:80])
                for c in bad)))
    blob = export_migration(doc)
    sha = hashlib.sha256(blob).hexdigest()
    ev_id = ids.new_evidence_id(sha)
    ev_doc = {"id": ev_id, "sha256": sha, "acquired_at": _utcnow(),
              "source_type": "generated-report",
              "content_type": "application/json",
              "retention_class": "engagement-lifetime",
              "description": "Migration intelligence %s (over assessment "
                             "%s: %d sources, %d impacted pairs) of "
                             "engagement %s"
                             % (doc["id"], doc["assessment_id"],
                                doc["quality"]["counts"]["sources"],
                                doc["quality"]["counts"]
                                ["blast_radius_entries"],
                                doc["engagement_id"])}
    from tsf.store import TSFError
    try:
        session.add_evidence(ev_doc, blob=blob)
    except TSFError as e:
        if "already exists" not in str(e):
            raise
        existing = session.get("evidence", ev_id)
        if existing.get("sha256") != sha:
            raise MigrationError("evidence id collision with different "
                                 "bytes — refused")
    stored = session.upsert("migration", doc)
    return {"migration_id": doc["id"], "evidence_id": ev_id,
            "sha256": sha, "bytes": len(blob), "checks": checks,
            "stored": stored}


def verify_exported(blob):
    """Founder audit axis #4 — verify a migration-intelligence document
    from its exported bytes ALONE: contract validity + internal
    self-consistency of the walls. Returns (ok, doc, sha256, problems)."""
    problems = []
    try:
        doc = json.loads(blob.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as e:
        return False, None, None, ["not parseable: %s" % e]
    try:
        _validate(doc, "migration-1.0.0.schema.json", "migration document")
    except Exception as e:  # noqa: BLE001 — report, never crash
        problems.append("contract: %s" % str(e)[:160])
    checks = _quality_checks(doc, store_linkage=False)
    bad = [c for c in checks if not c["ok"]]
    problems.extend("%s: %s" % (c["check"], c["detail"][:100])
                    for c in bad)
    if export_migration(doc) != blob:
        problems.append("canonical bytes drift: re-serializing the parsed "
                        "document does not reproduce the exported bytes")
    sha = hashlib.sha256(blob).hexdigest()
    return (not problems), doc, sha, problems


def reingest_migration(session, blob, actor="migration-reingest"):
    """Re-ingest an exported migration-intelligence document into a
    (possibly other) tenant after full verification — the immutability
    proof (same bytes, same content-addressed evidence id)."""
    ok, doc, sha, problems = verify_exported(blob)
    if not ok:
        raise MigrationError("exported migration document fails "
                             "verification: %s" % problems)
    ev_id = ids.new_evidence_id(sha)
    ev_doc = {"id": ev_id, "sha256": sha, "acquired_at": _utcnow(),
              "source_type": "generated-report",
              "content_type": "application/json",
              "retention_class": "engagement-lifetime",
              "description": "re-ingested migration intelligence %s "
                             "(round-trip, immutable hash %s…)"
                             % (doc["id"], sha[:12])}
    from tsf.store import TSFError
    try:
        session.add_evidence(ev_doc, blob=blob)
    except TSFError as e:
        if "already exists" not in str(e):
            raise
        existing = session.get("evidence", ev_id)
        if existing.get("sha256") != sha:
            raise MigrationError("evidence id collision with different "
                                 "bytes — refused")
    session.upsert("migration", doc)
    return {"migration_id": doc["id"], "evidence_id": ev_id,
            "sha256": sha, "verified": True}


# ───────────────────── the human passage (approvals live here)
def request_wp_decision(session, mig_id, wp_id, requested_by):
    """proposed -> requires-human-decision: the ONLY forward passage
    out of 'proposed'. The audit trail records who asked."""
    doc = session.get("migration", mig_id)
    wp = next((w for w in doc["work_packages"] if w["id"] == wp_id),
              None)
    if wp is None:
        raise MigrationError("work package %s not found in migration %s"
                            % (wp_id, mig_id))
    if wp["status"] != "proposed":
        raise MigrationError(
            "package %s is %s — only a proposed package can enter the "
            "human decision passage" % (wp_id, wp["status"]))
    wp["status"] = "requires-human-decision"
    wp["requested_by"] = requested_by[:64]
    return session.upsert("migration", doc)


def settle_wp_decision(session, mig_id, wp_id, decided_by, decision):
    """requires-human-decision -> approved|declined|proposed, BY A
    HUMAN. The settle refuses machine callerness: decided_by must be a
    person, not the engine version — an approval is a human business
    decision about a FOUNDATION, never a delivery claim."""
    if not decided_by or decided_by.strip().lower() \
            == MIGRATION_ENGINE_VERSION:
        raise MigrationError(
            "settling a work-package decision requires a human "
            "decision-maker — the engine %s cannot settle its own "
            "proposal" % MIGRATION_ENGINE_VERSION)
    if decision not in ("approved", "declined", "proposed"):
        raise MigrationError("decision must be 'approved', 'declined' "
                             "or 'proposed' (returned to proposal), "
                             "got %r" % decision)
    doc = session.get("migration", mig_id)
    wp = next((w for w in doc["work_packages"] if w["id"] == wp_id),
              None)
    if wp is None:
        raise MigrationError("work package %s not found in migration %s"
                            % (wp_id, mig_id))
    if wp["status"] != "requires-human-decision":
        raise MigrationError(
            "package %s is %s — only a package in the human passage "
            "can be settled" % (wp_id, wp["status"]))
    wp["status"] = decision
    if decision in ("approved", "declined"):
        wp["decided_by"] = decided_by[:64]
    elif "decided_by" in wp:
        del wp["decided_by"]
    return session.upsert("migration", doc)
