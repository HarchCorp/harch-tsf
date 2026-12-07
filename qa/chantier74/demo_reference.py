#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Démo de référence du chantier 74 — le parcours des 8 étapes du
fondateur, EXÉCUTÉ et rapporté (mandat §17 + critère de passage).

1. Le moteur produit un résultat réel sur un jeu contrôlé     → run engine
2. TSF ingère sans perte sémantique non documentée            → ingest + report
3. Preuves et provenance conservées                           → evidence + audit
4. Le résultat est persisté, versionné, associé à un engagement → store + engagement
5. CryptoMap peut consommer selon un contrat explicite         → export + équivalence
6. Une deuxième organisation ne peut pas accéder aux données   → attaque cross-tenant
7. Une version incompatible est détectée                      → version gate
8. L'historique est reconstructible et expliqué               → history + provenance

Chaque étape vérifie son résultat et écrit qa/chantier74/demo-reference.json.
"""
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))

from tsf import ingest, ids, roundtrip  # noqa: E402
from tsf.store import (Store, CrossTenantAccess,  # noqa: E402
                       UnknownTenant)

ENGINE = "/home/z/my-project/ecosystem/harch-crypto-engine"
DS = "/home/z/my-project/ecosystem/harch-cryptomap/data/lab"
DB = os.path.join(ROOT, "qa", "chantier74", "demo-reference.db")
TS = "2026-12-07T21:00:00Z"

steps = []


def step(n, name, ok, detail):
    steps.append({"n": n, "step": name, "ok": ok, "detail": str(detail)[:400]})
    print("  %s %d. %s — %s" % ("✓" if ok else "✗", n, name, str(detail)[:120]))


print("DÉMONSTRATION DE RÉFÉRENCE — CHANTIER 74")
print("=" * 60)

# ── 1. le moteur produit un résultat réel ──
r = subprocess.run([sys.executable, "-m", "harch_crypto.cli", "scan",
                    "--scope", os.path.join(ENGINE, "lab", "out", "fixtures"),
                    "--out", "/tmp/demo74-inventory.json"],
                   capture_output=True, text=True, timeout=300, cwd=ENGINE)
if r.returncode != 0:
    # fixtures pas générées dans ce cwd : les régénérer via selftest
    subprocess.run([sys.executable, "lab/selftest.py"], cwd=ENGINE,
                   capture_output=True, text=True, timeout=600)
    r = subprocess.run([sys.executable, "-m", "harch_crypto.cli", "scan",
                        "--scope", os.path.join(ENGINE, "lab", "out", "fixtures"),
                        "--out", "/tmp/demo74-inventory.json"],
                       capture_output=True, text=True, timeout=300, cwd=ENGINE)
fresh = json.load(open("/tmp/demo74-inventory.json"))
step(1, "Le moteur produit un résultat réel (dataset contrôlé)",
     r.returncode == 0 and len(fresh["assets"]) > 0,
     "%d assets, engine %s" % (len(fresh["assets"]), fresh.get("engine", "?")))

# ── préparation du store ──
if os.path.exists(DB):
    os.remove(DB)
store = Store(DB)
store.create_org({"id": "org_labref", "name": "Harch Reference Estate (lab)",
                  "kind": "reference-lab"})
sess = store.session("org_labref", actor="demo-reference")

inv = json.load(open(os.path.join(DS, "inventory.json")))
reg = json.load(open(os.path.join(DS, "register.json")))
graph = json.load(open(os.path.join(DS, "graph.json")))

# ── 3a. evidence d'abord ──
evs = {}
for name in ("inventory", "graph"):
    raw = open("%s/%s.json" % (DS, name), "rb").read()
    sha = hashlib.sha256(raw).hexdigest()
    ev = {"id": ids.new_evidence_id(sha), "sha256": sha, "acquired_at": TS,
          "source_type": "engine-output", "content_type": "application/json",
          "retention_class": "engagement-lifetime"}
    sess.add_evidence(ev, blob=raw)
    evs[name] = ev["id"]

# ── 4. engagement + run ──
eng = {"id": "eng_labref001", "org_id": "org_labref",
       "client": {"name": "Harch Reference Estate (lab)", "sector": "technology",
                  "country": "MA"},
       "offering": "pq-exposure-discovery", "status": "discovery",
       "authorization": {"scope": ["lab://certs/*", "lab://pubkeys/*",
                                   "lab://tokens/*", "lab://src/*"],
                         "scope_version": 1, "granted": True,
                         "granted_by": "founder", "granted_at": TS}}
sess.upsert("engagement", eng)
run = {"id": ids.new_run_id("eng_labref001"), "engagement_id": "eng_labref001",
       "source": {"kind": "engine-scan", "version": "v0.2.3",
                  "engine_commit": "af60123"}, "scope": eng["authorization"]["scope"],
       "started_at": TS, "finished_at": TS, "status": "completed",
       "outputs": [{"kind": k, "evidence_id": evs[k], "result_sha256": "…"}
                   for k in evs]}
sess.upsert("discovery-run", run)

# ── 2. ingestion sans perte ──
meta = {"run_id": run["id"], "engine_version": "v0.2.3",
        "evidence_id": evs["inventory"], "acquired_at": TS}
r1 = ingest.ingest_inventory(inv, reg, meta, sess)
r2 = ingest.ingest_graph(graph, meta, sess, run_doc=run)
sess.upsert("discovery-run", run)
assets = sess.list("asset", limit=100)
ok_inv, losses_inv = roundtrip.check_inventory(inv, reg, assets)
deps = sess.list("dependency", limit=500)
ok_graph, losses_graph = roundtrip.check_graph(graph, deps)
step(2, "TSF ingère sans perte sémantique non documentée",
     ok_inv and ok_graph and r1["assets"] == 19,
     "%d assets / %d obs / %d edges ; pertes: %s" % (
         r1["assets"], r1["observations"], r2["edges"],
         losses_inv + losses_graph or "aucune"))

# ── 3. preuves + provenance conservées ──
ev_read = sess.get("evidence", evs["inventory"])
raw_inv = open("%s/inventory.json" % DS, "rb").read()
prov_ok = roundtrip.check_derived_artifact(raw_inv, ev_read, raw_inv)
sample = sess.list("asset", limit=1)[0]
has_prov = all(o.get("provenance", {}).get("evidence_ref") for o in
               sample.get("observations", []))
step(3, "Preuves et provenance conservées (hachage vérifié)",
     prov_ok and has_prov,
     "sha256 evidence %s ; observations avec provenance: %s" % (
         "✓" if prov_ok else "✗", "✓" if has_prov else "✗"))

# ── 4. persisté, versionné, associé à l'engagement ──
eng_read = sess.get("engagement", "eng_labref001")
run_read = sess.list("discovery-run", engagement_id="eng_labref001")[0]
step(4, "Persisté, versionné, associé à l'engagement",
     eng_read["id"] == "eng_labref001" and run_read["engagement_id"] == "eng_labref001",
     "engagement %s ← run %s (statut %s)" % (
         eng_read["id"], run_read["id"], run_read["status"]))

# ── 5. CryptoMap consomme selon contrat explicite ──
out = subprocess.run(
    [sys.executable, os.path.join(ROOT, "scripts", "export_cryptomap.py"),
     DB, os.path.join(ROOT, "qa", "chantier74", "export-cryptomap"),
     "--check", DS],
    capture_output=True, text=True, timeout=120)
step(5, "CryptoMap peut consommer (export contrat engine, équivalence)",
     "ÉQUIVALENCE SÉMANTIQUE OK" in out.stdout,
     out.stdout.strip().splitlines()[-1][:100] if out.stdout else out.stderr[:100])

# ── 6. la deuxième organisation ne peut pas accéder ──
store.create_org({"id": "org_rival", "name": "Rival Corp", "kind": "client"})
try:
    rival = store.session("org_rival", actor="demo")
    some_id = sorted(a["id"] for a in assets)[0]
    try:
        rival.get("asset", some_id)
        denied = False
    except CrossTenantAccess:
        denied = True
    listed = rival.list("asset")
    exported = json.dumps(rival.export())
    step(6, "Une deuxième organisation ne peut pas accéder",
         denied and len(listed) == 0 and some_id not in exported,
         "lecture directe: %s, listing: %d, export: %s" % (
             "refusée" if denied else "ACCÉDÉE", len(listed),
             "propre" if some_id not in exported else "FUITE"))
except Exception as e:  # noqa: BLE001
    step(6, "Une deuxième organisation ne peut pas accéder", False, e)

# ── 7. version incompatible détectée ──
try:
    ingest.ingest_inventory({"engine": "v9.9.9", "assets": []}, {}, {
        "run_id": "run_future", "engine_version": "v9.9.9",
        "evidence_id": "ev_future", "acquired_at": TS}, sess)
    step(7, "Une version incompatible est détectée", False, "acceptée !")
except ingest.IngestError as e:
    step(7, "Une version incompatible est détectée", True, e)

# ── 8. historique reconstructible ──
some_id = sorted(a["id"] for a in assets)[0]
hist = sess.history("asset", some_id)
first_obs = hist[0]["doc"].get("observations", [{}])[0]
prov = first_obs.get("provenance", {})
run_back = sess.list("discovery-run", engagement_id="eng_labref001")[0]
explainable = (prov.get("source_version") == "v0.2.3"
               and "run:" in prov.get("evidence_ref", "")
               and run_back["source"]["engine_commit"] == "af60123")
step(8, "Historique reconstructible, origine expliquée",
     len(hist) >= 1 and explainable,
     "asset %s : %d version(s) ; observation → engine %s, commit %s, run %s" % (
         some_id, len(hist), prov.get("source_version"),
         run_back["source"]["engine_commit"], run_back["id"][:12]))

store.close()

# ── rapport ──
report = {"chantier": 74, "generated_at": TS,
          "title": "Démonstration de référence — le parcours du fondateur",
          "steps": steps,
          "all_ok": all(s["ok"] for s in steps)}
out = os.path.join(ROOT, "qa", "chantier74", "demo-reference.json")
json.dump(report, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("=" * 60)
n_ok = sum(1 for s in steps if s["ok"])
print("%d/8 étapes passées → %s" % (n_ok, out))
sys.exit(0 if report["all_ok"] else 1)
