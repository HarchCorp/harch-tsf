#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Démo de référence du chantier 79 — Assessment (ADR-T010).

Le parcours du fondateur, EXÉCUTÉ et rapporté (mandat : l'Assessment
doit devenir un vrai processus d'analyse et de décision, pas un simple
rapport généré à partir du CBOM) :

1. L'état de référence est construit : discovery 77 → CBOM 78 → assessment 79
2. L'évaluation de l'exposition est versionnée — chaque actif, sa classe publiée
3. L'analyse de risque est traçable — chaque facteur porte sa base observée
4. L'analyse des dépendances hérite les états des arêtes — confirmé/potentiel jamais confondus
5. La préparation PQC est symétrique — capacités ET contraintes
6. La priorisation est justifiée et jamais validée — le passage humain démontré
7. Le rapport cinq sections — et les cinq murs refusent les confusions (5 refus exécutés)
8. Export → ré-ingestion immuable — l'organisation rivale ne voit rien

Chaque étape vérifie son résultat et écrit qa/chantier79/demo-assessment.json.
"""
import copy
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, ROOT)

from tsf import assessment, cbom, discovery, ids, ingest  # noqa: E402
from tsf.adapters import (SourceCodeAdapter, TLSConfigAdapter,  # noqa: E402
                          SSHConfigAdapter, LockfileAdapter)
from tsf.store import Store, CrossTenantAccess  # noqa: E402

FIX77 = os.path.join(ROOT, "qa", "chantier77", "fixtures")
FIX78 = os.path.join(ROOT, "qa", "chantier78", "fixtures")
DS = "/home/z/my-project/ecosystem/harch-cryptomap/data/lab"
DB = os.path.join(ROOT, "qa", "chantier79", "demo-assessment.db")
TS = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
ENGINE_COMMIT = "90fe116"   # harch-tsf HEAD at chantier 79 opening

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
    except (assessment.AssessmentError,
            discovery.DiscoveryError) as e:
        return label, str(e)


print("DÉMONSTRATION DE RÉFÉRENCE — CHANTIER 79 : ASSESSMENT")
print("=" * 72)

# ── 1. l'état de référence est construit (77 → 78 → 79) ──
if os.path.exists(DB):
    os.remove(DB)
store = Store(DB)
store.create_org({"id": "org_labref", "name": "Harch Reference Estate (lab)",
                  "kind": "reference-lab"})
sess = store.session("org_labref", actor="demo-79")
eng = {"id": "eng_asm79", "org_id": "org_labref",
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
erun_id = ids.new_run_id("eng_asm79")
discovery.record_run(sess, {"id": erun_id, "engagement_id": "eng_asm79",
                            "source": {"kind": "engine-scan",
                                       "version": "v0.2.3",
                                       "engine_commit": "af60123"},
                            "scope": eng["authorization"]["scope"],
                            "started_at": TS, "finished_at": TS,
                            "status": "completed",
                            "outputs": [
                                {"kind": "inventory",
                                 "evidence_id": "ev_d79_inv",
                                 "result_sha256": "0" * 64},
                                {"kind": "graph",
                                 "evidence_id": "ev_d79_graph",
                                 "result_sha256": "0" * 64}]})
r_inv = ingest.ingest_inventory(inv, reg, {"run_id": erun_id,
                                           "engine_version": "v0.2.3",
                                           "evidence_id": "ev_d79_inv",
                                           "acquired_at": TS}, sess)
r_gr = ingest.ingest_graph(graph, {"run_id": erun_id,
                                   "engine_version": "v0.2.3",
                                   "evidence_id": "ev_d79_graph",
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
areports = [discovery.submit_adapter_run(a, p, sess, "eng_asm79",
                                         acquired_at=TS,
                                         engine_commit=ENGINE_COMMIT)
            for a, p in ADAPTERS]
cbdoc = cbom.build_cbom(sess, "eng_asm79", generated_at=TS)
rep78 = cbom.record_cbom(sess, cbdoc)
ok1 = (r_inv["assets"] == 19 and r_gr["edges"] == 43
       and all(r["findings"] > 0 for r in areports)
       and cbdoc["quality"]["counts"]["assets"] == 87
       and rep78["cbom_id"] == cbdoc["id"])
step(1, "L'état de référence est construit (discovery 77 → CBOM 78 → 79)",
     ok1, "CBOM %s : %d actifs, %d relations, %d angles morts hérités "
     "— l'assessment consommera CE CBOM enregistré"
     % (cbdoc["id"], cbdoc["quality"]["counts"]["assets"],
        cbdoc["quality"]["counts"]["relations"],
        cbdoc["quality"]["counts"]["blind_spots"]))

# ── 2. l'évaluation de l'exposition est versionnée ──
doc = assessment.build_assessment(sess, cbdoc["id"], generated_at=TS)
cl = doc["exposure"]["classes"]
ok2 = (doc["quality"]["counts"]["exposure_entries"] == 87
       and cl.get("quantum-exposed") == 28
       and cl.get("quantum-resistant-present") >= 1
       and cl.get("legacy-deprecated") >= 1
       and all(e["exposure_class"] in
               ("quantum-exposed", "legacy-deprecated",
                "quantum-resistant-present", "quantum-safe",
                "unclassified", "not-assessable")
               for e in doc["exposure"]["entries"])
       and len(doc["exposure"]["unknown_exposure"])
       == cbdoc["quality"]["counts"]["blind_spots"])
step(2, "L'évaluation de l'exposition est versionnée — zone inconnue héritée",
     ok2, "87 entrées (une par actif CBOM) : %d quantum-exposed, %d "
     "legacy-deprecated, %d PQC présents, %d sûrs, %d unclassified, "
     "%d non-évaluables ; %d zones inconnues héritées des angles morts"
     % (cl.get("quantum-exposed", 0), cl.get("legacy-deprecated", 0),
        cl.get("quantum-resistant-present", 0), cl.get("quantum-safe", 0),
        cl.get("unclassified", 0), cl.get("not-assessable", 0),
        len(doc["exposure"]["unknown_exposure"])))

# ── 3. l'analyse de risque est traçable ──
small = next(a for a in doc["risk"]["analyses"]
             if any(f["code"] == "f-key-size-below-published-minimum"
                    for f in a["factors"]))
horizon = next((a for a in doc["risk"]["analyses"]
                if any(f["code"] ==
                       "f-confidentiality-horizon-beyond-crqs-window"
                       for f in a["factors"])), None)
ok3 = (len(doc["risk"]["analyses"]) == 37
       and all(f["basis"].startswith("asset:") or
               f["basis"].startswith("CBOM ")
               for a in doc["risk"]["analyses"] for f in a["factors"])
       and small["asset_id"] == "algo:rsa-1024"
       and horizon is not None)
step(3, "L'analyse de risque est traçable — chaque facteur porte sa base",
     ok3, "37 analyses ; ex. %s : %s ; ex. %s : horizon %s — facteurs "
     "observés sur les entrées CBOM, jamais inventés, jamais des "
     "« vulnérabilités démontrées »"
     % (small["asset_id"], "; ".join(f["code"] for f in small["factors"]),
        horizon["asset_id"],
        next(f["observed"] for f in horizon["factors"]
             if f["code"].startswith("f-confidentiality"))))

# ── 4. l'analyse des dépendances hérite les états des arêtes ──
impacts = doc["dependencies"]["impacts"]
n_conf = sum(1 for i in impacts if i["impact"] == "confirmed")
n_pot = sum(1 for i in impacts if i["impact"] == "potential")
edges = {(r["from"], r["to"]): r for r in cbdoc["relations"]}
conf_ok = all(i["impact"] != "confirmed" or
              (edges.get((i["exposed_asset_id"], i["impacted_id"]))
               or edges.get((i["impacted_id"], i["exposed_asset_id"])))
              ["provenance"]["evidence_ref"] == i["evidence_ref"]
              for i in impacts)
pot_ok = all(i["impact"] != "potential" or i["basis"] for i in impacts)
ok4 = n_conf == 17 and n_pot == 1 and conf_ok and pot_ok
step(4, "L'analyse des dépendances hérite les états des arêtes",
     ok4, "%d impacts confirmés (evidence_ref de l'arête au dos) + %d "
     "potentiel (base de la dérivation au dos) — une propagation "
     "inférée n'est jamais présentée comme confirmée"
     % (n_conf, n_pot))

# ── 5. la préparation PQC est symétrique ──
pqc = doc["pqc_readiness"]
ok5 = ("pqc-asset-present" in
       {c["capability"] for c in pqc["capabilities"]}
       and "quantum-exposed-estate" in
       {c["constraint"] for c in pqc["constraints"]}
       and all(c["basis"] for c in pqc["capabilities"]
               + pqc["constraints"]))
step(5, "La préparation PQC est symétrique — capacités ET contraintes",
     ok5, "%d capacité(s) [ml-kem observé, familles sûres] ; "
     "%d contraintes [estate exposé, unclassified, dangling, unmapped] "
     "— chaque côté porte sa base"
     % (len(pqc["capabilities"]), len(pqc["constraints"])))

# ── 6. la priorisation est justifiée, jamais validée d'office ──
rec79 = assessment.record_assessment(sess, doc)
top3 = doc["priorities"][:3]
all_computed = all(p["decision_status"] == "computed"
                   for p in doc["priorities"])
# the human passage: request -> settle BY THE FOUNDER
top_id = top3[0]["asset_id"]
assessment.request_human_validation(sess, doc["id"], top_id,
                                     requested_by="founder")
settled = assessment.settle_decision(sess, doc["id"], top_id,
                                     validated_by="Vitalcheffe",
                                     decision="validated")
pr_after = next(p for p in settled["priorities"]
                if p["asset_id"] == top_id)
# and the machine cannot settle its own decision
machine_refused = False
try:
    assessment.settle_decision(sess, doc["id"], top3[1]["asset_id"],
                              validated_by=assessment.ASSESSOR_VERSION,
                              decision="validated")
except assessment.AssessmentError:
    machine_refused = True
ok6 = (all_computed and len(doc["priorities"]) == 37
       and pr_after["decision_status"] == "validated"
       and machine_refused
       and doc["priorities"][0]["score"] >= doc["priorities"][1]["score"])
step(6, "La priorisation est justifiée — le passage humain démontré",
     ok6, "37 priorités nées « computed » ; top : %s (score %d, %s) ; "
     "passage humain exécuté sur la première → « validated » par "
     "Vitalcheffe (après requires-human-validation) ; l'assesseur "
     "machine qui tente de valider sa propre computation : REFUSÉ"
     % (top_id, top3[0]["score"], ", ".join(top3[0]["justification"][:3])))

# ── 7. le rapport cinq sections — et les cinq murs ──
rep = doc["report"]
sections_ok = all(rep[s] for s in ("conclusions", "evidence",
                                   "limitations", "uncertainties",
                                   "recommendations"))
limits = "\n".join(rep["limitations"])
limits_ok = (all(b["origin"] in limits for b in cbdoc["blind_spots"][:6])
             and "exposure-map-bounded" in limits
             and "no-client-environment" in limits)
refusals = []
bad1 = copy.deepcopy(doc)
bad1["exposure"]["unknown_exposure"] = []
refusals.append(refuse("zone inconnue vidée (mur #1)",
                      lambda: assessment.record_assessment(sess, bad1)))
bad2 = copy.deepcopy(doc)
imp = next(i for i in bad2["dependencies"]["impacts"]
           if i["impact"] == "potential")
imp["impact"] = "confirmed"
imp["evidence_ref"] = "run:fabricated/evidence:ev_fab79"
refusals.append(refuse("inférée promue confirmée, preuve fabriquée (mur #2)",
                      lambda: assessment.record_assessment(sess, bad2)))
bad3 = copy.deepcopy(doc)
bad3["exposure"]["entries"][0]["vulnerability_score"] = 9.9
refusals.append(refuse("champ « vulnerability » (mur #3)",
                      lambda: assessment.record_assessment(sess, bad3)))
bad4 = copy.deepcopy(doc)
bad4["priorities"][0]["decision_status"] = "validated"
refusals.append(refuse("priorité computée « validated » d'office (mur #4)",
                      lambda: assessment.record_assessment(sess, bad4)))
bad5 = copy.deepcopy(doc)
bad5["report"]["recommendations"][0]["what"] = \
    "migrates-to ml-kem performed for the estate"
refusals.append(refuse("migrates-to présent (mur #5)",
                      lambda: assessment.record_assessment(sess, bad5)))
refusals_ok = all(("REFUSED" in d or "violates" in d or "should be"
                   in d or "Additional" in d or "not enough" in d
                   or "non-empty" in d or "REFUSÉ" in d or "ACCEPTÉ"
                   not in d)
                  for _l, d in refusals)
ok7 = sections_ok and limits_ok and refusals_ok and len(refusals) == 5
step(7, "Le rapport cinq sections — les cinq murs refusent les confusions",
     ok7, "conclusions/preuves/limites/incertitudes/recommandations "
     "présentes ; limites = angles morts CBOM verbatim + limites "
     "d'assesseur ; 5 refus exécutés : %s"
     % " ; ".join("%s → %s" % (l, d[:60]) for l, d in refusals))

# ── 8. export → ré-ingestion immuable + isolation tenant ──
blob = assessment.export_assessment(doc)
okv, _d2, sha, problems = assessment.verify_exported(blob)
store.create_org({"id": "org_archive79", "name": "Archive Corp 79",
                  "kind": "client"})
arch = store.session("org_archive79", actor="demo-79")
rep2 = assessment.reingest_assessment(arch, blob)
store.create_org({"id": "org_rival", "name": "Rival Corp",
                  "kind": "client"})
rival = store.session("org_rival", actor="demo-79")
try:
    rival.get("assessment", doc["id"])
    denied = False
except CrossTenantAccess:
    denied = True
ok8 = (okv and not problems and rec79["sha256"] == rep2["sha256"]
       and rec79["evidence_id"] == rep2["evidence_id"]
       and arch.get("assessment", doc["id"])["id"] == doc["id"]
       and rival.list("assessment") == [] and denied)
step(8, "Export → ré-ingestion immuable — l'organisation rivale ne voit rien",
     ok8, "sha256 %s… identique, preuve content-addressed %s identique "
     "dans le second tenant ; rival : %s, listés : 0"
     % (sha[:12], rec79["evidence_id"],
        "refusée" if denied else "ACCÉDÉE"))

store.close()

# ── rapport ──
report = {"chantier": 79, "generated_at": TS,
          "title": "Démonstration de référence — Assessment",
          "assessment": {"id": doc["id"], "cbom_id": doc["cbom_id"],
                         "exposure_classes": cl,
                         "exposure_entries": doc["quality"]["counts"]
                         ["exposure_entries"],
                         "unknown_exposure": doc["quality"]["counts"]
                         ["unknown_exposure"],
                         "risk_analyses": doc["quality"]["counts"]
                         ["risk_analyses"],
                         "impacts": doc["quality"]["counts"]["impacts"],
                         "impacts_by_state": doc["quality"]["counts"]
                         ["impacts_by_state"],
                         "priorities": doc["quality"]["counts"]
                         ["priorities"],
                         "recommendations": doc["quality"]["counts"]
                         ["recommendations"],
                         "top3": top3, "evidence_id": rec79["evidence_id"],
                         "sha256": rec79["sha256"], "bytes": len(blob)},
          "steps": steps, "all_ok": all(s["ok"] for s in steps)}
out = os.path.join(ROOT, "qa", "chantier79", "demo-assessment.json")
json.dump(report, open(out, "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("=" * 72)
n_ok = sum(1 for s in steps if s["ok"])
print("%d/8 étapes passées → %s" % (n_ok, out))
sys.exit(0 if report["all_ok"] else 1)
