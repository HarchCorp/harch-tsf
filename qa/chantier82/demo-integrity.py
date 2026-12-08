#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Démo de référence du chantier 82 — Governance, CI & Continuous
Integrity (ADR-T013).

Le mandat du fondateur, EXÉCUTÉ et rapporté (« rendre les garanties
des chantiers 77 à 81 systématiquement vérifiables et empêcher leur
régression » — jamais une couche abstraite de gouvernance) :

1. La batterie obligatoire s'exécute pour de vrai — 7 portes, faits et
   empreintes stables (déterminisme démontré)
2. Contract enforcement — les contrats gelés par manifeste, la casse de
   compatibilité CBOM DÉTECTÉE
3. Regression protection — 8 sondes REFUSÉES + un sabotage de couche
   antérieure (80) fait ÉCHOUER la batterie, restaurée → vert
4. Provenance integrity — les preuves re-hachées depuis leurs octets,
   l'altération SQL DÉTECTÉE
5. Governance integrity — approbation périmée cachée, promotion
   automatique et vocabulaire d'exécution REFUSÉS
6. Release integrity — l'attestation enregistrée PAR RÉ-EXÉCUTION, les
   quatre fabrications REFUSÉES
7. Immuabilité et isolation — export → verify → ré-ingestion en deux
   tenants, même preuve content-addressed
8. Le rapport de record — l'héritage quintuple des limites

Chaque étape vérifie son résultat et écrit qa/chantier82/demo-integrity.json.
"""
import copy
import hashlib
import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, ROOT)

from tsf import integrity  # noqa: E402
from tsf import migration as migration_mod  # noqa: E402
from tsf.store import Store, CrossTenantAccess  # noqa: E402

TS = "2026-12-08T23:59:00Z"
DB = os.path.join(ROOT, "qa", "chantier82", "demo-integrity.db")
steps = []


def step(n, name, ok, detail):
    steps.append({"n": n, "step": name, "ok": ok,
                  "detail": str(detail)[:400]})
    print("  %s %d. %s — %s" % ("✓" if ok else "✗", n, name,
                                 str(detail)[:110]))


print("DÉMONSTRATION DE RÉFÉRENCE — CHANTIER 82 : GOVERNANCE, CI & "
      "CONTINUOUS INTEGRITY")
print("=" * 72)

# ── 1. la batterie obligatoire s'exécute pour de vrai ──
t0 = time.time()
doc = integrity.run_release_battery(generated_at=TS)
doc2 = integrity.run_release_battery(generated_at=TS)
elapsed = time.time() - t0
ga = {g["code"]: (g["ok"], g["facts"], g["digest"])
      for g in doc["battery"]["gates"]}
gb = {g["code"]: (g["ok"], g["facts"], g["digest"])
      for g in doc2["battery"]["gates"]}
ok1 = (doc["verdict"] == "conform" and ga == gb
       and all(g["mandatory"] and g["executed"] and g["ok"]
               for g in doc["battery"]["gates"]))
step(1, "La batterie obligatoire s'exécute pour de vrai", ok1,
     "7 portes toutes mandatory+executed+ok en %.1fs par exécution — "
     "contrats bien formés (22), 16/16 exemples témoins, manifeste "
     "gelé (0 changement), chaîne rejouée 77→81 (87 actifs, 37 "
     "packages sur 8 arêtes dures), 8/8 sondes refusées, %d preuves "
     "re-hachées, registre 40/40 épinglé ; DEUX exécutions → mêmes "
     "faits, mêmes empreintes, même id (%s) — le déterminisme qui "
     "rend la ré-exécution comparable"
     % (elapsed, doc["quality"]["counts"]["evidence_rows_verified"],
        doc["id"]))

# ── 2. contract enforcement : la casse de compatibilité DÉTECTÉE ──
tmp = tempfile.mkdtemp(prefix="contracts-mut-82-")
for fn in os.listdir(integrity.CONTRACTS_DIR):
    shutil.copy(os.path.join(integrity.CONTRACTS_DIR, fn),
                os.path.join(tmp, fn))
mut_path = os.path.join(tmp, "cbom-1.0.0.schema.json")
mut = json.load(open(mut_path, encoding="utf-8"))
mut["properties"]["relations"]["minItems"] = 1000
json.dump(mut, open(mut_path, "w", encoding="utf-8"), indent=1)
ok_c, results = integrity.contract_compatibility(tmp)
bad = [r["example"] for r in results if not r["ok"]]
manifest = integrity.contract_manifest(tmp)
changes = [fn for fn, sha in manifest.items()
           if integrity.FROZEN_CONTRACTS.get(fn) != sha]
shutil.rmtree(tmp, ignore_errors=True)
ok2 = (not ok_c and "cbom__reference.json" in bad
       and changes == ["cbom-1.0.0.schema.json"])
step(2, "Contract enforcement — la casse détectée", ok2,
     "le contrat CBOM muté (relations minItems 1000) invalide le "
     "document de référence : DÉTECTÉ par les témoins ; et le "
     "manifeste gelé signale le fichier changé (%s) — tout changement "
     "d'octet d'un contrat, cassant ou pas, est détecté" % changes)

# ── 3. regression protection : sondes + sabotage de couche antérieure ──
estate_dir = tempfile.mkdtemp(prefix="estate-82-")
estate = integrity._scratch_estate(os.path.join(estate_dir, "replay.db"))
probe_results = [probe(estate) for probe in integrity.PROBES]
refused = sum(1 for r in probe_results if r["refused"])
# le sabotage : le 80 vide ses limitations (une régression de couche
# antérieure) → la chaîne casse au 80/81 → la batterie ÉCHOUE
real_report = migration_mod._report


def sabotage_report(*args, **kwargs):
    report = real_report(*args, **kwargs)
    report["limitations"] = []
    return report


migration_mod._report = sabotage_report
sabotaged = integrity.run_release_battery(generated_at=TS)
migration_mod._report = real_report
gate = next(g for g in sabotaged["battery"]["gates"]
            if g["code"] == "g-chain-replay")
restored = integrity.run_release_battery(generated_at=TS)
ok3 = (refused == 8 and sabotaged["verdict"] == "non-conform"
       and not gate["ok"] and "migration-80" in gate["detail"]
       and restored["verdict"] == "conform")
step(3, "Regression protection — 8 sondes refusées, sabotage détecté",
     ok3,
     "8/8 sondes REFUSÉES (promotion inférée au store, dérivation "
     "promue, impact promu, chaîne promue, approbation automatique, "
     "vocabulaire d'exécution, péremption cachée, mensonge de sha) ; "
     "le 80 sabordé (limitations vidées) → la batterie « non-conform », "
     "la porte g-chain-replay cite « %s… », la panne déclarée dans les "
     "limites ; restauré → « conform »"
     % gate["detail"][:60])

# ── 4. provenance integrity : les preuves re-hachées, l'altération vue ──
ok_scan, report = integrity.provenance_scan(estate["session"])
conn = estate["session"].store.conn
row = conn.execute("SELECT id FROM evidence WHERE org_id = ? LIMIT 1",
                   (estate["session"].org_id,)).fetchone()
conn.execute("UPDATE evidence SET bytes = ? WHERE id = ? AND org_id = ?",
             (b"tampered bytes", row["id"],
              estate["session"].org_id))
conn.commit()
ok_tamper, report_t = integrity.provenance_scan(estate["session"])
ok4 = (ok_scan and not report["mismatches"]
       and not ok_tamper and report_t["mismatches"])
step(4, "Provenance integrity — l'altération DÉTECTÉE", ok4,
     "%d preuve(s) re-hachées depuis leurs octets, %d document(s) de "
     "couche revalidés contre leurs contrats, 0 écart ; la preuve "
     "altérée par SQL direct : DÉTECTÉE (%s)"
     % (report["evidence_rows"], report["docs_revalidated"],
        report_t["mismatches"][0][:70] if report_t["mismatches"] else "?"))
integrity._close_estate(estate)
shutil.rmtree(estate_dir, ignore_errors=True)

# ── 5. governance integrity : les murs du 81 re-attaqués ──
estate_dir2 = tempfile.mkdtemp(prefix="estate-82b-")
estate2 = integrity._scratch_estate(os.path.join(estate_dir2, "replay.db"))
p_stale = integrity._probe_orchestration_hidden_staleness(estate2)
p_auto = integrity._probe_orchestration_auto_approval(estate2)
p_vocab = integrity._probe_orchestration_execution_vocab(estate2)
p_evidence = integrity._probe_evidence_sha_lie(estate2)
ok5 = (p_stale["refused"] and p_auto["refused"]
       and p_vocab["refused"] and p_evidence["refused"])
step(5, "Governance integrity — péremption, promotion, vocabulaire", ok5,
     "l'approbation périmée cachée (bornée à l'ancienne empreinte, "
     "déclarée valide) : REFUSÉE depuis les octets ; le package réglé "
     "à l'arrivée : REFUSÉ au record gate ; le vocabulaire "
     "d'exécution : REFUSÉ ; le mensonge de sha à l'écriture : REFUSÉ — "
     "les murs du 81 sont des propriétés permanentes de la batterie")
integrity._close_estate(estate2)
shutil.rmtree(estate_dir2, ignore_errors=True)

# ── 6. release integrity : l'attestation par ré-exécution ──
if os.path.exists(DB):
    os.remove(DB)
store = Store(DB)
store.create_org({"id": "org_rel82", "name": "Release Corp 82",
                  "kind": "client"})
sess = store.session("org_rel82", actor="demo-82")
rep = integrity.record_release(sess, doc)
refusals = []


def refuse(label, fn):
    try:
        fn()
        return label, "ACCEPTÉ ! (le refus a FAILLI)"
    except Exception as e:  # noqa: BLE001 — any refusal counts
        return label, str(e)[:150]


# fabrication 1 : verdict menteur (conform + porte en échec)
f1 = copy.deepcopy(doc)
g1 = next(g for g in f1["battery"]["gates"]
          if g["code"] == "g-examples-valid")
g1["ok"] = False
f1["battery"]["counts"]["passed"] -= 1
refusals.append(refuse("verdict « conform » sur une porte en échec",
                       lambda: integrity.record_release(sess, f1)))
# fabrication 2 : une porte manquante au set versionné
f2 = copy.deepcopy(doc)
f2["battery"]["gates"] = [g for g in f2["battery"]["gates"]
                          if g["code"] != "g-registry-integrity"]
f2["battery"]["counts"]["gates"] -= 1
refusals.append(refuse("porte absente du set versionné",
                       lambda: integrity.record_release(sess, f2)))
# fabrication 3 : faits modifiés, empreinte périmée
f3 = copy.deepcopy(doc)
g3 = next(g for g in f3["battery"]["gates"]
          if g["code"] == "g-examples-valid")
g3["facts"]["valid"] = 15
refusals.append(refuse("empreinte de porte incohérente",
                       lambda: integrity.record_release(sess, f3)))
# fabrication 4 : le mensonge PARFAITEMENT cohérent — seule la
# ré-exécution peut le voir
f4 = copy.deepcopy(doc)
g4 = next(g for g in f4["battery"]["gates"]
          if g["code"] == "g-examples-valid")
g4["facts"]["valid"] = 15
g4["facts"]["examples"] = 17
g4["digest"] = integrity._gate_digest(g4["code"], g4["ok"], g4["facts"])
refusals.append(refuse("mensonge cohérent (faits + empreinte "
                       "recalculés)", lambda: integrity.record_release(
                           sess, f4)))
ok6 = (rep["reexecuted"] and rep["reexecution_verdict"] == "conform"
       and all("REFUSÉ" in d or "REFUSED" in d or "refuse" in d.lower()
               or "violate" in d.lower() for _l, d in refusals))
step(6, "Release integrity — l'enregistrement ré-exécute la batterie",
     ok6,
     "l'attestation vraie enregistrée PAR ré-exécution (les 7 portes "
     "re-comparées : codes, verdicts, faits, empreintes) ; les quatre "
     "fabrications REFUSÉES : %s"
     % " ; ".join("%s → %s" % (l, d[:42]) for l, d in refusals))

# ── 7. immuabilité et isolation ──
blob = integrity.export_release(doc)
okv, _d, sha, problems = integrity.verify_exported(blob)
store.create_org({"id": "org_arch82a", "name": "Archive Corp 82a",
                  "kind": "client"})
store.create_org({"id": "org_arch82b", "name": "Archive Corp 82b",
                  "kind": "client"})
arch_a = store.session("org_arch82a", actor="demo-82")
arch_b = store.session("org_arch82b", actor="demo-82")
rep_a = integrity.reingest_release(arch_a, blob)
rep_b = integrity.reingest_release(arch_b, blob)
store.create_org({"id": "org_rival82", "name": "Rival Corp 82",
                  "kind": "client"})
rival = store.session("org_rival82", actor="demo-82")
try:
    rival.get("release", doc["id"])
    denied = False
except CrossTenantAccess:
    denied = True
recorded = sess.get("release", doc["id"])
ok7 = (okv and not problems
       and rep_a["sha256"] == sha == rep_b["sha256"]
       and rep_a["evidence_id"] == rep_b["evidence_id"]
       and integrity.export_release(recorded) == blob
       and rival.list("release") == [] and denied)
step(7, "Immuabilité et isolation — deux tenants, même preuve", ok7,
     "export → verify → ré-ingestion dans DEUX tenants : mêmes octets → "
     "même sha256 %s… → même preuve content-addressed %s ; la version "
     "enregistrée se ré-exporte à l'octet près ; rivale : %s"
     % (sha[:12], rep_a["evidence_id"],
        "aveugle" if denied else "ACCÉDÉE !"))

# ── 8. le rapport de record — l'héritage quintuple ──
lims = doc["report"]["limitations"]
n_blind = sum(1 for l in lims if l.startswith("inherited from CBOM"))
n_asm = sum(1 for l in lims
            if l.startswith("assessment method limit (79"))
n_mig = sum(1 for l in lims
            if l.startswith("migration engine limit (80"))
n_orc = sum(1 for l in lims
            if l.startswith("orchestration engine limit (81"))
n_int = sum(1 for l in lims
            if l.startswith("integrity engine limit (82"))
has_npclaim = any("no-production-claim" in l for l in lims)
has_hosted = any("hosted-ci-not-wired" in l for l in lims)
ok8 = (n_blind >= 1 and n_asm == 5 and n_mig == 6 and n_orc == 7
       and n_int == 5 and has_npclaim and has_hosted
       and doc["quality"]["counts"]["limitations"] == len(lims))
step(8, "Le rapport de record — l'héritage quintuple", ok8,
     "cinq sections ; %d limitations héritées VERBATIM (%d angles "
     "morts CBOM + %d assesseur 79 + %d moteur 80 + %d moteur 81 + %d "
     "moteur 82 dont no-production-claim et hosted-ci-not-wired) ; "
     "verdict « %s » : la batterie de LABORATOIRE, jamais une "
     "revendication de production"
     % (len(lims), n_blind, n_asm, n_mig, n_orc, n_int, doc["verdict"]))

store.close()

# ── rapport ──
report = {"chantier": 82, "generated_at": TS,
          "title": "Démonstration de référence — Governance, CI & "
                   "Continuous Integrity",
          "release": {"id": doc["id"], "verdict": doc["verdict"],
                      "battery": doc["battery"]["version"],
                      "gates": doc["battery"]["counts"],
                      "replay": doc["replay"],
                      "evidence_id": rep["evidence_id"],
                      "sha256": rep["sha256"]},
          "steps": steps, "all_ok": all(s["ok"] for s in steps)}
out = os.path.join(ROOT, "qa", "chantier82", "demo-integrity.json")
json.dump(report, open(out, "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("=" * 72)
n_ok = sum(1 for s in steps if s["ok"])
print("%d/%d étapes passées → %s" % (n_ok, len(steps), out))
sys.exit(0 if report["all_ok"] else 1)
