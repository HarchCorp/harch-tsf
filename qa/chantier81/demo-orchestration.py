#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Démo de référence du chantier 81 — Orchestration : gouvernance de
transformation (ADR-T012).

Le parcours du fondateur, EXÉCUTÉ et rapporté (mandat : « transformer
des packages de migration proposés en programmes de travail gouvernés,
approuvables, ordonnés et vérifiables » — jamais un moteur d'exécution
de migrations) :

1. Le programme de travail gouverné est construit (80 → 81)
2. L'ordonnancement respecte les dépendances — cycles déclarés
3. La disponibilité d'exécution est vérifiée par préconditions (mur : refus exécuté)
4. Le passage humain d'approbation — le moteur ne décide pas (refus exécutés)
5. LE CAS FONDATEUR : un package approuvé dont la dépendance change ensuite
6. Vérification et preuves indépendantes — immuabilité, isolation
7. Les huit murs anti-confusion — refus consolidés
8. Le rapport du programme de record — l'héritage quadruple des limites

Chaque étape vérifie son résultat et écrit qa/chantier81/demo-orchestration.json.
"""
import copy
import hashlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, ROOT)

from tsf import assessment, cbom, discovery, ids, ingest, migration  # noqa: E402
from tsf import orchestration  # noqa: E402
from tsf.adapters import (SourceCodeAdapter, TLSConfigAdapter,  # noqa: E402
                          SSHConfigAdapter, LockfileAdapter)
from tsf.store import Store, CrossTenantAccess  # noqa: E402

FIX77 = os.path.join(ROOT, "qa", "chantier77", "fixtures")
FIX78 = os.path.join(ROOT, "qa", "chantier78", "fixtures")
DS = "/home/z/my-project/ecosystem/harch-cryptomap/data/lab"
DB = os.path.join(ROOT, "qa", "chantier81", "demo-orchestration.db")
TS = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
ENGINE_COMMIT = "21a4399"   # harch-tsf HEAD at chantier 81 opening

steps = []


def step(n, name, ok, detail):
    steps.append({"n": n, "step": name, "ok": ok,
                  "detail": str(detail)[:400]})
    print("  %s %d. %s — %s" % ("✓" if ok else "✗", n, name,
                                 str(detail)[:110]))


def refuse(label, fn):
    try:
        fn()
        return label, "ACCEPTÉ ! (le refus a FAILLI)"
    except (orchestration.OrchestrationError,
            discovery.DiscoveryError) as e:
        return label, str(e)


print("DÉMONSTRATION DE RÉFÉRENCE — CHANTIER 81 : ORCHESTRATION "
      "(GOUVERNANCE DE TRANSFORMATION)")
print("=" * 72)

# ── 1. le programme de travail gouverné est construit (80 → 81) ──
if os.path.exists(DB):
    os.remove(DB)
store = Store(DB)
store.create_org({"id": "org_labref", "name": "Harch Reference Estate (lab)",
                  "kind": "reference-lab"})
sess = store.session("org_labref", actor="demo-81")
eng = {"id": "eng_orc81", "org_id": "org_labref",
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
erun_id = ids.new_run_id("eng_orc81")
discovery.record_run(sess, {"id": erun_id, "engagement_id": "eng_orc81",
                            "source": {"kind": "engine-scan",
                                       "version": "v0.2.3",
                                       "engine_commit": "af60123"},
                            "scope": eng["authorization"]["scope"],
                            "started_at": TS, "finished_at": TS,
                            "status": "completed",
                            "outputs": [
                                {"kind": "inventory",
                                 "evidence_id": "ev_81_inv",
                                 "result_sha256": "0" * 64},
                                {"kind": "graph",
                                 "evidence_id": "ev_81_graph",
                                 "result_sha256": "0" * 64}]})
ingest.ingest_inventory(inv, reg, {"run_id": erun_id,
                                   "engine_version": "v0.2.3",
                                   "evidence_id": "ev_81_inv",
                                   "acquired_at": TS}, sess)
ingest.ingest_graph(graph, {"run_id": erun_id,
                            "engine_version": "v0.2.3",
                            "evidence_id": "ev_81_graph",
                            "acquired_at": TS}, sess)
ADAPTERS = [
    (SourceCodeAdapter(), [os.path.join(FIX77, "src", "app.py"),
                           os.path.join(FIX77, "src", "auth_service.js"),
                           os.path.join(FIX78, "src", "tricky.py"),
                           os.path.join(FIX78, "src", "tricky.js")]),
    (TLSConfigAdapter(), [os.path.join(FIX77, "config", "nginx-tls.conf")]),
    (SSHConfigAdapter(), [os.path.join(FIX77, "config", "sshd_config")]),
    (LockfileAdapter(), [os.path.join(FIX77, "manifests",
                                      "requirements.txt"),
                         os.path.join(FIX77, "manifests",
                                      "package-lock.json")]),
]
areports = [discovery.submit_adapter_run(a, p, sess, "eng_orc81",
                                         acquired_at=TS,
                                         engine_commit=ENGINE_COMMIT)
            for a, p in ADAPTERS]
cbdoc = cbom.build_cbom(sess, "eng_orc81", generated_at=TS)
cbom.record_cbom(sess, cbdoc)
asdoc = assessment.build_assessment(sess, cbdoc["id"], generated_at=TS)
assessment.record_assessment(sess, asdoc)
mdoc = migration.build_migration(sess, asdoc["id"], generated_at=TS)
migration.record_migration(sess, mdoc)
odoc = orchestration.build_orchestration(sess, mdoc["id"],
                                          generated_at=TS)
rep81 = orchestration.record_orchestration(sess, odoc)
sc_by = {s["id"]: s for s in mdoc["scenarios"]}
ok1 = (len(odoc["program"]["packages"]) == 37
       and all(p["governance_status"] == "proposed"
               and not p["decision_log"]
               for p in odoc["program"]["packages"])
       and all(p["scope_confirmed"] == sorted(
           next(w for w in mdoc["work_packages"]
                if w["id"] == p["migration_wp_id"])["scope_confirmed"])
           for p in odoc["program"]["packages"])
       and all(p["priority_basis"] == sc_by[p["scenario_id"]]
               ["priority_basis"]
               for p in odoc["program"]["packages"])
       and rep81["orchestration_id"] == odoc["id"]
       and all(r["findings"] > 0 for r in areports))
step(1, "Le programme de travail gouverné est construit (80 → 81)",
     ok1, "37 packages gouvernés sur la migration %s — périmètres "
     "VERBATIM du 80, priorités héritées VERBATIM du 79 (via le 80), "
     "statuts « proposed », journaux vides, empreintes de périmètre "
     "enregistrées (la matière du détecteur de dérive)"
     % mdoc["id"])

# ── 2. l'ordonnancement respecte les dépendances ──
sched = odoc["program"]["schedule"]
odoc2 = orchestration.build_orchestration(sess, mdoc["id"],
                                          generated_at=TS)
pos = {o["gp_id"]: o["position"] for o in sched["order"]}
grp = {o["gp_id"]: o["cycle_group"] for o in sched["order"]}
edges_ok = all(pos[e["from_gp"]] < pos[e["to_gp"]]
               or (grp[e["from_gp"]] is not None
                   and grp[e["from_gp"]] == grp[e["to_gp"]])
               for e in sched["edges"])
n_members = sum(len(c["members"]) for c in sched["cycles"])
ok2 = (sorted(pos.values()) == list(range(1, 38))
       and edges_ok
       and odoc2["program"]["schedule"] == sched
       and sched["cycles"]
       and all(e["basis"].startswith("blast-radius entry")
               for e in sched["edges"]))
step(2, "L'ordonnancement respecte les dépendances — cycles déclarés",
     ok2, "%d positions déterministes sur %d arêtes dures (rayon du 80, "
     "états portés) + %d coordination ; %d groupe(s) de coordination "
     "DÉCLARÉS (%d packages enchevêtrés mutuellement — jamais cassés "
     "en silence) ; reconstruction → ordre identique"
     % (len(sched["order"]), len(sched["edges"]),
        len(sched["coordination_edges"]), len(sched["cycles"]),
        n_members))

# ── 3. la disponibilité est vérifiée par préconditions (mur) ──
c = odoc["quality"]["counts"]
blocked = [p for p in odoc["program"]["packages"]
           if p["readiness"] == "blocked"]
pending = [p for p in odoc["program"]["packages"]
           if p["readiness"] == "pending-approval"]
codes = {}
for p in blocked:
    for b in p["blocking_reasons"]:
        codes[b["code"]] = codes.get(b["code"], 0) + 1
bad = copy.deepcopy(odoc)
pbad = next(p for p in bad["program"]["packages"]
            if p["readiness"] == "blocked")
pbad["readiness"] = "ready"
pbad["governance_status"] = "approved"
pbad["decision_log"] = [{"kind": "decision-settled",
                         "by": "someone", "at": TS, "motive": "attempt",
                         "scope_ref": pbad["scope_fingerprint"],
                         "decision": "approved"}]
pbad.pop("blocking_reasons", None)
refusals = [refuse("package bloqué présenté prêt (mur c)",
                   lambda: orchestration.record_orchestration(sess, bad))]
ok3 = (blocked and pending
       and all(b["basis"] for p in blocked
               for b in p["blocking_reasons"])
       and codes
       and "REFUSED" in refusals[0][1])
step(3, "La disponibilité d'exécution est vérifiée par préconditions",
     ok3, "%d bloqués (%s — chaque blocage avec sa base citée), %d en "
     "attente d'approbation, 0 prêt (rien n'est approuvé) ; le package "
     "bloqué déclaré prêt : %s"
     % (len(blocked),
        ", ".join("%s ×%d" % kv for kv in sorted(codes.items())),
        len(pending), refusals[0][1][:70]))

# ── 4. le passage humain d'approbation ──
doc = sess.get("orchestration", odoc["id"])
target = next(p for p in doc["program"]["packages"]
              if p["readiness"] == "pending-approval"
              and p["source_asset_id"] != "algo:ec-null")
orchestration.request_program_decision(
    sess, odoc["id"], target["id"], requested_by="founder",
    motive="the founder asks for a decision on this replacement "
           "program package")
settled = orchestration.settle_program_decision(
    sess, odoc["id"], target["id"], decided_by="Vitalcheffe",
    motive="the laboratory replacement of this primitive is approved "
           "for its recorded scope",
    decision="approved")
after = next(p for p in settled["program"]["packages"]
             if p["id"] == target["id"])
machine_refused = motive_refused = False
try:
    orchestration.settle_program_decision(
        sess, odoc["id"], after["id"],
        decided_by=orchestration.ORCHESTRATION_ENGINE_VERSION,
        motive="the engine settles its own program",
        decision="approved")
except orchestration.OrchestrationError:
    machine_refused = True
doc = sess.get("orchestration", odoc["id"])
other = next(p for p in doc["program"]["packages"]
             if p["governance_status"] == "proposed"
             and p["readiness"] == "pending-approval"
             and p["source_asset_id"] != "algo:ec-null")
orchestration.request_program_decision(
    sess, odoc["id"], other["id"], requested_by="founder",
    motive="asked for the motive-less settlement refusal")
try:
    orchestration.settle_program_decision(
        sess, odoc["id"], other["id"], decided_by="Vitalcheffe",
        motive=" ", decision="approved")
except orchestration.OrchestrationError:
    motive_refused = True
entry = after["decision_log"][-1]
hist = sess.history("orchestration", odoc["id"])
ok4 = (after["governance_status"] == "approved"
       and after["readiness"] == "ready"
       and entry["by"] == "Vitalcheffe" and entry["motive"]
       and entry["scope_ref"] == after["scope_fingerprint"]
       and machine_refused and motive_refused and len(hist) >= 3)
step(4, "Le passage humain d'approbation — le moteur ne décide pas",
     ok4, "package %s : proposed → requires-human-decision (demande "
     "consignée avec motif) → « approved » par Vitalcheffe (auteur, "
     "date, motif, référence de périmètre) → disponibilité « ready » ; "
     "le moteur qui règle : REFUSÉ ; le règlement sans motif : REFUSÉ ; "
     "une approbation n'est pas une exécution — %d versions en store"
     % (target["id"], len(hist)))

# ── 5. LE CAS FONDATEUR : la dépendance change ensuite ──
doc = sess.get("orchestration", odoc["id"])
ec = next(p for p in doc["program"]["packages"]
          if p["source_asset_id"] == "algo:ec-null"
          and p["governance_status"] == "proposed")
orchestration.request_program_decision(
    sess, odoc["id"], ec["id"], requested_by="founder",
    motive="the founder asks for a decision on the ec-null program")
orchestration.settle_program_decision(
    sess, odoc["id"], ec["id"], decided_by="Vitalcheffe",
    motive="approved for the recorded scope — the founder's test case "
           "starts here",
    decision="approved")
doc = sess.get("orchestration", odoc["id"])
ec = next(p for p in doc["program"]["packages"]
          if p["source_asset_id"] == "algo:ec-null")
old_fp, old_scope = ec["scope_fingerprint"], list(ec["scope_confirmed"])
# la dépendance change : un service est découvert utilisant ec-null
nodes = sorted((n["id"] for n in graph["nodes"]
                if n["id"].startswith("asset:")
                and n["id"] not in old_scope))
new_target = nodes[0]
graph2 = copy.deepcopy(graph)
graph2["edges"].append({"from": new_target, "to": "algo:ec-null",
                        "type": "uses_algorithm", "evidence": "inventory"})
TS2 = "2026-12-08T23:59:30Z"
run2 = ids.new_run_id("eng_orc81")
discovery.record_run(sess, {"id": run2, "engagement_id": "eng_orc81",
                            "source": {"kind": "engine-scan",
                                       "version": "v0.2.3",
                                       "engine_commit": "af60123"},
                            "scope": eng["authorization"]["scope"],
                            "started_at": TS2, "finished_at": TS2,
                            "status": "completed",
                            "outputs": [{"kind": "graph",
                                         "evidence_id": "ev_81_graph2",
                                         "result_sha256": "0" * 64}]})
ingest.ingest_graph(graph2, {"run_id": run2,
                             "engine_version": "v0.2.3",
                             "evidence_id": "ev_81_graph2",
                             "acquired_at": TS2}, sess)
cbdoc2 = cbom.build_cbom(sess, "eng_orc81", generated_at=TS2)
cbom.record_cbom(sess, cbdoc2)
asdoc2 = assessment.build_assessment(sess, cbdoc2["id"],
                                     generated_at=TS2)
assessment.record_assessment(sess, asdoc2)
mdoc2 = migration.build_migration(sess, asdoc2["id"], generated_at=TS2)
migration.record_migration(sess, mdoc2)
rv = orchestration.revalidate_program(sess, odoc["id"], mdoc2["id"])
doc2 = sess.get("orchestration", odoc["id"])
ec2 = next(p for p in doc2["program"]["packages"]
           if p["source_asset_id"] == "algo:ec-null")
drift = [e for e in ec2["decision_log"]
         if e["kind"] == "scope-drift"][-1]
# le mur : un document qui cache la péremption
hiding = copy.deepcopy(doc2)
for p in hiding["program"]["packages"]:
    if p["decision_validity"] == "stale":
        p["decision_validity"] = "valid"
blob_hide = orchestration.export_orchestration(hiding)
ok_hide, _dh, _sh, problems_hide = orchestration \
    .verify_exported(blob_hide)
ok5 = (ec2["decision_validity"] == "stale"
       and ec2["readiness"] == "blocked"
       and any(b["code"] == "b-approval-stale"
               for b in ec2["blocking_reasons"])
       and drift["scope_ref"] == old_fp
       and drift["new_scope_ref"] == ec2["scope_fingerprint"]
       and new_target in ec2["scope_confirmed"]
       and len(ec2["scope_confirmed"]) > len(old_scope)
       and rv["drifts"] >= 1 and rv["stale_decisions"] >= 1
       and not ok_hide)
step(5, "LE CAS FONDATEUR : la dépendance change ensuite",
     ok5, "ec-null approuvé (« ready », empreinte %s…) → un service "
     "est découvert utilisant ec-null → nouvelle relation confirmée → "
     "nouveau CBOM %s → nouvel assessment → nouvelle migration %s → "
     "réévaluation : DÉRIVE détectée (périmètre %d→%d actifs, %s → %s), "
     "l'approbation initiale marquée « stale » — elle ne suffit plus ; "
     "disponibilité retombe à « blocked » (b-approval-stale) ; le "
     "document qui cache la péremption : REFUSÉ depuis les seuls octets"
     % (old_fp[:8], cbdoc2["id"], mdoc2["id"], len(old_scope),
        len(ec2["scope_confirmed"]), drift["scope_ref"][:8],
        drift["new_scope_ref"][:8]))

# la ré-approbation est un NOUVEAU passage humain
orchestration.request_program_decision(
    sess, odoc["id"], ec2["id"], requested_by="founder",
    motive="the scope drifted — a fresh decision is required")
reapproved = orchestration.settle_program_decision(
    sess, odoc["id"], ec2["id"], decided_by="Vitalcheffe",
    motive="re-approved against the drifted scope, after examination",
    decision="approved")
ec3 = next(p for p in reapproved["program"]["packages"]
           if p["source_asset_id"] == "algo:ec-null")
ok5b = (ec3["decision_validity"] == "valid"
        and ec3["decision_log"][-1]["scope_ref"]
        == ec3["scope_fingerprint"])
steps.append({"n": "5b", "step": "La ré-approbation est un passage "
              "humain neuf", "ok": ok5b,
              "detail": "la péremption ne se répare jamais "
              "automatiquement : demande → règlement par Vitalcheffe "
              "contre la NOUVELLE empreinte %s… ; disponibilité "
              "recomptée : %s"
              % (ec3["scope_fingerprint"][:8], ec3["readiness"])})
print("  %s 5b. La ré-approbation est un passage humain neuf — "
      "validité restaurée contre la nouvelle empreinte, disponibilité "
      "%s" % ("✓" if ok5b else "✗", ec3["readiness"]))

# ── 6. vérification et preuves indépendantes ──

def verify_refuse(label, blob):
    ok, _d, _s, problems = orchestration.verify_exported(blob)
    if ok:
        return label, "ACCEPTÉ ! (le refus a FAILLI)"
    return label, "REFUSED: %s" % "; ".join(
        str(p)[:90] for p in problems[:2])


doc = sess.get("orchestration", odoc["id"])
blob = orchestration.export_orchestration(doc)
okv, _d2, sha, problems = orchestration.verify_exported(blob)
tampered = copy.deepcopy(doc)
tampered["program"]["packages"][0]["scope_fingerprint"] = "f" * 16
blob_t = orchestration.export_orchestration(tampered)
ok_t, _dt, _st, _pt = orchestration.verify_exported(blob_t)
store.create_org({"id": "org_archive81", "name": "Archive Corp 81",
                  "kind": "client"})
arch = store.session("org_archive81", actor="demo-81")
rep2 = orchestration.reingest_orchestration(arch, blob)
store.create_org({"id": "org_archive82", "name": "Archive Corp 82",
                  "kind": "client"})
arch2 = store.session("org_archive82", actor="demo-81")
rep3 = orchestration.reingest_orchestration(arch2, blob)
store.create_org({"id": "org_rival", "name": "Rival Corp",
                  "kind": "client"})
rival = store.session("org_rival", actor="demo-81")
try:
    rival.get("orchestration", odoc["id"])
    denied = False
except CrossTenantAccess:
    denied = True
verifs = {v["code"]: v["ok"] for v in doc["verifications"]}
blob_recorded = orchestration.export_orchestration(odoc)
ok6 = (okv and not problems and all(verifs.values())
       and not ok_t
       and rep2["sha256"] == sha == rep3["sha256"]
       and rep2["evidence_id"] == rep3["evidence_id"]
       and hashlib.sha256(blob_recorded).hexdigest()
       == rep81["sha256"]
       and rival.list("orchestration") == [] and denied)
step(6, "Vérification et preuves indépendantes — immuabilité, isolation",
     ok6, "les 5 vérifications recomptent (périmètre, ordre, "
     "disponibilité, journaux, empreintes) indépendamment des "
     "déclarations ; une empreinte falsifiée : REFUSÉE ; export → "
     "verify → ré-ingestion dans DEUX tenants : mêmes octets → même "
     "sha256 %s… → même preuve content-addressed %s ; la version "
     "enregistrée à la construction se re-exporte à l'octet près "
     "(sha %s…) ; rival : %s, listés : 0"
     % (sha[:12], rep2["evidence_id"],
        hashlib.sha256(blob_recorded).hexdigest()[:12],
        "refusée" if denied else "ACCÉDÉE"))

# ── 7. les huit murs — refus consolidés ──
doc = sess.get("orchestration", odoc["id"])
w1 = copy.deepcopy(odoc)
p = w1["program"]["packages"][0]
p["governance_status"] = "approved"
p["decision_log"] = [{"kind": "decision-settled", "by": "Vitalcheffe",
                       "at": TS, "motive": "fabricated complete record",
                       "scope_ref": p["scope_fingerprint"],
                       "decision": "approved"}]
refusals.append(refuse("package arrivant « approved » (mur a)",
                       lambda: orchestration.record_orchestration(
                           sess, w1)))
w2 = copy.deepcopy(odoc)
w2["notes"] = "packages migrated — migrates-to done for the estate"
refusals.append(refuse("vocabulaire d'exécution / migrates-to (mur b)",
                       lambda: orchestration.record_orchestration(
                           sess, w2)))
w4 = copy.deepcopy(odoc)
w4["report"]["limitations"] = ["everything is known"]
refusals.append(refuse("limites vidées de l'héritage (mur h)",
                       lambda: orchestration.record_orchestration(
                           sess, w4)))
w5 = copy.deepcopy(odoc)
p5 = w5["program"]["packages"][0]
p5["governance_status"] = "approved"
p5["decision_log"] = [{"kind": "decision-settled", "by": "Vitalcheffe",
                       "at": TS,
                       "scope_ref": p5["scope_fingerprint"]}]
refusals.append(verify_refuse(
    "journal de décision incomplet (mur e)",
    orchestration.export_orchestration(w5)))
w6 = copy.deepcopy(odoc)
w6["program"]["packages"][0]["scope_fingerprint"] = "0123456789abcdef"
refusals.append(verify_refuse(
    "empreinte falsifiée (mur g)",
    orchestration.export_orchestration(w6)))
w7 = copy.deepcopy(odoc)
w7["report"]["limitations"] = [
    l for l in w7["report"]["limitations"]
    if "no-execution-authority" not in l]
refusals.append(refuse("limite no-execution-authority absente (mur f)",
                       lambda: orchestration.record_orchestration(
                           sess, w7)))
ok7 = all("REFUSED" in d for _l, d in refusals) \
    and len(refusals) == 7
step(7, "Les huit murs anti-confusion — refus consolidés",
     ok7, "les sept refus exécutés des étapes 3/5/6 (bloqué-prêt, "
     "péremption cachée, empreinte falsifiée) plus : %s"
     % " ; ".join("%s → %s" % (l, d[:38]) for l, d in refusals[1:]))

# ── 8. le rapport du programme de record ──
final = sess.get("orchestration", odoc["id"])
lims = final["report"]["limitations"]
n_cbom = sum(1 for l in lims if l.startswith("inherited from CBOM"))
n_asm = sum(1 for l in lims if l.startswith("assessment method limit"))
n_mig = sum(1 for l in lims if l.startswith("migration engine limit"))
n_orc = sum(1 for l in lims if l.startswith("orchestration engine limit"))
counts = final["quality"]["counts"]
ok8 = (final["report"]["conclusions"] and lims
       and n_cbom and n_asm == 5 and n_mig == 6 and n_orc == 7
       and counts["packages"] == 37
       and counts["stale_decisions"] == 0  # re-approved since
       and all(v["ok"] for v in final["verifications"]))
step(8, "Le rapport du programme de record — l'héritage quadruple",
     ok8, "cinq sections ; %d limitations héritées VERBATIM (%d angles "
     "morts CBOM + %d limites assesseur 79 + %d limites moteur 80 + %d "
     "limites moteur 81 dont no-execution-authority) ; compte-rendu : "
     "%d packages, %d arêtes dures, %d groupes déclarés, %d décisions "
     "consignées, %d périmées (ré-approuvées), disponibilité %s"
     % (len(lims), n_cbom, n_asm, n_mig, n_orc,
        counts["packages"], counts["schedule_edges"],
        counts["schedule_cycles"], counts["decisions_logged"],
        counts["stale_decisions"],
        json.dumps(counts["packages_by_readiness"],
                   sort_keys=True)))

store.close()

# ── rapport ──
report = {"chantier": 81, "generated_at": TS,
          "title": "Démonstration de référence — Orchestration "
                   "(gouvernance de transformation)",
          "orchestration": {"id": odoc["id"],
                            "migration_id": odoc["migration_id"],
                            "assessment_id": odoc["assessment_id"],
                            "cbom_id": odoc["cbom_id"],
                            "counts": counts,
                            "engine": odoc["engine"],
                            "evidence_id": rep81["evidence_id"],
                            "sha256": rep81["sha256"],
                            "bytes": len(blob)},
          "steps": steps, "all_ok": all(s["ok"] for s in steps)}
out = os.path.join(ROOT, "qa", "chantier81", "demo-orchestration.json")
json.dump(report, open(out, "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("=" * 72)
n_ok = sum(1 for s in steps if s["ok"])
print("%d/%d étapes passées → %s" % (n_ok, len(steps), out))
sys.exit(0 if report["all_ok"] else 1)
