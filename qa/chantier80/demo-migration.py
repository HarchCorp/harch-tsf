#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Démo de référence du chantier 80 — Multi-hop Dependency
Intelligence & Migration Foundations (ADR-T011).

Le parcours du fondateur, EXÉCUTÉ et rapporté (mandat : démontrer
qu'Harch sait comprendre les conséquences d'une transformation
cryptographique sur une architecture entière — sans construire un
moteur qui planifie et exécute les migrations) :

1. L'état de référence est construit : 77 → 78 → 79 → 80
2. La propagation multi-sauts identifie les impacts indirects (≥ 2 sauts)
3. Chaque chemin est expliqué — ses preuves et états à chaque saut
4. Une chaîne avec relation inférée reste explicitement incertaine (mur : refus exécuté)
5. Les contraintes techniques et incompatibilités portent leurs bases observées
6. Les scénarios et work packages sont des FONDATIONS (mur : jamais exécutés, refus exécuté)
7. Le passage humain d'un work package (le moteur ne peut pas décider)
8. Export → ré-ingestion immuable — l'organisation rivale ne voit rien

Chaque étape vérifie son résultat et écrit qa/chantier80/demo-migration.json.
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

from tsf import assessment, cbom, discovery, ids, ingest, migration  # noqa: E402
from tsf.adapters import (SourceCodeAdapter, TLSConfigAdapter,  # noqa: E402
                          SSHConfigAdapter, LockfileAdapter)
from tsf.store import Store, CrossTenantAccess  # noqa: E402

FIX77 = os.path.join(ROOT, "qa", "chantier77", "fixtures")
FIX78 = os.path.join(ROOT, "qa", "chantier78", "fixtures")
DS = "/home/z/my-project/ecosystem/harch-cryptomap/data/lab"
DB = os.path.join(ROOT, "qa", "chantier80", "demo-migration.db")
TS = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
ENGINE_COMMIT = "3ab3c4a"   # harch-tsf HEAD at chantier 80 opening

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
    except (migration.MigrationError,
            discovery.DiscoveryError) as e:
        return label, str(e)


print("DÉMONSTRATION DE RÉFÉRENCE — CHANTIER 80 : "
      "MULTI-HOP DEPENDENCY INTELLIGENCE & MIGRATION FOUNDATIONS")
print("=" * 72)

# ── 1. l'état de référence est construit (77 → 78 → 79 → 80) ──
if os.path.exists(DB):
    os.remove(DB)
store = Store(DB)
store.create_org({"id": "org_labref", "name": "Harch Reference Estate (lab)",
                  "kind": "reference-lab"})
sess = store.session("org_labref", actor="demo-80")
eng = {"id": "eng_mig80", "org_id": "org_labref",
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
erun_id = ids.new_run_id("eng_mig80")
discovery.record_run(sess, {"id": erun_id, "engagement_id": "eng_mig80",
                            "source": {"kind": "engine-scan",
                                       "version": "v0.2.3",
                                       "engine_commit": "af60123"},
                            "scope": eng["authorization"]["scope"],
                            "started_at": TS, "finished_at": TS,
                            "status": "completed",
                            "outputs": [
                                {"kind": "inventory",
                                 "evidence_id": "ev_80_inv",
                                 "result_sha256": "0" * 64},
                                {"kind": "graph",
                                 "evidence_id": "ev_80_graph",
                                 "result_sha256": "0" * 64}]})
ingest.ingest_inventory(inv, reg, {"run_id": erun_id,
                                   "engine_version": "v0.2.3",
                                   "evidence_id": "ev_80_inv",
                                   "acquired_at": TS}, sess)
ingest.ingest_graph(graph, {"run_id": erun_id,
                            "engine_version": "v0.2.3",
                            "evidence_id": "ev_80_graph",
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
areports = [discovery.submit_adapter_run(a, p, sess, "eng_mig80",
                                        acquired_at=TS,
                                        engine_commit=ENGINE_COMMIT)
            for a, p in ADAPTERS]
cbdoc = cbom.build_cbom(sess, "eng_mig80", generated_at=TS)
cbom.record_cbom(sess, cbdoc)
asdoc = assessment.build_assessment(sess, cbdoc["id"], generated_at=TS)
assessment.record_assessment(sess, asdoc)
mdoc = migration.build_migration(sess, asdoc["id"], generated_at=TS)
rep80 = migration.record_migration(sess, mdoc)
ok1 = (cbdoc["quality"]["counts"]["assets"] == 87
       and asdoc["quality"]["counts"]["exposure_entries"] == 87
       and all(r["findings"] > 0 for r in areports)
       and mdoc["assessment_id"] == asdoc["id"]
       and rep80["migration_id"] == mdoc["id"])
step(1, "L'état de référence est construit (77 → 78 → 79 → 80)",
     ok1, "CBOM %s (%d actifs, %d relations) → assessment %s → "
     "migration %s — la couche 80 consomme l'assessment ENREGISTRÉ, "
     "elle ne ré-observe rien"
     % (cbdoc["id"], cbdoc["quality"]["counts"]["assets"],
        cbdoc["quality"]["counts"]["relations"], asdoc["id"],
        mdoc["id"]))

# ── 2. la propagation multi-sauts identifie les impacts indirects ──
counts = mdoc["quality"]["counts"]
impacts79 = {(i["exposed_asset_id"], i["impacted_id"])
             for i in asdoc["dependencies"]["impacts"]}
pairs80 = {(e["source_asset_id"], e["impacted_id"])
           for e in mdoc["propagation"]["blast_radius"]}
new_pairs = pairs80 - impacts79
deep = [e for e in mdoc["propagation"]["blast_radius"]
        if e["min_depth"] >= 2]
ok2 = (counts["sources"] == 37 and counts["multi_hop_entries"] >= 20
       and impacts79 <= pairs80
       and all(e["min_depth"] <= mdoc["max_depth"] for e in deep))
step(2, "La propagation multi-sauts identifie les impacts indirects",
     ok2, "37 sources exposées propagées sur ≤ %d sauts : %d paires "
     "impactées (%d confirmées, %d potentielles) dont %d à ≥ 2 sauts — "
     "%d paires que le one-hop du 79 ne voyait pas"
     % (mdoc["max_depth"], counts["blast_radius_entries"],
        counts["blast_radius_by_state"].get("confirmed", 0),
        counts["blast_radius_by_state"].get("potential", 0),
        counts["multi_hop_entries"], len(new_pairs)))

# ── 3. chaque chemin est expliqué — preuves et états par saut ──
rels = {r["id"]: r for r in cbdoc["relations"]}
hop_ok = True
for p in mdoc["paths"][:40]:
    node = p["source_asset_id"]
    for h in p["hops"]:
        rel = rels.get(h["relation_id"])
        if rel is None or rel["state"] != h["state"]:
            hop_ok = False
            break
        node = h["to"] if h["from"] == node else h["from"]
    if node != p["reached_id"]:
        hop_ok = False
sample = max((p for p in mdoc["paths"]), key=lambda p: p["depth"])
ok3 = (counts["paths"] >= 100 and hop_ok
       and all(h["evidence_ref"] for p in mdoc["paths"]
               for h in p["hops"] if h["state"] == "confirmed"))
step(3, "Chaque chemin est expliqué — preuves et états à chaque saut",
     ok3, "%d chemins explicites (jusqu'à %d sauts, %d tronqués "
     "comptés) : chaque saut cite SA relation CBOM avec son état et sa "
     "preuve au dos — ex. %s : %s"
     % (counts["paths"], sample["depth"], counts["paths_truncated"],
        sample["id"],
        " → ".join("%s[%s]" % (h["relation_id"][:24], h["state"])
                   for h in sample["hops"])))

# ── 4. une chaîne avec relation inférée reste incertaine (mur) ──
degraded = [p for p in mdoc["paths"] if p["state"] == "potential"]
conf79 = {(i["exposed_asset_id"], i["impacted_id"]): i["impact"]
          for i in asdoc["dependencies"]["impacts"]}
one_hop_coherent = all(
    conf79.get((e["source_asset_id"], e["impacted_id"]), e["state"])
    == e["state"]
    for e in mdoc["propagation"]["blast_radius"] if e["min_depth"] == 1)
bad = copy.deepcopy(mdoc)
pbad = next(p for p in bad["paths"] if p["state"] == "potential")
pbad["state"] = "confirmed"
for h in pbad["hops"]:
    if h["state"] == "inferred":
        h["state"] = "confirmed"
        h["evidence_ref"] = "run:fabricated/evidence:ev_fab80"
        del h["basis"]
refusals = [refuse("chaîne dégradée promue confirmée, preuve fabriquée "
                   "(mur a)", lambda: migration.record_migration(sess, bad))]
ok4 = (len(degraded) == 1
       and degraded[0]["inferred_hops"] >= 1
       and one_hop_coherent
       and ("REFUSED" in refusals[0][1] or "violates" in refusals[0][1]))
step(4, "Une chaîne avec relation inférée reste explicitement incertaine",
     ok4, "%d chemin dégradé (≥ 1 saut inféré) reste « potential » — "
     "l'état du chemin = l'état de son maillon le plus faible ; la "
     "tentative de promotion avec preuve fabriquée : %s"
     % (len(degraded), refusals[0][1][:90]))

# ── 5. les contraintes portent leurs bases observées ──
cons = mdoc["constraints"]
codes = {c["code"] for c in cons}
scoped = [c for c in cons if c.get("scope_asset_id")]
estate_lvl = [c for c in cons if not c.get("scope_asset_id")]
ok5 = (len(cons) >= 40 and len(scoped) >= 30
       and all(c["observed"] and c["basis"] for c in cons)
       and {"c-exposure-requires-replacement",
            "c-existing-pqc-capacity",
            "c-dangling-references-estate",
            "c-standardization-pending"} <= codes)
step(5, "Les contraintes techniques et incompatibilités portent leurs bases",
     ok5, "%d contraintes (%d par actif, %d d'estate) — ex. %s observée "
     "« %s » ; %s ; incompatibilité de standardisation : %d "
     "scénario(s) jwt-signature"
     % (len(cons), len(scoped), len(estate_lvl),
        cons[0]["code"], cons[0]["observed"],
        "capacité PQC existante déclarée" if
        "c-existing-pqc-capacity" in codes else "PQC absent",
        sum(1 for s in mdoc["scenarios"]
            if s.get("proposed_target", {})
            .get("target_class", "").find("JOSE") >= 0)))

# ── 6. les scénarios et work packages sont des FONDATIONS (mur) ──
scns, wps = mdoc["scenarios"], mdoc["work_packages"]
refuse_exec = copy.deepcopy(mdoc)
refuse_exec["work_packages"][0]["status"] = "approved"
refuse_exec["work_packages"][0]["decided_by"] = "someone"
refusals.append(refuse("work package « approved » d'office (mur c)",
                       lambda: migration.record_migration(
                           sess, refuse_exec)))
refuse_mt = copy.deepcopy(mdoc)
refuse_mt["notes"] = "migrates-to done for the estate"
refusals.append(refuse("migrates-to présent (mur c)",
                       lambda: migration.record_migration(sess,
                                                          refuse_mt)))
targeted = [s for s in scns if s.get("proposed_target")]
ok6 = (all(s["status"] == "drafted" for s in scns)
       and all(w["status"] == "proposed" for w in wps)
       and len(scns) == len(wps) == 37
       and all(s["inherited_uncertainties"] for s in scns)
       and all("REFUSED" in d or "violates" in d
               for _l, d in refusals[1:]))
step(6, "Les scénarios et work packages sont des FONDATIONS",
     ok6, "37 scénarios « drafted » (chacun hérite priorité du 79, "
     "rayon, contraintes activées et incertitudes) + 37 packages "
     "« proposed » (cibles au niveau classe publiée, scope confirmé "
     "séparé du scope incertain) ; %d avec cible proposée ; refus "
     "exécutés : %s" % (len(targeted),
                        " ; ".join("%s → %s" % (l, d[:40])
                                   for l, d in refusals[1:])))

# ── 7. le passage humain d'un work package ──
wp_id = wps[0]["id"]
migration.request_wp_decision(sess, mdoc["id"], wp_id,
                              requested_by="founder")
settled = migration.settle_wp_decision(sess, mdoc["id"], wp_id,
                                       decided_by="Vitalcheffe",
                                       decision="approved")
wp_after = next(w for w in settled["work_packages"] if w["id"] == wp_id)
machine_refused = False
try:
    migration.settle_wp_decision(sess, mdoc["id"], wps[1]["id"],
                                  decided_by=migration
                                  .MIGRATION_ENGINE_VERSION,
                                  decision="approved")
except migration.MigrationError:
    machine_refused = True
hist = sess.history("migration", mdoc["id"])
ok7 = (wp_after["status"] == "approved"
       and wp_after["decided_by"] == "Vitalcheffe"
       and machine_refused and len(hist) >= 3)
step(7, "Le passage humain d'un work package — le moteur ne décide pas",
     ok7, "package %s : proposed → requires-human-decision (requested_by "
     "founder) → « approved » par Vitalcheffe — une approbation est une "
     "décision humaine, jamais une livraison ; le moteur %s qui tente de "
     "décider : REFUSÉ ; %d versions en store"
     % (wp_id, migration.MIGRATION_ENGINE_VERSION, len(hist)))

# ── 8. export → ré-ingestion immuable + isolation tenant ──
blob = migration.export_migration(mdoc)
okv, _d2, sha, problems = migration.verify_exported(blob)
store.create_org({"id": "org_archive80", "name": "Archive Corp 80",
                  "kind": "client"})
arch = store.session("org_archive80", actor="demo-80")
rep2 = migration.reingest_migration(arch, blob)
store.create_org({"id": "org_rival", "name": "Rival Corp",
                  "kind": "client"})
rival = store.session("org_rival", actor="demo-80")
try:
    rival.get("migration", mdoc["id"])
    denied = False
except CrossTenantAccess:
    denied = True
ok8 = (okv and not problems and rep80["sha256"] == rep2["sha256"]
       and rep80["evidence_id"] == rep2["evidence_id"]
       and arch.get("migration", mdoc["id"])["id"] == mdoc["id"]
       and rival.list("migration") == [] and denied)
step(8, "Export → ré-ingestion immuable — l'organisation rivale ne voit rien",
     ok8, "sha256 %s… identique, preuve content-addressed %s identique "
     "dans le second tenant ; rival : %s, listés : 0"
     % (sha[:12], rep80["evidence_id"],
        "refusée" if denied else "ACCÉDÉE"))

store.close()

# ── rapport ──
report = {"chantier": 80, "generated_at": TS,
          "title": "Démonstration de référence — Multi-hop Dependency "
                   "Intelligence & Migration Foundations",
          "migration": {"id": mdoc["id"],
                        "assessment_id": mdoc["assessment_id"],
                        "cbom_id": mdoc["cbom_id"],
                        "counts": counts,
                        "engine": mdoc["engine"],
                        "evidence_id": rep80["evidence_id"],
                        "sha256": rep80["sha256"],
                        "bytes": len(blob)},
          "steps": steps, "all_ok": all(s["ok"] for s in steps)}
out = os.path.join(ROOT, "qa", "chantier80", "demo-migration.json")
json.dump(report, open(out, "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("=" * 72)
n_ok = sum(1 for s in steps if s["ok"])
print("%d/8 étapes passées → %s" % (n_ok, out))
sys.exit(0 if report["all_ok"] else 1)
