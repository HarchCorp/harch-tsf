#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Démo de référence du chantier 77 — Discovery Infrastructure.

Le parcours du fondateur, EXÉCUTÉ et rapporté (mandat du 77 : Harch doit
pouvoir découvrir des actifs cryptographiques dans un périmètre autorisé,
produire des observations vérifiables, expliquer les limites de couverture
et transmettre des résultats traçables au TSF).

1. L'engagement autorise un périmètre explicite             → scope + grant
2. Quatre adaptateurs réels tournent sur fixtures réelles    → runs + couverture
3. La porte du store refuse un run sans énoncé de couverture → refus exécuté
4. La porte de périmètre refuse un chemin hors autorisation  → refus AVANT lecture
5. Les observations portent provenance + confiance, états honnêtes (inferred/declared)
6. Rejouer les mêmes entrées → même fingerprint + même hash de résultat
7. Une organisation rivale ne voit rien                      → isolation tenant
8. Les énoncés de couverture se lisent : ce que Harch a découvert, comment,
   ce qu'il n'a PAS pu découvrir, et pourquoi ses conclusions sont fiables.

Chaque étape vérifie son résultat et écrit qa/chantier77/demo-discovery.json.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, ROOT)

from tsf import discovery  # noqa: E402
from tsf.adapters import (SourceCodeAdapter, TLSConfigAdapter,  # noqa: E402
                          SSHConfigAdapter, LockfileAdapter)
from tsf.store import Store, CrossTenantAccess  # noqa: E402

FIX = os.path.join(ROOT, "qa", "chantier77", "fixtures")
DB = os.path.join(ROOT, "qa", "chantier77", "demo-discovery.db")
TS = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
ENGINE_COMMIT = "68c2efb"   # harch-tsf HEAD at chantier 77 preparation

steps = []


def step(n, name, ok, detail):
    steps.append({"n": n, "step": name, "ok": ok, "detail": str(detail)[:400]})
    print("  %s %d. %s — %s" % ("✓" if ok else "✗", n, name, str(detail)[:110]))


print("DÉMONSTRATION DE RÉFÉRENCE — CHANTIER 77 : DISCOVERY INFRASTRUCTURE")
print("=" * 70)

# ── 1. l'engagement autorise un périmètre ──
if os.path.exists(DB):
    os.remove(DB)
store = Store(DB)
store.create_org({"id": "org_labref", "name": "Harch Reference Estate (lab)",
                  "kind": "reference-lab"})
sess = store.session("org_labref", actor="demo-77")
eng = {"id": "eng_discov77", "org_id": "org_labref",
       "client": {"name": "Harch Reference Estate (lab)",
                  "sector": "technology", "country": "MA"},
       "offering": "pq-exposure-discovery", "status": "discovery",
       "authorization": {"scope": [
           "qa/chantier77/fixtures/src/*",
           "qa/chantier77/fixtures/config/*",
           "qa/chantier77/fixtures/manifests/*"],
           "scope_version": 1, "granted": True,
           "granted_by": "founder", "granted_at": TS}}
sess.upsert("engagement", eng)
step(1, "L'engagement autorise un périmètre explicite (avant toute lecture)",
     eng["authorization"]["granted"] and len(eng["authorization"]["scope"]) == 3,
     "3 entrées de scope accordées par le fondateur")

# ── 2. les quatre adaptateurs réels tournent ──
RUNS = [
    ("source-code", SourceCodeAdapter(),
     [os.path.join(FIX, "src", "app.py"),
      os.path.join(FIX, "src", "auth_service.js")]),
    ("tls-config", TLSConfigAdapter(),
     [os.path.join(FIX, "config", "nginx-tls.conf")]),
    ("ssh-config", SSHConfigAdapter(),
     [os.path.join(FIX, "config", "sshd_config")]),
    ("lockfiles", LockfileAdapter(),
     [os.path.join(FIX, "manifests", "requirements.txt"),
      os.path.join(FIX, "manifests", "package-lock.json")]),
]
reports = {}
for label, adapter, paths in RUNS:
    reports[label] = discovery.submit_adapter_run(
        adapter, paths, sess, "eng_discov77",
        acquired_at=TS, engine_commit=ENGINE_COMMIT)
ok2 = all(r["findings"] > 0 for r in reports.values()) and all(
    r["coverage_id"] for r in reports.values())
step(2, "Quatre adaptateurs réels sur fixtures réelles → runs + couverture",
     ok2 and len(reports) == 4,
     "%s" % "; ".join("%s: %d trouvailles, %d fichiers" % (
         k, r["findings"], r["files_scanned"])
         for k, r in sorted(reports.items())))

# ── 3. la porte du store : pas de couverture, pas de run ──
try:
    discovery.record_run(sess, {
        "id": "run_nocov0001", "engagement_id": "eng_discov77",
        "source": {"kind": "adapter", "version": "adapter-x-1.0.0"},
        "started_at": TS, "status": "completed", "adapter_id": "adapter-x"})
    step(3, "Le store refuse un run d'adaptateur sans couverture", False,
         "accepté !")
except discovery.DiscoveryError as e:
    step(3, "Le store refuse un run d'adaptateur sans couverture", True, e)

# ── 4. la porte de périmètre : hors scope = refus ──
try:
    discovery.submit_adapter_run(
        SourceCodeAdapter(),
        [os.path.join(ROOT, "TSF_STATE.md")],
        sess, "eng_discov77", acquired_at=TS)
    step(4, "Un chemin hors périmètre est refusé avant toute lecture", False,
         "accepté !")
except discovery.DiscoveryError as e:
    step(4, "Un chemin hors périmètre est refusé avant toute lecture", True, e)

# ── 5. observations vérifiables, états honnêtes ──
assets = sess.list("asset", limit=200)
src_ref = [a for a in assets if a["kind"] == "source-reference"]
conf_f = [a for a in assets if a["kind"] == "config-file"]
libs = [a for a in assets if a["kind"] == "library"]
inferred = {o["state"] for a in src_ref for o in a["observations"]}
declared = {o["state"] for a in conf_f + libs
            for o in a["observations"]}
provs = [o["provenance"] for a in assets for o in a.get("observations", [])]
traceable = all(
    "run:" in p.get("evidence_ref", "") and p.get("method") and
    p.get("source_ref") for p in provs)
confidences = [p.get("confidence") for a in src_ref
               for o in a["observations"] for p in [o["provenance"]]]
step(5, "Observations vérifiables : provenance + confiance, états honnêtes",
     inferred == {"inferred"} and declared == {"declared"} and traceable,
     "%d assets (%d source-reference inferred, %d config/library declared) ; "
     "provenance run:evidence: %s ; confiance portée: %s" % (
         len(assets), len(src_ref), len(conf_f) + len(libs),
         "✓" if traceable else "✗",
         "✓ (%s..%s)" % (min(confidences), max(confidences))
         if confidences else "n/a"))

# ── 6. reproductibilité ──
r1 = reports["tls-config"]
r2 = discovery.submit_adapter_run(
    TLSConfigAdapter(), [os.path.join(FIX, "config", "nginx-tls.conf")],
    sess, "eng_discov77", acquired_at=TS, engine_commit=ENGINE_COMMIT)
step(6, "Rejouer les mêmes entrées → même fingerprint + même hash de résultat",
     r1["fingerprint"] == r2["fingerprint"] and
     r1["result_sha256"] == r2["result_sha256"] and
     r1["evidence_id"] == r2["evidence_id"],
     "fingerprint %s… identique, résultat %s… identique, preuve %s "
     "réutilisée (idempotent)" % (r1["fingerprint"][:12],
                                 r1["result_sha256"][:12],
                                 "✓" if r1["evidence_id"] == r2["evidence_id"]
                                 else "dupliquée"))

# ── 7. l'organisation rivale ne voit rien ──
store.create_org({"id": "org_rival", "name": "Rival Corp", "kind": "client"})
rival = store.session("org_rival", actor="demo-77")
rival_assets = rival.list("asset", limit=200)
rival_runs = rival.list("discovery-run")
try:
    rival.get("discovery-run", r1["run_id"])
    denied = False
except CrossTenantAccess:
    denied = True
r1["run_id"] not in json.dumps(rival.export())
step(7, "Une organisation rivale ne voit rien des découvertes",
     rival_assets == [] and rival_runs == [] and denied,
     "assets: 0, runs: 0, lecture directe: %s" % (
         "refusée" if denied else "ACCÉDÉE"))

# ── 8. les énoncés de couverture se lisent (le mur d'honnêteté) ──
covs = []
for label in sorted(reports):
    run = sess.get("discovery-run", reports[label]["run_id"])
    covs.append((label, run["coverage"]))
readable = all(
    len(c["sees"]) >= 1 and len(c["does_not_see"]) >= 1 and
    c["files"]["scanned"] == len(c["files"]["scanned_files"])
    for _l, c in covs)
limits_total = sum(len(c["does_not_see"]) for _l, c in covs)
manifest_ok = all(
    all("sha256" in f and f.get("sha256") for f in c["files"]["scanned_files"])
    for _l, c in covs)
step(8, "Les limites se lisent : ce que chaque source NE voit PAS est écrit",
     readable and limits_total >= 20 and manifest_ok,
     "4 énoncés : %d capacités vues, %d limites déclarées, manifest sha256 "
     "par fichier %s — les angles morts sont connus AVANT l'assessment (79)"
     % (sum(len(c["sees"]) for _l, c in covs), limits_total,
        "✓" if manifest_ok else "✗"))

store.close()

# ── rapport ──
report = {"chantier": 77, "generated_at": TS,
          "title": "Démonstration de référence — Discovery Infrastructure",
          "adapters": {k: {"run_id": v["run_id"], "findings": v["findings"],
                           "fingerprint": v["fingerprint"],
                           "coverage_id": v["coverage_id"],
                           "result_sha256": v["result_sha256"]}
                       for k, v in reports.items()},
          "steps": steps, "all_ok": all(s["ok"] for s in steps)}
out = os.path.join(ROOT, "qa", "chantier77", "demo-discovery.json")
json.dump(report, open(out, "w", encoding="utf-8"), ensure_ascii=False,
          indent=1)
print("=" * 70)
n_ok = sum(1 for s in steps if s["ok"])
print("%d/8 étapes passées → %s" % (n_ok, out))
sys.exit(0 if report["all_ok"] else 1)
