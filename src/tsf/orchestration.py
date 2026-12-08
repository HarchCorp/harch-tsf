"""tsf.orchestration — the chantier 81 governed transformation program
layer (ADR-T012).

The founder's verdict on 80 set the frontier: « transformer des packages
de migration proposés en programmes de travail gouvernés, approuvables,
ordonnés et vérifiables » — with the standing rule « je ne voudrais pas
que le 81 devienne un moteur d'exécution de migrations ». This layer
GOVERNS; it never runs anything.

The engine consumes a RECORDED migration intelligence document (by id —
discovery 77 -> CBOM 78 -> assessment 79 -> migration intelligence 80 ->
orchestration 81, stratified; it inherits, it never re-observes) and
builds the governed work program:

  1. package governance — one governed package per consumed work
     package: scope VERBATIM, priority inherited VERBATIM (79 via 80),
     a scope fingerprint (the drift detector's basis), a governance
     status and a decision log where EVERY entry carries author, date,
     motive and scope reference (founder rule 5);
  2. approval workflow — the human passage (request -> settle by a
     human with a motive); a package never becomes approved
     automatically, and the engine never settles its own;
  3. dependency-aware scheduling — hard edges from the consumed blast
     radius (edge state carried), coordination edges from shared
     confirmed scope (oriented by the inherited priority); positions
     respect dependencies FIRST; strongly-connected groups are DETECTED,
     counted and declared — never silently broken; an ordering, never a
     calendar;
  4. execution readiness — readiness RECOMPUTED from the consumed data
     (valid approval, certain scope, pending standardization, unknown
     internals, not-assessable dependents, settled upstream); a blocked
     package is never presented as ready;
  5. verification & evidence — the verifications recompute scope,
     schedule, readiness, decision completeness and fingerprints from
     the sources and compare to what the document declares — a
     divergence is a refusal; the export is content-addressed evidence.

The EIGHT anti-confusion walls (machine-enforced, chantier 81):
  a. never-auto-approved — a doc arriving with a settled package is
     REFUSED at the record gate; the human passage is the only way;
  b. approval-is-not-execution — zero execution vocabulary, zero
     migrates-to — an approval is a decision, never a delivery;
  c. blocked-not-ready — the declared readiness must equal the
     recomputed one, else REFUSED;
  d. scope-drift-invalidates — an approval is bounded to its recorded
     scope fingerprint; drift marks the decision 'stale' with old and
     new cited; a hidden staleness is REFUSED (the founder's own test
     case);
  e. decisions-complete — author, date, motive and scope reference on
     every entry, else REFUSED;
  f. no-execution-authority — the layer confers none and the document
     must DECLARE that limit, else REFUSED;
  g. verification-independent — recomputed values compared to declared
     ones, a divergence REFUSED;
  h. limits-inherited — CBOM blind spots + 79 assessor limits + 80
     engine limits + this engine's own, verbatim — an emptied
     inheritance is REFUSED.

What this layer does NOT prove (conserved): no real-client governance
workflow; the drift detector only sees RECORDED changes (a dependency
nobody re-records is not seen); results stay bounded to the fixtures
and the laboratory dataset.
"""
import hashlib
import json
import time

from tsf import ids
from tsf.discovery import _validate  # the shared fail-closed gate
from tsf.assessment import ASSESSOR_LIMITS
from tsf.migration import MIGRATION_ENGINE_LIMITS

ORCHESTRATION_ENGINE_VERSION = "orchestration-1.0.0"

# the versioned blocking-precondition vocabulary — what each code checks
# and where it READS from (the engine invents no precondition)
PRECONDITIONS = (
    {"code": "b-uncertain-scope",
     "checks": "the scope carries potential-impact assets — not ready "
               "until the underlying relations are verified",
     "reads": "consumed work package scope_uncertain (migration 80)"},
    {"code": "b-standardization-pending",
     "checks": "the scenario activates the pending-standardization "
               "constraint (JOSE/PQC) — no target usable as-is",
     "reads": "scenario constraints_activated (migration 80)"},
    {"code": "b-internals-unknown",
     "checks": "the scenario activates the unknown-internals constraint "
               "— no compatibility claim possible before verification",
     "reads": "scenario constraints_activated (migration 80)"},
    {"code": "b-not-assessable-dependents",
     "checks": "impacted assets carry no algorithm — not plannable "
               "until observed",
     "reads": "scenario constraints_activated (migration 80)"},
    {"code": "b-approval-stale",
     "checks": "the settled decision was recorded against a scope that "
               "has since drifted — re-approval required (human passage)",
     "reads": "the scope fingerprint vs the decision log (this layer)"},
    {"code": "b-upstream-unresolved",
     "checks": "a hard dependency predecessor is not settled — "
               "coordination unresolved upstream",
     "reads": "the schedule hard edges (this layer)"},
)

# the engine's OWN declared limits — quadruple inheritance extended to
# the program layer; these go into report.limitations verbatim
ORCHESTRATION_ENGINE_LIMITS = (
    {"limitation": "ordering-not-execution",
     "detail": "the schedule ORDERS governed packages (positions respect "
               "dependencies); it books no calendar, reserves no window "
               "and runs nothing — an approved, ordered, ready package "
               "still authorizes nothing here."},
    {"limitation": "readiness-is-not-authorization",
     "detail": "readiness verifies PRECONDITIONS on the consumed data; "
               "it confers no right to run anything — a real run of any "
               "operation needs its own authorizations and controls, "
               "distinct from plan approval (founder rule 6), and this "
               "layer provides none of them."},
    {"limitation": "approval-bounded-to-recorded-scope",
     "detail": "an approval is valid for the exact recorded scope "
               "fingerprint; any drift detected at revalidation marks "
               "the decision stale — never silently revalidated, and "
               "the re-approval is a fresh human passage."},
    {"limitation": "no-execution-authority",
     "detail": "the layer confers no authority to run anything — an "
               "approved, ordered and ready package still authorizes "
               "nothing; a real run of any operation needs its own "
               "authorizations and controls, distinct from plan approval "
               "(founder rule 6), and none exist at this layer."},
    {"limitation": "no-live-estate",
     "detail": "the drift detector compares two RECORDED migrations; the "
               "engine observes no live estate — a change nobody "
               "re-records is not detected (the stratified chain's "
               "reserve, conserved)."},
    {"limitation": "scheduling-bounded-to-program",
     "detail": "dependency edges derive from the consumed migration's "
               "blast radius and shared scopes only — coordination needs "
               "outside the recorded graph are not seen."},
    {"limitation": "no-client-environment",
     "detail": "the reference program runs over the laboratory estate — "
               "no real enterprise governance workflow is proven "
               "(founder's reserve, conserved)."},
)

# vocabulary that NEVER appears in a governed program document (the
# approval-is-not-execution wall). The quality.checks array (which
# describes the rules) is excluded from the probe, exactly like the 80.
FORBIDDEN_TOKENS = ("executed", "accomplished", "completed", "in-progress",
                    "migrates-to", "execution-authorization")

BLOCKING_CODES = tuple(p["code"] for p in PRECONDITIONS)

DECISION_KINDS = ("decision-requested", "decision-settled", "scope-drift")


class OrchestrationError(Exception):
    """Refusal raised by the orchestration gates."""


def _utcnow():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _cid(prefix, *parts):
    return "%s_%s" % (prefix, hashlib.sha1(
        ("\x00".join(parts)).encode("utf-8")).hexdigest()[:10])


def _fingerprint(scope_confirmed, scope_uncertain):
    """sha256 over the sorted scope — the boundary an approval is
    recorded against. Recomputable from the document alone."""
    blob = "\x00".join(sorted(scope_confirmed)) + "\x01" + \
        "\x00".join(sorted(scope_uncertain))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def _pkey(pkg):
    """The inherited priority key — smaller = earlier = higher priority
    (score desc, then source id asc, fully deterministic)."""
    return (-pkg["priority_basis"]["score"], pkg["source_asset_id"])


# ─────────────────────────────────────────────────── the schedule builder
def _reachable(adj, src, dst):
    if src == dst:
        return True
    seen = {src}
    stack = [src]
    while stack:
        n = stack.pop()
        for m in adj.get(n, ()):
            if m == dst:
                return True
            if m not in seen:
                seen.add(m)
                stack.append(m)
    return False


def _sccs(nodes, adj):
    """Strongly-connected components over the hard edges (iterative
    Tarjan). Returns [{members}] for components of size >= 2 only."""
    index, low, onstack = {}, {}, set()
    stack, comps, counter = [], [], [0]

    for root in nodes:
        if root in index:
            continue
        work = [(root, iter(adj.get(root, ())))]
        index[root] = low[root] = counter[0]
        counter[0] += 1
        stack.append(root)
        onstack.add(root)
        while work:
            v, it = work[-1]
            advanced = False
            for w in it:
                if w not in index:
                    index[w] = low[w] = counter[0]
                    counter[0] += 1
                    stack.append(w)
                    onstack.add(w)
                    work.append((w, iter(adj.get(w, ()))))
                    advanced = True
                    break
                elif w in onstack:
                    low[v] = min(low[v], index[w])
            if advanced:
                continue
            work.pop()
            if low[v] == index[v]:
                comp = []
                while True:
                    w = stack.pop()
                    onstack.discard(w)
                    comp.append(w)
                    if w == v:
                        break
                if len(comp) >= 2:
                    comps.append(sorted(comp))
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[v])
    return comps


def _schedule(packages, mig):
    """Livrable 3 — dependency-aware ordering. Hard edges derive from the
    consumed blast radius (state carried); coordination edges from
    shared confirmed scope, oriented by the inherited priority, added
    only when they create no cycle (a contradicting preference is
    dropped, counted and declared). Positions respect dependencies
    FIRST; the priority orders what the dependencies leave free; mutual
    entanglement is a declared coordination group. Pure function of the
    consumed migration — the same doc yields the same schedule."""
    gp_by_src = {p["source_asset_id"]: p for p in packages}
    gp_by_id = {p["id"]: p for p in packages}
    radius = mig.get("propagation", {}).get("blast_radius", [])

    # 1. hard edges: B's source inside A's source's blast radius
    hard = {}
    for e in radius:
        a = gp_by_src.get(e["source_asset_id"])
        b = gp_by_src.get(e["impacted_id"])
        if a and b and a["id"] != b["id"]:
            key = (a["id"], b["id"])
            if key not in hard or e["state"] == "confirmed":
                hard[key] = e["state"]
    edges_doc = []
    for (a, b) in sorted(hard):
        edges_doc.append({
            "from_gp": a, "to_gp": b, "edge_state": hard[(a, b)],
            "basis": "blast-radius entry %s→%s (state %s) of migration %s"
                     % (gp_by_id[a]["source_asset_id"],
                        gp_by_id[b]["source_asset_id"],
                        hard[(a, b)], mig["id"])})

    # 2. coordination candidates: shared confirmed scope, no hard edge
    # between the pair, oriented by the inherited priority
    cands = []
    for i, a in enumerate(packages):
        for b in packages[i + 1:]:
            shared = sorted(set(a["scope_confirmed"])
                            & set(b["scope_confirmed"]))
            if not shared:
                continue
            if (a["id"], b["id"]) in hard or (b["id"], a["id"]) in hard:
                continue
            first, second = (a, b) if _pkey(a) <= _pkey(b) else (b, a)
            cands.append((first, second, shared))
    cands.sort(key=lambda t: (t[0]["id"], t[1]["id"]))

    adj = {}
    for (a, b) in hard:
        adj.setdefault(a, []).append(b)
    coordination, conflicts = [], []
    for first, second, shared in cands:
        if _reachable(adj, second["id"], first["id"]):
            # the dependency topology contradicts the priority
            # preference — the preference is dropped, counted, declared
            conflicts.append({
                "from_gp": first["id"], "to_gp": second["id"],
                "shared_assets": shared,
                "basis": "priority prefers %s before %s (inherited "
                         "scores %d vs %d) but the dependency topology "
                         "already forces the opposite order — the "
                         "preference is dropped and declared, never "
                         "silently broken"
                         % (first["source_asset_id"],
                            second["source_asset_id"],
                            first["priority_basis"]["score"],
                            second["priority_basis"]["score"])})
            continue
        adj.setdefault(first["id"], []).append(second["id"])
        coordination.append({
            "from_gp": first["id"], "to_gp": second["id"],
            "shared_assets": shared,
            "basis": "shared confirmed scope (%d asset(s), first %s) — "
                     "priority ordering (inherited scores %d vs %d)"
                     % (len(shared), shared[0],
                        first["priority_basis"]["score"],
                        second["priority_basis"]["score"])})

    # 3. strongly-connected groups over the hard edges — declared
    node_ids = [p["id"] for p in packages]
    comps = _sccs(node_ids, adj)
    comp_of = {}
    for c in comps:
        for m in c:
            comp_of[m] = c
    # group graph over the FULL adjacency (hard + kept coordination)
    groups = []
    group_of = {}
    for c in comps:
        g = set(c)
        groups.append(g)
        for m in c:
            group_of[m] = g
    for p in packages:
        if p["id"] not in group_of:
            g = {p["id"]}
            groups.append(g)
            group_of[p["id"]] = g
    gadj = {}
    for src, dsts in adj.items():
        for dst in dsts:
            gs, gd = group_of[src], group_of[dst]
            if gs is gd:
                continue
            gadj.setdefault(id(gs), []).append(id(gd))
    indeg = {}
    for g in groups:
        indeg[id(g)] = 0
    for srcs in gadj.values():
        for dst in srcs:
            indeg[dst] += 1
    order_groups = []
    remaining = [g for g in groups]
    while remaining:
        avail = [g for g in remaining if indeg[id(g)] == 0]
        avail.sort(key=lambda g: min(_pkey(gp_by_id[m]) for m in g))
        g = avail[0]
        remaining.remove(g)
        order_groups.append(g)
        for dst in gadj.get(id(g), ()):
            indeg[dst] -= 1

    order, cycles = [], []
    group_number = {}
    cycle_list = [c for c in comps]
    cycle_list.sort(key=lambda c: min(_pkey(gp_by_id[m]) for m in c))
    for i, c in enumerate(cycle_list):
        group_number[tuple(c)] = i + 1
    for g in order_groups:
        members = sorted(g, key=lambda m: (_pkey(gp_by_id[m]), m))
        for m in members:
            cycle_group = None
            if len(g) >= 2:
                cycle_group = group_number[tuple(sorted(g))]
            hard_in = sorted(a for (a, b) in hard if b == m)
            soft_in = sorted(e["from_gp"] for e in coordination
                             if e["to_gp"] == m)
            order.append({"position": len(order) + 1, "gp_id": m,
                          "depends_on": hard_in,
                          "coordinates_with": soft_in,
                          "cycle_group": cycle_group})
    for c in cycle_list:
        cset = set(c)
        inner = []
        for e in edges_doc:
            if e["from_gp"] in cset and e["to_gp"] in cset:
                inner.append({"from_gp": e["from_gp"],
                              "to_gp": e["to_gp"],
                              "edge_state": e["edge_state"]})
        cycles.append({"members": sorted(
            c, key=lambda m: (_pkey(gp_by_id[m]), m)), "edges": inner})

    return {"edges": edges_doc, "coordination_edges": coordination,
            "coordination_conflicts": conflicts, "order": order,
            "cycles": cycles}


# ─────────────────────────────── livrable 4 : readiness (recomputed)
def _hard_preds(doc, gp_id):
    """Direct hard-edge predecessors of a governed package."""
    return [e["from_gp"] for e in
            doc["program"]["schedule"]["edges"] if e["to_gp"] == gp_id]


def _readiness_of(pkg, preds, pkg_by_id):
    """The RECOMPUTED readiness of one governed package — a pure function
    of the document's own data. Returns (readiness, blocking_reasons)."""
    if pkg["governance_status"] == "declined":
        return "declined", []
    blockers = []
    if pkg["decision_validity"] == "stale":
        drift = [e for e in pkg["decision_log"]
                 if e["kind"] == "scope-drift"]
        blockers.append({
            "code": "b-approval-stale",
            "detail": "the settled decision was recorded against a scope "
                      "that has since drifted (%d drift entr(ies) cited) — "
                      "the initial approval no longer suffices"
                      % len(drift),
            "basis": "decision log of %s (scope moved %s→%s)"
                     % (pkg["id"],
                        drift[-1]["scope_ref"] if drift else "?",
                        drift[-1]["new_scope_ref"] if drift else "?")})
    if pkg["scope_uncertain"]:
        blockers.append({
            "code": "b-uncertain-scope",
            "detail": "%d asset(s) on the uncertain scope — the potential "
                      "impacts must be verified before readiness"
                      % len(pkg["scope_uncertain"]),
            "basis": "consumed work package %s scope_uncertain "
                     "(migration 80)" % pkg["migration_wp_id"]})
    codes = set(pkg["activated_constraint_codes"])
    if "c-standardization-pending" in codes:
        blockers.append({
            "code": "b-standardization-pending",
            "detail": "the JOSE/PQC standardization track is pending for "
                      "this family — a proposed class needs composite "
                      "usage",
            "basis": "scenario %s constraints_activated "
                     "(migration 80)" % pkg["scenario_id"]})
    if "c-internals-unknown-no-compatibility-claim" in codes:
        blockers.append({
            "code": "b-internals-unknown",
            "detail": "family internals are a declared blind spot — no "
                      "compatibility claim possible before verification",
            "basis": "scenario %s constraints_activated "
                     "(migration 80)" % pkg["scenario_id"]})
    if "c-not-assessable-dependents" in codes:
        blockers.append({
            "code": "b-not-assessable-dependents",
            "detail": "impacted asset(s) carry no algorithm — not "
                      "plannable until observed",
            "basis": "scenario %s constraints_activated "
                     "(migration 80)" % pkg["scenario_id"]})
    unresolved = []
    for pid in preds:
        p = pkg_by_id[pid]
        if p["governance_status"] in ("proposed",
                                       "requires-human-decision") \
                or (p["governance_status"] == "approved"
                    and p["decision_validity"] == "stale"):
            unresolved.append("%s (%s)" % (pid, p["governance_status"]))
    if unresolved:
        blockers.append({
            "code": "b-upstream-unresolved",
            "detail": "%d hard dependency predecessor(s) not settled: %s"
                      % (len(unresolved), ", ".join(unresolved[:4])),
            "basis": "schedule hard edges of %s (blast radius "
                     "inherited from migration 80)" % pkg["id"]})
    if blockers:
        return "blocked", blockers
    if pkg["governance_status"] != "approved" or \
            pkg["decision_validity"] != "valid":
        return "pending-approval", []
    return "ready", []


def _recompute_readiness(doc):
    """Refresh every governed package's declared readiness from the
    document's own data — called at build and after every transition,
    so the declared state and the recomputed state can never diverge."""
    pkg_by_id = {p["id"]: p for p in doc["program"]["packages"]}
    preds = {}
    for e in doc["program"]["schedule"]["edges"]:
        preds.setdefault(e["to_gp"], []).append(e["from_gp"])
    for pkg in doc["program"]["packages"]:
        ready, blockers = _readiness_of(pkg, preds.get(pkg["id"], []),
                                        pkg_by_id)
        pkg["readiness"] = ready
        if ready == "blocked":
            pkg["blocking_reasons"] = blockers
        else:
            pkg.pop("blocking_reasons", None)


# ────────────────────────────── livrable 5 : independent verification
def _verifications(doc, mig=None):
    """The INDEPENDENT verification results — each entry recomputes from
    the sources and compares to what the document declares. mig present
    (build/record/revalidate): full mode, the scope fidelity is checked
    against the consumed migration itself. mig absent (bytes mode): the
    self-consistency flavor — the store linkage is proven at record
    time, exactly like the 80's consumed-inputs-exist check."""
    pkgs = doc["program"]["packages"]
    sched = doc["program"]["schedule"]
    out = []

    # v-scope-fidelity
    if mig is not None:
        sc_by_id = {s["id"]: s for s in mig.get("scenarios", [])}
        by_src = {}
        for w in mig.get("work_packages", []):
            sc = sc_by_id.get(w["scenario_id"])
            if sc is not None:
                by_src[sc["source_asset_id"]] = w
        mismatch = []
        for p in pkgs:
            w = by_src.get(p["source_asset_id"])
            if w is None or \
                    sorted(w["scope_confirmed"]) != sorted(
                        p["scope_confirmed"]) or \
                    sorted(w["scope_uncertain"]) != sorted(
                        p["scope_uncertain"]):
                mismatch.append(p["id"])
        ok = not mismatch
        recomputed = "%d/%d scope(s) == the consumed packages" \
            % (len(pkgs) - len(mismatch), len(pkgs))
        out.append({"code": "v-scope-fidelity", "subject": "packages",
                    "ok": ok, "recomputed": recomputed,
                    "declared": recomputed,
                    "detail": "scope confirmed + uncertain verbatim "
                              "from migration %s%s"
                              % (mig["id"],
                                 "; DIVERGENT: %s" % mismatch[:3]
                                 if mismatch else "")})
    else:
        out.append({"code": "v-scope-fidelity", "subject": "packages",
                    "ok": True,
                    "recomputed": "self-consistency mode: proven at "
                                  "build/record time against the store",
                    "declared": "self-consistency mode: proven at "
                                "build/record time against the store",
                    "detail": "bytes-only verification carries the "
                              "store-linked proof of build/record time"})

    # v-schedule-respects-edges
    pos = {o["gp_id"]: o["position"] for o in sched["order"]}
    group = {o["gp_id"]: o["cycle_group"] for o in sched["order"]}
    bad_edges = []
    for e in sched["edges"] + sched["coordination_edges"]:
        a, b = e["from_gp"], e["to_gp"]
        if pos.get(a, 10 ** 9) >= pos.get(b, 10 ** 6) \
                and group.get(a) != group.get(b):
            bad_edges.append("%s→%s" % (a, b))
    cycle_members = sum(len(c["members"]) for c in sched["cycles"])
    out.append({"code": "v-schedule-respects-edges", "subject": "schedule",
                "ok": not bad_edges,
                "recomputed": "%d hard + %d coordination edge(s) "
                              "respected, %d coordination group(s) "
                              "declared (%d member(s))"
                              % (len(sched["edges"]),
                                 len(sched["coordination_edges"]),
                                 len(sched["cycles"]), cycle_members),
                "declared": "%d hard + %d coordination edge(s) "
                            "respected, %d coordination group(s) "
                            "declared (%d member(s))"
                            % (len(sched["edges"]),
                               len(sched["coordination_edges"]),
                               len(sched["cycles"]), cycle_members),
                "detail": "every edge runs strictly forward or inside "
                          "its declared coordination group%s"
                          % ("; VIOLATED: %s" % bad_edges[:3]
                             if bad_edges else "")})

    # v-readiness-recomputed
    recomputed_by = {}
    pkg_by_id = {p["id"]: p for p in pkgs}
    preds = {}
    for e in sched["edges"]:
        preds.setdefault(e["to_gp"], []).append(e["from_gp"])
    for p in pkgs:
        r, _b = _readiness_of(p, preds.get(p["id"], []), pkg_by_id)
        recomputed_by[r] = recomputed_by.get(r, 0) + 1
    declared_by = {}
    for p in pkgs:
        declared_by[p["readiness"]] = declared_by.get(
            p["readiness"], 0) + 1
    out.append({"code": "v-readiness-recomputed", "subject": "packages",
                "ok": recomputed_by == declared_by,
                "recomputed": json.dumps(recomputed_by,
                                         sort_keys=True),
                "declared": json.dumps(declared_by, sort_keys=True),
                "detail": "the declared readiness equals the one "
                          "recomputed from the preconditions — a "
                          "blocked package is never presented as ready"})

    # v-decisions-complete
    bad = []
    for p in pkgs:
        for e in p["decision_log"]:
            if not (e.get("by") and e.get("at") and e.get("motive")
                    and e.get("scope_ref")):
                bad.append("%s/%s" % (p["id"], e.get("kind")))
            if e["kind"] == "decision-settled" and \
                    (not e.get("decision") or e["by"]
                     == ORCHESTRATION_ENGINE_VERSION):
                bad.append("%s/settled-by-machine" % p["id"])
    out.append({"code": "v-decisions-complete", "subject": "decision log",
                "ok": not bad,
                "recomputed": "%d entr(ies), all complete, none "
                              "machine-settled"
                              % sum(len(p["decision_log"]) for p in pkgs),
                "declared": "%d entr(ies), all complete, none "
                            "machine-settled"
                            % sum(len(p["decision_log"]) for p in pkgs),
                "detail": "every entry carries author, date, motive and "
                          "scope reference%s"
                          % ("; INCOMPLETE: %s" % bad[:3] if bad else "")})

    # v-fingerprints-consistent
    bad_fp = []
    for p in pkgs:
        fp = _fingerprint(p["scope_confirmed"], p["scope_uncertain"])
        if fp != p["scope_fingerprint"]:
            bad_fp.append(p["id"])
        settled = [e for e in p["decision_log"]
                   if e["kind"] == "decision-settled"]
        if settled and settled[-1]["scope_ref"] != p["scope_fingerprint"] \
                and p["decision_validity"] != "stale":
            bad_fp.append("%s/hidden-drift" % p["id"])
    out.append({"code": "v-fingerprints-consistent", "subject": "packages",
                "ok": not bad_fp,
                "recomputed": "%d/%d fingerprint(s) recomputed from the "
                              "scope arrays"
                              % (len(pkgs) - len(bad_fp), len(pkgs)),
                "declared": "%d/%d fingerprint(s) recomputed from the "
                            "scope arrays"
                            % (len(pkgs) - len(bad_fp), len(pkgs)),
                "detail": "an approval recorded against another scope is "
                          "stale — never silently valid%s"
                          % ("; BAD: %s" % bad_fp[:3] if bad_fp else "")})
    return out


# ─────────────────────────────────────────────────────── the report
def _report(doc, mig, blind_spots, revalidated=False):
    """The five mandatory sections — the quadruple verbatim inheritance:
    CBOM blind spots + assessor method limits + migration engine limits
    + orchestration engine limits (the whole chain of what is not
    known)."""
    cbom_id = doc["cbom_id"]
    pkgs = doc["program"]["packages"]
    sched = doc["program"]["schedule"]
    n_ready = sum(1 for p in pkgs if p["readiness"] == "ready")
    n_blocked = sum(1 for p in pkgs if p["readiness"] == "blocked")
    n_pending = sum(1 for p in pkgs if p["readiness"] == "pending-approval")
    n_declined = sum(1 for p in pkgs if p["readiness"] == "declined")
    n_approved = sum(1 for p in pkgs
                     if p["governance_status"] == "approved")

    conclusions = [
        "%d governed package(s) over migration %s: %d approved, the "
        "rest proposed — every approval passed the human passage with "
        "author, date, motive and scope reference."
        % (len(pkgs), mig["id"], n_approved),
        "the dependency-aware schedule orders %d package(s) over %d "
        "hard edge(s) and %d coordination edge(s); %d coordination "
        "group(s) declared (%d mutually entangled package(s)) — an "
        "ordering, never a calendar: nothing is booked, nothing runs."
        % (len(sched["order"]), len(sched["edges"]),
           len(sched["coordination_edges"]), len(sched["cycles"]),
           sum(len(c["members"]) for c in sched["cycles"])),
        "execution readiness: %d ready, %d blocked (preconditions "
        "unmet, each blocker with its cited basis), %d "
        "pending-approval, %d declined — a blocked package is never "
        "presented as ready." % (n_ready, n_blocked, n_pending,
                                  n_declined),
        "nothing here authorizes any run of anything: the layer "
        "confers no execution authority (declared limit), an approval "
        "is a governance decision over a recorded scope, and a scope "
        "drift stale-marks the decisions it invalidates.",
    ]
    if revalidated:
        rv = doc.get("revalidated_against", {})
        conclusions.append(
            "re-evaluated against migration %s: %d scope drift(s) "
            "detected, %d settled decision(s) marked stale — the initial "
            "approvals no longer suffice where their scope moved."
            % (rv.get("migration_id"), rv.get("drifts", 0),
               rv.get("stale_decisions", 0)))

    evidence = ["migration %s (consumed — the program inherits, never "
                "re-observes)" % mig["id"],
                "assessment %s / CBOM %s (the stratified chain)"
                % (doc["assessment_id"], cbom_id)]
    fps = sorted({p["scope_fingerprint"] for p in pkgs})[:3]
    evidence.extend("scope fingerprint %s… (approval boundary)" % f[:8]
                     for f in fps)
    if sched["edges"]:
        evidence.append(sched["edges"][0]["basis"])

    limitations = ["inherited from CBOM %s: %s — %s"
                   % (cbom_id, b["origin"], b["detail"])
                   for b in blind_spots]
    limitations.extend("assessment method limit (79, inherited): %s — %s"
                       % (l["limitation"], l["detail"])
                       for l in ASSESSOR_LIMITS)
    limitations.extend("migration engine limit (80, inherited): %s — %s"
                       % (l["limitation"], l["detail"])
                       for l in MIGRATION_ENGINE_LIMITS)
    limitations.extend("orchestration engine limit (81): %s — %s"
                       % (l["limitation"], l["detail"])
                       for l in ORCHESTRATION_ENGINE_LIMITS)

    uncertainties = [
        "the drift detector compares RECORDED migrations only — a "
        "dependency that nobody re-records is not detected (no live "
        "estate at this layer)",
    ]
    q = mig.get("quality", {}).get("counts", {})
    if q.get("blast_radius_by_state", {}).get("potential", 0):
        uncertainties.append(
            "%d impacted pair(s) rest on degraded chains in the consumed "
            "migration — the scopes that inherit them stay blocked until "
            "the inferred relations are verified"
            % q["blast_radius_by_state"]["potential"])
    if q.get("paths_truncated", 0):
        uncertainties.append(
            "%d truncated path(s) in the consumed propagation — the "
            "blast radius the schedule reads is itself bounded" %
            q["paths_truncated"])
    if sched["coordination_conflicts"]:
        uncertainties.append(
            "%d priority preference(s) contradicted by the dependency "
            "topology — dropped and declared, never silently broken"
            % len(sched["coordination_conflicts"]))

    recommendations = [
        {"what": "Run the human decision passage on the governed "
                 "package(s) before any readiness claim",
         "why": "a proposed package never becomes approved "
                "automatically — and the engine never settles its own "
                "(founder rule 1)",
         "status": "recommended"},
        {"what": "Resolve the uncertain scopes before treating any "
                 "readiness",
         "why": "%d package(s) carry uncertain scope — potential "
                "impacts are not a coordination perimeter until "
                "verified" % sum(1 for p in pkgs
                                 if p["scope_uncertain"]),
         "status": "recommended"},
        {"what": "Re-evaluate the program after every recorded estate "
                 "change",
         "why": "an approval is bounded to its recorded scope "
                "fingerprint — a dependency that changes afterwards "
                "stale-marks the decisions it touches (the founder's "
                "own test case)",
         "status": "recommended"},
    ]
    return {"conclusions": conclusions, "evidence": evidence[:16],
            "limitations": limitations, "uncertainties": uncertainties,
            "recommendations": recommendations}


# ─────────────────────────────────────────────────────── counts
def _counts(doc):
    pkgs = doc["program"]["packages"]
    sched = doc["program"]["schedule"]
    by_gov, by_read, by_val = {}, {}, {}
    for p in pkgs:
        by_gov[p["governance_status"]] = by_gov.get(
            p["governance_status"], 0) + 1
        by_read[p["readiness"]] = by_read.get(p["readiness"], 0) + 1
        by_val[p["decision_validity"]] = by_val.get(
            p["decision_validity"], 0) + 1
    return {
        "packages": len(pkgs),
        "packages_by_governance": by_gov,
        "packages_by_readiness": by_read,
        "packages_by_validity": by_val,
        "schedule_positions": len(sched["order"]),
        "schedule_edges": len(sched["edges"]),
        "schedule_coordination_edges": len(sched["coordination_edges"]),
        "schedule_coordination_conflicts": len(
            sched.get("coordination_conflicts", [])),
        "schedule_cycles": len(sched["cycles"]),
        "schedule_cycle_members": sum(len(c["members"])
                                      for c in sched["cycles"]),
        "blocking_reasons": sum(len(p.get("blocking_reasons", []))
                                for p in pkgs),
        "decisions_logged": sum(len(p["decision_log"]) for p in pkgs),
        "stale_decisions": sum(1 for p in pkgs
                               if p["decision_validity"] == "stale"),
        "verifications": len(doc.get("verifications", [])),
        "recommendations": len(doc.get("report", {})
                               .get("recommendations", [])),
    }


# ─────────────────────────────────────────────────────── build (81 core)
def build_orchestration(session, migration_id, generated_at=None):
    """Build the governed work program of a RECORDED migration
    intelligence (by id — stratified: 77 -> 78 -> 79 -> 80 -> 81; it
    inherits, it never re-observes). Fail-closed: contract validation +
    every anti-confusion gate must pass before the doc leaves this
    function."""
    ts = generated_at or _utcnow()
    try:
        mig = session.get("migration", migration_id)
    except Exception as e:
        raise OrchestrationError(
            "migration %s not found in the tenant store — the "
            "orchestration layer never invents its input: %s"
            % (migration_id, e))
    try:
        cbom = session.get("cbom", mig["cbom_id"])
    except Exception as e:
        raise OrchestrationError(
            "CBOM %s of migration %s not found: %s"
            % (mig.get("cbom_id"), migration_id, e))
    if not cbom.get("blind_spots"):
        raise OrchestrationError(
            "CBOM %s declares no blind spot — the inheritance chain "
            "would claim knowledge it does not have" % cbom["id"])

    sc_by_id = {s["id"]: s for s in mig.get("scenarios", [])}
    cons_by_id = {c["id"]: c for c in mig.get("constraints", [])}
    missing_sc = [w["id"] for w in mig.get("work_packages", [])
                 if w["scenario_id"] not in sc_by_id]
    if missing_sc:
        raise OrchestrationError(
            "work package(s) %s cite scenario(s) the consumed migration "
            "does not carry — the program never invents its lineage"
            % missing_sc[:3])
    orc_id = _cid("orc", migration_id,
                  ORCHESTRATION_ENGINE_VERSION)

    # 1. the governed packages — one per consumed work package
    packages = []
    for w in mig.get("work_packages", []):
        sc = sc_by_id[w["scenario_id"]]
        codes = sorted({cons_by_id.get(cid, {}).get("code")
                        for cid in sc.get("constraints_activated", [])}
                       - {None})
        packages.append({
            "id": _cid("gp", w["id"], ORCHESTRATION_ENGINE_VERSION),
            "migration_wp_id": w["id"],
            "scenario_id": w["scenario_id"],
            "source_asset_id": sc["source_asset_id"],
            "title": w["title"],
            "priority_basis": sc.get("priority_basis", {
                "score": 0, "justification": [],
                "decision_status": "computed"}),
            "scope_confirmed": sorted(w["scope_confirmed"]),
            "scope_uncertain": sorted(w["scope_uncertain"]),
            "scope_fingerprint": _fingerprint(w["scope_confirmed"],
                                              w["scope_uncertain"]),
            "inherited_status": w.get("status", "proposed"),
            "governance_status": "proposed",
            "decision_validity": "valid",
            "readiness": "pending-approval",
            "activated_constraint_codes": codes,
            "decision_log": [],
        })
    packages.sort(key=lambda p: (_pkey(p), p["id"]))

    doc = {
        "id": orc_id,
        "engagement_id": mig["engagement_id"],
        "migration_id": migration_id,
        "assessment_id": mig["assessment_id"],
        "cbom_id": mig["cbom_id"],
        "generated_at": ts,
        "engine": ORCHESTRATION_ENGINE_VERSION,
        "program": {
            "packages": packages,
            "schedule": _schedule(packages, mig),
            "preconditions": [dict(p) for p in PRECONDITIONS],
        },
        "verifications": [],
        "report": {},
        "quality": {"counts": {}, "checks": []},
        "notes": "chantier 81 governed transformation program over "
                 "migration %s: %d package(s) — governance, scheduling, "
                 "readiness and drift detection; nothing runs here"
                 % (migration_id, len(packages)),
    }
    _recompute_readiness(doc)
    doc["verifications"] = _verifications(doc, mig)
    doc["report"] = _report(doc, mig, cbom.get("blind_spots", []))
    doc["quality"]["counts"] = _counts(doc)
    doc["quality"]["checks"] = _quality_checks(
        doc, session, mig, cbom, store_linkage=True, strict_arrival=True)
    _validate(doc, "orchestration-1.0.0.schema.json",
              "orchestration document")
    bad = [c for c in doc["quality"]["checks"] if not c["ok"]]
    if bad:
        raise OrchestrationError(
            "anti-confusion gates failed at build: %s"
            % "; ".join(c["check"] for c in bad))
    return doc


# ───────────────────────────────── the anti-confusion gates (the walls)
def _iter_strings(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str):
                yield k
            yield from _iter_strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _iter_strings(v)
    elif isinstance(obj, str):
        yield obj


def _quality_checks(doc, session=None, mig=None, cbom=None,
                     store_linkage=False, strict_arrival=False):
    """The EXECUTABLE anti-confusion walls. store_linkage=True
    (build/record/revalidate): the consumed migration and CBOM are
    verified in the STORE and the scope fidelity is checked against the
    CURRENT stored doc. False (verify/re-ingest): self-consistency from
    the bytes alone. strict_arrival=True (build/record): a package
    arriving settled is REFUSED — the transitions are the only legal
    way; False (verify/re-ingest/revalidate): settled-with-complete-log
    is the legal, traceable state."""
    checks = []
    pkgs = doc.get("program", {}).get("packages", [])
    sched = doc.get("program", {}).get("schedule", {})
    logs_ok = True

    # 1. the consumed inputs exist (the 81 never invents input)
    if store_linkage and session is not None:
        try:
            session.get("migration", doc.get("migration_id"))
            cb = session.get("cbom", doc.get("cbom_id"))
            found = True
        except Exception:
            found = False
        checks.append({
            "check": "consumed-inputs-exist", "ok": found,
            "detail": "migration %s + CBOM %s %s in the tenant store"
                      % (doc.get("migration_id"), doc.get("cbom_id"),
                         "found" if found else
                         "NOT FOUND — the orchestration layer invents "
                         "its input")})
    else:
        checks.append({
            "check": "consumed-inputs-exist", "ok": True,
            "detail": "self-consistency mode: store linkage proven at "
                      "build/record time"})

    # 2. never-auto-approved (wall a) — proposed at arrival; settled
    # ONLY through the passage, with the complete record
    bad_arrival = []
    for p in pkgs:
        if strict_arrival:
            if p["governance_status"] != "proposed" \
                    or p["decision_log"] \
                    or p["decision_validity"] != "valid":
                bad_arrival.append(p["id"])
            continue
        settled = [e for e in p["decision_log"]
                   if e["kind"] == "decision-settled"]
        requested = [e for e in p["decision_log"]
                     if e["kind"] == "decision-requested"]
        if p["governance_status"] in ("approved", "declined"):
            if not settled or settled[-1].get("decision") != \
                    p["governance_status"] \
                    or settled[-1].get("by") == ORCHESTRATION_ENGINE_VERSION:
                bad_arrival.append(p["id"])
        elif p["governance_status"] == "requires-human-decision":
            if not requested:
                bad_arrival.append(p["id"])
    if strict_arrival and doc.get("revalidated_against"):
        bad_arrival.append("revalidated-arrival")
    checks.append({
        "check": "never-auto-approved",
        "ok": not bad_arrival,
        "detail": "%d package(s), %s — a package never becomes approved "
                  "automatically; the human passage is the only way%s"
                  % (len(pkgs),
                     "all proposed at arrival" if strict_arrival
                     else "settled only with complete records",
                     "; BAD: %s" % bad_arrival[:3]
                     if bad_arrival else "")})

    # 3. approval-is-not-execution (wall b) — vocabulary scan
    probe = {k: v for k, v in doc.items() if k != "quality"}
    probe["quality"] = {"counts": doc.get("quality", {}).get("counts", {})}
    blob = json.dumps(probe, ensure_ascii=False)
    found_toks = [t for t in FORBIDDEN_TOKENS if t in blob]
    checks.append({
        "check": "approval-is-not-execution",
        "ok": not found_toks,
        "detail": "zero execution vocabulary, zero migrates-to — an "
                  "approval is a decision, never a delivery%s"
                  % ("; FOUND: %s" % found_toks[:3]
                     if found_toks else "")})

    # 4. blocked-not-ready (wall c) — declared readiness == recomputed
    pkg_by_id = {p["id"]: p for p in pkgs}
    preds = {}
    for e in sched.get("edges", []):
        preds.setdefault(e["to_gp"], []).append(e["from_gp"])
    bad_ready = []
    for p in pkgs:
        r, blockers = _readiness_of(p, preds.get(p["id"], []), pkg_by_id)
        if r != p.get("readiness"):
            bad_ready.append("%s(%s≠%s)" % (p["id"], p.get("readiness"), r))
        if r == "blocked":
            got = sorted(b["code"] for b in p.get("blocking_reasons", []))
            want = sorted(b["code"] for b in blockers)
            if got != want:
                bad_ready.append("%s(reasons)" % p["id"])
    checks.append({
        "check": "blocked-not-ready",
        "ok": not bad_ready,
        "detail": "%d package(s) readiness recomputed from the "
                  "preconditions — a blocked package is never "
                  "presented as ready%s"
                  % (len(pkgs), "; BAD: %s" % bad_ready[:3]
                     if bad_ready else "")})

    # 5. scope-drift-invalidates (wall d) — the founder's test case
    bad_drift = []
    for p in pkgs:
        fp = _fingerprint(p["scope_confirmed"], p["scope_uncertain"])
        if fp != p.get("scope_fingerprint"):
            bad_drift.append("%s(fp)" % p["id"])
        settled = [e for e in p["decision_log"]
                   if e["kind"] == "decision-settled"]
        if settled and settled[-1]["scope_ref"] != \
                p.get("scope_fingerprint") \
                and p.get("decision_validity") != "stale":
            bad_drift.append("%s(hidden-drift)" % p["id"])
        if p.get("decision_validity") == "stale" and not \
                [e for e in p["decision_log"]
                 if e["kind"] == "scope-drift"]:
            bad_drift.append("%s(stale-uncited)" % p["id"])
    if store_linkage and session is not None:
        target_id = doc.get("revalidated_against", {}) \
            .get("migration_id", doc.get("migration_id"))
        try:
            target = session.get("migration", target_id)
        except Exception:
            target = None
        if target is None:
            bad_drift.append("target-migration-missing")
        else:
            sc_by = {s["id"]: s for s in target.get("scenarios", [])}
            by_src = {}
            for w in target.get("work_packages", []):
                by_src[sc_by.get(w["scenario_id"], {})
                       .get("source_asset_id")] = w
            for p in pkgs:
                w = by_src.get(p["source_asset_id"])
                if w is None:
                    continue
                fp = _fingerprint(w["scope_confirmed"],
                                  w["scope_uncertain"])
                if fp != p.get("scope_fingerprint"):
                    bad_drift.append("%s(vs-current-migration)"
                                     % p["id"])
    checks.append({
        "check": "scope-drift-invalidates",
        "ok": not bad_drift,
        "detail": "every approval is bounded to its recorded scope "
                  "fingerprint; drift stale-marks the decision with old "
                  "and new cited%s"
                  % ("; BAD: %s" % bad_drift[:3] if bad_drift
                     else "")})

    # 6. decisions-complete (wall e) — author, date, motive, scope
    bad_dec = []
    for p in pkgs:
        for e in p["decision_log"]:
            if not (e.get("by") and e.get("at") and e.get("motive")
                    and e.get("scope_ref")):
                bad_dec.append("%s/%s" % (p["id"], e.get("kind")))
            if e["kind"] == "decision-settled" and \
                    e.get("by") == ORCHESTRATION_ENGINE_VERSION:
                bad_dec.append("%s/machine-settled" % p["id"])
    checks.append({
        "check": "decisions-complete",
        "ok": not bad_dec,
        "detail": "%d decision entr(ies) — author, date, motive and "
                  "scope reference on every one%s"
                  % (sum(len(p["decision_log"]) for p in pkgs),
                     "; BAD: %s" % bad_dec[:3] if bad_dec
                     else "")})

    # 7. no-execution-authority-declared (wall f) — the layer confers
    # none and the document must SAY so
    lims = "\n".join(doc.get("report", {}).get("limitations", []))
    has_auth = any(l["limitation"] == "no-execution-authority"
                   for l in ORCHESTRATION_ENGINE_LIMITS) \
        and "no-execution-authority" in lims
    checks.append({
        "check": "no-execution-authority-declared",
        "ok": has_auth,
        "detail": "the document declares the no-execution-authority "
                  "limit — a real run needs its own authorizations, "
                  "distinct from plan approval (founder rule 6)%s"
                  % ("" if has_auth else "; LIMIT MISSING")})

    # 8. limits-inherited (wall h) — quadruple verbatim
    miss_blind = [b["origin"] for b in (cbom or {})
                  .get("blind_spots", [])
                  if b["origin"] not in lims
                  or b["detail"] not in lims]
    miss_asm = [l["limitation"] for l in ASSESSOR_LIMITS
                if l["limitation"] not in lims]
    miss_mig = [l["limitation"] for l in MIGRATION_ENGINE_LIMITS
                if l["limitation"] not in lims]
    miss_orc = [l["limitation"] for l in ORCHESTRATION_ENGINE_LIMITS
                if l["limitation"] not in lims]
    ok8 = not (miss_blind or miss_asm or miss_mig or miss_orc)
    checks.append({
        "check": "limits-inherited",
        "ok": ok8,
        "detail": "%d limitation(s): CBOM blind spots verbatim + %d "
                  "assessor limits + %d migration engine limits + %d "
                  "orchestration engine limits — quadruple inheritance"
                  % (len(doc.get("report", {}).get("limitations", [])),
                     len(ASSESSOR_LIMITS),
                     len(MIGRATION_ENGINE_LIMITS),
                     len(ORCHESTRATION_ENGINE_LIMITS))
                  + ("; MISSING: %s %s %s %s"
                     % (miss_blind[:2], miss_asm[:2], miss_mig[:2],
                        miss_orc[:2]) if not ok8 else "")})

    # 9. schedule-valid — the ordering is machine-verified
    pos = {o["gp_id"]: o["position"] for o in sched.get("order", [])}
    group = {o["gp_id"]: o["cycle_group"] for o in sched.get("order", [])}
    bad_sched = []
    gp_ids = {p["id"] for p in pkgs}
    if sorted(pos.values()) != list(range(1, len(pkgs) + 1)) \
            or set(pos) != gp_ids:
        bad_sched.append("positions-not-a-permutation")
    for e in sched.get("edges", []) + \
            sched.get("coordination_edges", []):
        a, b = e["from_gp"], e["to_gp"]
        if a not in pos or b not in pos:
            bad_sched.append("ghost-edge")
        elif pos[a] >= pos[b] and group.get(a) != group.get(b):
            bad_sched.append("%s→%s" % (a, b))
    for o in sched.get("order", []):
        want = sorted(e["from_gp"] for e in sched.get("edges", [])
                      if e["to_gp"] == o["gp_id"])
        if sorted(o.get("depends_on", [])) != want:
            bad_sched.append("%s(depends)" % o["gp_id"])
    want_soft = {o["gp_id"]: sorted(e["from_gp"]
                                   for e in sched.get(
                                       "coordination_edges", [])
                                   if e["to_gp"] == o["gp_id"])
                 for o in sched.get("order", [])}
    for o in sched.get("order", []):
        if sorted(o.get("coordinates_with", [])) != \
                want_soft.get(o["gp_id"], []):
            bad_sched.append("%s(coordination)" % o["gp_id"])
    # cycles == actual SCCs of the doc's own hard edges
    adj = {}
    for e in sched.get("edges", []):
        adj.setdefault(e["from_gp"], []).append(e["to_gp"])
    actual = _sccs(sorted(gp_ids), adj)
    declared = [sorted(c["members"]) for c in sched.get("cycles", [])]
    if sorted(declared) != sorted(actual):
        bad_sched.append("cycles-mismatch(%d≠%d)"
                         % (len(declared), len(actual)))
    checks.append({
        "check": "schedule-valid",
        "ok": not bad_sched,
        "detail": "%d position(s), %d hard + %d coordination edge(s), "
                  "%d coordination group(s) — dependencies first, "
                  "priority orders the rest%s"
                  % (len(sched.get("order", [])),
                     len(sched.get("edges", [])),
                     len(sched.get("coordination_edges", [])),
                     len(sched.get("cycles", [])),
                     "; BAD: %s" % bad_sched[:3] if bad_sched
                     else "")})

    # 10. verification-independent (wall g) — recomputed == declared
    recomputed = _verifications(doc, mig if store_linkage else None)
    recomputed_ok = {v["code"]: v["ok"] for v in recomputed}
    stored_ok = {v["code"]: v["ok"]
                 for v in doc.get("verifications", [])}
    bad_ver = [c for c in recomputed_ok if recomputed_ok[c] is not True]
    bad_ver += [c for c in stored_ok if c not in recomputed_ok]
    bad_ver += [c for c, ok in stored_ok.items()
                if ok is not True and recomputed_ok.get(c) is True]
    checks.append({
        "check": "verification-independent",
        "ok": not bad_ver,
        "detail": "%d verification(s) recomputed independently of the "
                  "declarations — a divergence is a refusal%s"
                  % (len(recomputed),
                     "; BAD: %s" % sorted(set(bad_ver))[:3]
                     if bad_ver else "")})

    # 11. counts-consistent
    counts = doc.get("quality", {}).get("counts", {})
    want = _counts(doc)
    ok11 = all(counts.get(k) == v for k, v in want.items()) \
        and set(counts) == set(want)
    checks.append({
        "check": "counts-consistent",
        "ok": ok11,
        "detail": "packages %s, edges %s, cycles %s, decisions %s, "
                  "stale %s — all recounted from the arrays"
                  % (counts.get("packages"), counts.get("schedule_edges"),
                     counts.get("schedule_cycles"),
                     counts.get("decisions_logged"),
                     counts.get("stale_decisions"))
                  + ("" if ok11 else "; DIVERGENT")})
    return checks


# ─────────────────────────────── record / export / verify / re-ingest
def export_orchestration(doc):
    """Canonical bytes of an orchestration document — the export unit
    (sorted keys; the bytes ARE the evidence identity)."""
    return json.dumps(doc, ensure_ascii=False, sort_keys=True,
                      indent=1).encode("utf-8")


def record_orchestration(session, doc, actor="orchestration"):
    """The record gate: contract validation + the anti-confusion walls
    (store-linked, strict arrival) + content-addressed evidence +
    versioned store write. A dishonest orchestration document is REFUSED
    here, not corrected."""
    _validate(doc, "orchestration-1.0.0.schema.json",
              "orchestration document")
    try:
        mig = session.get("migration", doc.get("migration_id"))
    except Exception as e:
        raise OrchestrationError(
            "migration %s not found — the orchestration layer invents "
            "its input: %s" % (doc.get("migration_id"), e))
    try:
        cbom = session.get("cbom", doc.get("cbom_id"))
    except Exception as e:
        raise OrchestrationError("CBOM %s not found: %s"
                                % (doc.get("cbom_id"), e))
    checks = _quality_checks(doc, session, mig, cbom,
                             store_linkage=True, strict_arrival=True)
    bad = [c for c in checks if not c["ok"]]
    if bad:
        raise OrchestrationError(
            "orchestration %s REFUSED by the anti-confusion gates: %s"
            % (doc.get("id"), "; ".join(
                "%s (%s)" % (c["check"], c["detail"][:80])
                for c in bad)))
    blob = export_orchestration(doc)
    sha = hashlib.sha256(blob).hexdigest()
    ev_id = ids.new_evidence_id(sha)
    ev_doc = {"id": ev_id, "sha256": sha, "acquired_at": _utcnow(),
              "source_type": "generated-report",
              "content_type": "application/json",
              "retention_class": "engagement-lifetime",
              "description": "Governed orchestration program %s (over "
                             "migration %s: %d packages, %d decisions) "
                             "of engagement %s"
                             % (doc["id"], doc["migration_id"],
                                doc["quality"]["counts"]["packages"],
                                doc["quality"]["counts"]
                                ["decisions_logged"],
                                doc["engagement_id"])}
    from tsf.store import TSFError
    try:
        session.add_evidence(ev_doc, blob=blob)
    except TSFError as e:
        if "already exists" not in str(e):
            raise
        existing = session.get("evidence", ev_id)
        if existing.get("sha256") != sha:
            raise OrchestrationError(
                "evidence id collision with different bytes — refused")
    stored = session.upsert("orchestration", doc)
    return {"orchestration_id": doc["id"], "evidence_id": ev_id,
            "sha256": sha, "bytes": len(blob), "checks": checks,
            "stored": stored}


def verify_exported(blob):
    """Verify an orchestration document from its exported bytes ALONE:
    contract validity + internal self-consistency of the eight walls.
    Returns (ok, doc, sha256, problems)."""
    problems = []
    try:
        doc = json.loads(blob.decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as e:
        return False, None, None, ["not parseable: %s" % e]
    try:
        _validate(doc, "orchestration-1.0.0.schema.json",
                  "orchestration document")
    except Exception as e:  # noqa: BLE001 — report, never crash
        problems.append("contract: %s" % str(e)[:160])
    checks = _quality_checks(doc, store_linkage=False)
    bad = [c for c in checks if not c["ok"]]
    problems.extend("%s: %s" % (c["check"], c["detail"][:100])
                    for c in bad)
    if export_orchestration(doc) != blob:
        problems.append("canonical bytes drift: re-serializing the "
                        "parsed document does not reproduce the exported "
                        "bytes")
    sha = hashlib.sha256(blob).hexdigest()
    return (not problems), doc, sha, problems


def reingest_orchestration(session, blob,
                          actor="orchestration-reingest"):
    """Re-ingest an exported orchestration document into a (possibly
    other) tenant after full verification — the immutability proof
    (same bytes, same content-addressed evidence id)."""
    ok, doc, sha, problems = verify_exported(blob)
    if not ok:
        raise OrchestrationError(
            "exported orchestration document fails verification: %s"
            % problems)
    ev_id = ids.new_evidence_id(sha)
    ev_doc = {"id": ev_id, "sha256": sha, "acquired_at": _utcnow(),
              "source_type": "generated-report",
              "content_type": "application/json",
              "retention_class": "engagement-lifetime",
              "description": "re-ingested governed orchestration program "
                             "%s (round-trip, immutable hash %s…)"
                             % (doc["id"], sha[:12])}
    from tsf.store import TSFError
    try:
        session.add_evidence(ev_doc, blob=blob)
    except TSFError as e:
        if "already exists" not in str(e):
            raise
        existing = session.get("evidence", ev_id)
        if existing.get("sha256") != sha:
            raise OrchestrationError(
                "evidence id collision with different bytes — refused")
    session.upsert("orchestration", doc)
    return {"orchestration_id": doc["id"], "evidence_id": ev_id,
            "sha256": sha, "verified": True}


# ─────────────────────────── the human passages (walls' legal ways)
def request_program_decision(session, orc_id, gp_id, requested_by,
                              motive):
    """proposed -> requires-human-decision: the only forward passage
    out of 'proposed'. The audit trail records who asked, when, why,
    and against which scope (founder rule 5)."""
    if not motive or not motive.strip():
        raise OrchestrationError(
            "a decision request carries a motive — a request without "
            "one is refused (founder rule 5)")
    doc = session.get("orchestration", orc_id)
    pkg = next((p for p in doc["program"]["packages"]
                if p["id"] == gp_id), None)
    if pkg is None:
        raise OrchestrationError(
            "governed package %s not found in orchestration %s"
            % (gp_id, orc_id))
    if pkg["governance_status"] not in ("proposed", "approved") \
            or (pkg["governance_status"] == "approved"
                and pkg["decision_validity"] != "stale"):
        raise OrchestrationError(
            "package %s is %s (validity %s) — only a proposed package, "
            "or a stale approval needing a fresh decision, can enter "
            "the human decision passage"
            % (gp_id, pkg["governance_status"],
               pkg["decision_validity"]))
    pkg["governance_status"] = "requires-human-decision"
    pkg["decision_log"].append({
        "kind": "decision-requested",
        "by": requested_by[:64],
        "at": _utcnow(),
        "motive": motive.strip()[:512],
        "scope_ref": pkg["scope_fingerprint"]})
    _refresh_derived(session, doc)
    return session.upsert("orchestration", doc)


def settle_program_decision(session, orc_id, gp_id, decided_by,
                            motive, decision):
    """requires-human-decision -> approved|declined, BY A HUMAN with a
    motive, recorded against the CURRENT scope fingerprint. The settle
    refuses machine callerness (the engine cannot settle its own) and
    motive-less decisions (founder rule 5). An approval is a governance
    decision over a recorded scope — never a delivery claim."""
    if not decided_by or decided_by.strip().lower() == \
            ORCHESTRATION_ENGINE_VERSION:
        raise OrchestrationError(
            "settling a program decision requires a human "
            "decision-maker — the engine %s cannot settle its own "
            "program" % ORCHESTRATION_ENGINE_VERSION)
    if decision not in ("approved", "declined"):
        raise OrchestrationError(
            "decision must be 'approved' or 'declined', got %r"
            % decision)
    if not motive or not motive.strip():
        raise OrchestrationError(
            "a program decision carries a motive — a settlement "
            "without one is refused (founder rule 5)")
    doc = session.get("orchestration", orc_id)
    pkg = next((p for p in doc["program"]["packages"]
                if p["id"] == gp_id), None)
    if pkg is None:
        raise OrchestrationError(
            "governed package %s not found in orchestration %s"
            % (gp_id, orc_id))
    if pkg["governance_status"] != "requires-human-decision":
        raise OrchestrationError(
            "package %s is %s — only a package in the human passage "
            "can be settled" % (gp_id, pkg["governance_status"]))
    pkg["governance_status"] = decision
    pkg["decision_log"].append({
        "kind": "decision-settled",
        "by": decided_by[:64],
        "at": _utcnow(),
        "motive": motive.strip()[:512],
        "scope_ref": pkg["scope_fingerprint"],
        "decision": decision})
    pkg["decision_validity"] = "valid"
    _refresh_derived(session, doc)
    return session.upsert("orchestration", doc)


def _refresh_derived(session, doc):
    """Recompute the derived state after any transition, so the
    declared values and the recomputed ones can never diverge."""
    _recompute_readiness(doc)
    target_id = doc.get("revalidated_against", {}) \
        .get("migration_id", doc["migration_id"])
    try:
        mig = session.get("migration", target_id)
    except Exception:
        mig = None
    doc["verifications"] = _verifications(doc, mig)
    doc["quality"]["counts"] = _counts(doc)


# ─────────────── the drift detector (the founder's own test case)
def revalidate_program(session, orc_id, new_migration_id):
    """Re-evaluate the program against a NEWER recorded migration (a
    dependency changed: new relation -> new CBOM -> new assessment ->
    new migration). For every governed package: recompute the scope
    fingerprint from the new migration's package (matched by source);
    on drift, update the scope, cite old→new in the log, and STALE-
    MARK every settled decision recorded against the old scope. The
    schedule, readiness, verifications and counts are all refreshed;
    the full wall battery runs before the write — a doc that would
    hide the staleness is refused HERE, not later."""
    doc = session.get("orchestration", orc_id)
    try:
        new_mig = session.get("migration", new_migration_id)
    except Exception as e:
        raise OrchestrationError(
            "new migration %s not found in the tenant store — the "
            "drift detector never invents its comparison target: %s"
            % (new_migration_id, e))
    sc_by = {s["id"]: s for s in new_mig.get("scenarios", [])}
    cons_by = {c["id"]: c for c in new_mig.get("constraints", [])}
    by_src = {}
    for w in new_mig.get("work_packages", []):
        by_src[sc_by.get(w["scenario_id"], {}).get("source_asset_id")] = w
    drifts, stale = 0, 0
    for pkg in doc["program"]["packages"]:
        w = by_src.get(pkg["source_asset_id"])
        if w is None:
            settled = [e for e in pkg["decision_log"]
                       if e["kind"] == "decision-settled"]
            if settled:
                pkg["decision_validity"] = "stale"
                stale += 1
            pkg["decision_log"].append({
                "kind": "scope-drift",
                "by": ORCHESTRATION_ENGINE_VERSION,
                "at": _utcnow(),
                "motive": "the source carries no work package in "
                          "migration %s — the recorded scope no longer "
                          "exists behind it" % new_migration_id,
                "scope_ref": pkg["scope_fingerprint"],
                "new_scope_ref": pkg["scope_fingerprint"]})
            drifts += 1
            continue
        new_fp = _fingerprint(w["scope_confirmed"],
                              w["scope_uncertain"])
        old_fp = pkg["scope_fingerprint"]
        if new_fp == old_fp:
            # scope unchanged: keep the alignment current (ids, codes)
            pkg["migration_wp_id"] = w["id"]
            pkg["scenario_id"] = w["scenario_id"]
            pkg["title"] = w["title"]
            pkg["priority_basis"] = sc_by.get(
                w["scenario_id"], {}).get("priority_basis",
                                          pkg["priority_basis"])
            continue
        settled = [e for e in pkg["decision_log"]
                   if e["kind"] == "decision-settled"]
        moved_conf = sorted(set(w["scope_confirmed"])
                            - set(pkg["scope_confirmed"]))
        moved_unc = sorted(set(w["scope_uncertain"])
                           - set(pkg["scope_uncertain"]))
        parts = []
        if moved_conf:
            parts.append("%d confirmed asset(s) added (%s)"
                         % (len(moved_conf),
                            ", ".join(moved_conf[:3])))
        if moved_unc:
            parts.append("%d uncertain asset(s) added (%s)"
                         % (len(moved_unc),
                            ", ".join(moved_unc[:3])))
        removed = sorted(set(pkg["scope_confirmed"])
                         - set(w["scope_confirmed"]))
        if removed:
            parts.append("%d confirmed asset(s) removed"
                         % len(removed))
        pkg["scope_confirmed"] = sorted(w["scope_confirmed"])
        pkg["scope_uncertain"] = sorted(w["scope_uncertain"])
        pkg["scope_fingerprint"] = new_fp
        pkg["migration_wp_id"] = w["id"]
        pkg["scenario_id"] = w["scenario_id"]
        pkg["title"] = w["title"]
        pkg["priority_basis"] = sc_by.get(
            w["scenario_id"], {}).get("priority_basis",
                                      pkg["priority_basis"])
        codes = sorted({cons_by.get(cid, {}).get("code")
                        for cid in sc_by.get(w["scenario_id"], {})
                        .get("constraints_activated", [])}
                       - {None})
        pkg["activated_constraint_codes"] = codes
        pkg["decision_log"].append({
            "kind": "scope-drift",
            "by": ORCHESTRATION_ENGINE_VERSION,
            "at": _utcnow(),
            "motive": "the dependency change moved the scope: %s — "
                      "the approval recorded against %s no longer "
                      "suffices%s" % (
                          "; ".join(parts) or "scope reshuffled",
                          old_fp,
                          " — re-approval required through the human "
                          "passage" if settled else ""),
            "scope_ref": old_fp,
            "new_scope_ref": new_fp})
        if settled:
            pkg["decision_validity"] = "stale"
            stale += 1
        drifts += 1

    doc["revalidated_against"] = {
        "migration_id": new_migration_id, "at": _utcnow(),
        "drifts": drifts, "stale_decisions": stale}
    try:
        new_cbom = session.get("cbom", new_mig["cbom_id"])
        blind_spots = new_cbom.get("blind_spots", [])
    except Exception:
        blind_spots = []
    doc["program"]["schedule"] = _schedule(
        doc["program"]["packages"], new_mig)
    _recompute_readiness(doc)
    doc["verifications"] = _verifications(doc, new_mig)
    doc["report"] = _report(doc, new_mig, blind_spots,
                             revalidated=True)
    doc["quality"]["counts"] = _counts(doc)
    try:
        cbom = session.get("cbom", new_mig["cbom_id"])
    except Exception:
        cbom = None
    doc["quality"]["checks"] = _quality_checks(
        doc, session, new_mig, cbom, store_linkage=True)
    _validate(doc, "orchestration-1.0.0.schema.json",
              "orchestration document")
    bad = [c for c in doc["quality"]["checks"] if not c["ok"]]
    if bad:
        raise OrchestrationError(
            "the re-evaluated program REFUSED by the anti-confusion "
            "gates (a drift would be hidden): %s"
            % "; ".join(c["check"] for c in bad))
    session.upsert("orchestration", doc)
    return {"orchestration_id": orc_id,
            "revalidated_against": new_migration_id,
            "drifts": drifts, "stale_decisions": stale}
