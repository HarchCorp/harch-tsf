#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Démo de référence du chantier 78 — Cryptographic Intelligence & CBOM.

Le parcours du fondateur, EXÉCUTÉ et rapporté (mandat du 78 : le CBOM
n'est pas une exportation JSON d'algorithmes détectés — identité et
type, algorithme et fonction réelle, source et preuves, relations avec
états, confiance et statut de validation, version de découverte, angles
morts hérités).

1. L'état de découverte est construit dans le périmètre autorisé → engine + 4 adaptateurs
2. La normalisation est versionnée : noms canoniques + familles, unmapped comptés
3. Les relations portent leurs états : confirmées (preuve au dos), inférées (base) — jamais confondues
4. Le CBOM se construit et valide : identités, fonctions, sources, preuves
5. Les angles morts sont hérités des énoncés de couverture des runs consommés
6. Les portes de qualité refusent un CBOM malhonnête (3 refus exécutés)
7. Export → ré-ingestion : les preuves restent immuables (axe #4 du fondateur)
8. Une organisation rivale ne voit rien des CBOM             → isolation tenant

Chaque étape vérifie son résultat et écrit qa/chantier78/demo-cbom.json.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, ROOT)

from tsf import cbom, discovery, ids, ingest  # noqa: E402
from tsf.adapters import (SourceCodeAdapter, TLSConfigAdapter,  # noqa: E402
                          SSHConfigAdapter, LockfileAdapter)
from tsf.store import Store, CrossTenantAccess  # noqa: E402

FIX77 = os.path.join(ROOT, "qa", "chantier77", "fixtures")
FIX78 = os.path.join(ROOT, "qa", "chantier78", "fixtures")
DS = "/home/z/my-project/ecosystem/harch-cryptomap/data/lab"
DB = os.path.join(ROOT, "qa", "chantier78", "demo-cbom.db")
TS = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
ENGINE_COMMIT = "f14563d"   # harch-tsf HEAD at chantier 78 opening

steps = []


def step(n, name, ok, detail):
    steps.append({"n": n, "step": name, "ok": ok, "detail": str(detail)[:400]})
    print("  %s %d. %s — %s" % ("✓" if ok else "✗", n, name,
                                 str(detail)[:110]))


print("DÉMONSTRATION DE RÉFÉRENCE — CHANTIER 78 : INTELLIGENCE & CBOM")
print("=" * 72)

# ── 1. l'état de découverte est construit dans le périmètre autorisé ──
if os.path.exists(DB):
    os.remove(DB)
store = Store(DB)
store.create_org({"id": "org_labref", "name": "Harch Reference Estate (lab)",
                  "kind": "reference-lab"})
sess = store.session("org_labref", actor="demo-78")
eng = {"id": "eng_cbom78", "org_id": "org_labref",
       "client": {"name": "Harch Reference Estate (lab)",
                  "sector": "technology", "country": "MA"},
       "offering": "pq-exposure-discovery", "status": "discovery",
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
erun_id = ids.new_run_id("eng_cbom78")
discovery.record_run(sess, {"id": erun_id, "engagement_id": "eng_cbom78",
                            "source": {"kind": "engine-scan",
                                       "version": "v0.2.3",
                                       "engine_commit": "af60123"},
                            "scope": eng["authorization"]["scope"],
                            "started_at": TS, "finished_at": TS,
                            "status": "completed",
                            "outputs": [
                                {"kind": "inventory", "evidence_id": "ev_d78_inv",
                                 "result_sha256": "0" * 64},
                                {"kind": "graph", "evidence_id": "ev_d78_graph",
                                 "result_sha256": "0" * 64}]})
r_inv = ingest.ingest_inventory(inv, reg, {"run_id": erun_id,
                                          "engine_version": "v0.2.3",
                                          "evidence_id": "ev_d78_inv",
                                          "acquired_at": TS}, sess)
r_gr = ingest.ingest_graph(graph, {"run_id": erun_id,
                                   "engine_version": "v0.2.3",
                                   "evidence_id": "ev_d78_graph",
                                   "acquired_at": TS}, sess)
ADAPTERS = [
    (SourceCodeAdapter(), [os.path.join(FIX77, "src", "app.py"),
                           os.path.join(FIX77, "src", "auth_service.js"),
                           os.path.join(FIX78, "src", "tricky.py"),
                           os.path.join(FIX78, "src", "tricky.js")]),
    (TLSConfigAdapter(), [os.path.join(FIX77, "config", "nginx-tls.conf")]),
    (SSHConfigAdapter(), [os.path.join(FIX77, "config", "sshd_config")]),
    (LockfileAdapter(), [os.path.join(FIX77, "manifests", "requirements.txt"),
                         os.path.join(FIX77, "manifests",
                                      "package-lock.json")]),
]
areports = [discovery.submit_adapter_run(a, p, sess, "eng_cbom78",
                                         acquired_at=TS,
                                         engine_commit=ENGINE_COMMIT)
            for a, p in ADAPTERS]
ok1 = (r_inv["assets"] == 19 and r_gr["edges"] == 43
       and all(r["findings"] > 0 for r in areports)
       and all(sess.get("discovery-run", r["run_id"])["coverage"]
               for r in areports))
step(1, "L'état de découverte est construit dans le périmètre autorisé",
     ok1, "engine v0.2.3 : %d actifs + %d arêtes ; 4 adaptateurs : %s"
     % (r_inv["assets"], r_gr["edges"],
        ", ".join("%d trouvailles" % r["findings"] for r in areports)))

# ── 2. la normalisation est versionnée ──
probes = ["rsaencryption", "id-ecpublickey", "ssh-rsa", "ml-kem",
          "rsa-sha2 (jwt rs256)", "hmac-sha2 (jwt hs256)", "3des",
          "unmapped-probe-42"]
mapped = [cbom.normalize_algorithm(p) for p in probes]
ok2 = (mapped[0][0] == "RSA" and mapped[1][0] == "EC"
       and mapped[2][0] == "RSA" and mapped[3] == ("ML-KEM", "kem", True)
       and mapped[4][0] == "RS256" and mapped[5][0] == "HS256"
       and mapped[6][0] == "3DES"
       and mapped[7][0] == "unmapped-probe-42"
       and mapped[7][1] == "unclassified" and mapped[7][2] is False)
step(2, "Normalisation versionnée : canonique + famille ; unmapped verbatim",
     ok2, "rsaEncryption→RSA/asym, id-ecPublicKey→EC, ml-kem→ML-KEM/kem, "
          "jwt rs256→RS256/signature ; «unmapped-probe-42» reste verbatim "
          "(famille unclassified, compté — jamais réécrit)")

# ── 3. les relations portent leurs états ──
doc = cbom.build_cbom(sess, "eng_cbom78", generated_at=TS)
q = doc["quality"]["counts"]
confirmed = [r for r in doc["relations"] if r["state"] == "confirmed"]
inferred = [r for r in doc["relations"] if r["state"] == "inferred"]
ok3 = (len(confirmed) == 43 and len(inferred) == 1
       and all("run:%s" % erun_id in r["provenance"]["evidence_ref"]
               for r in confirmed[:43])
       and all(r.get("basis") and
               r["provenance"]["source_type"] == "cbom-derivation"
               for r in inferred)
       and all(r["type"] != "migrates-to" for r in doc["relations"]))
step(3, "Les relations portent leurs états : confirmées=preuve, inférées=base",
     ok3, "%d confirmées (arêtes engine, evidence_ref vers le run) ; "
          "%d inférée (jointure import↔manifeste, base : «%s…», confiance "
          "%.2f) ; zéro migrates-to (l'étage migration n'existe pas)"
     % (len(confirmed), len(inferred), inferred[0]["basis"][:60],
        inferred[0]["provenance"]["confidence"]))

# ── 4. le CBOM se construit et valide ──
sample = next(e for e in doc["assets"]
              if e["kind"] == "source-reference"
              and "source-code-analysis" in e["provenance"]["source_types"]
              and e["validation"]["states"])
ok4 = (q["assets"] == 87 and q["relations"] == 44
       and sample["algorithm"] and sample["family"]
       and sample["functions"] and sample["functions"][0]["basis"]
       and sample["validation"]["states"] == ["inferred"]
       and sample["validation"]["confidence_min"] is not None
       and all(s["version"] for s in doc["sources"])
       and all(c["ok"] for c in doc["quality"]["checks"]))
step(4, "Le CBOM se construit et valide (contrat cbom-1.0.0, 9 portes)",
     ok4, "%d actifs, %d relations, %d fonctions projetées d'observations "
          "réelles ; exemple : %s = %s/%s, états %s, confiance %s…%s, "
          "run source %s"
     % (q["assets"], q["relations"], q["functions"],
        sample["id"], sample["algorithm"], sample["family"],
        sample["validation"]["states"], sample["validation"]["confidence_min"],
        sample["validation"]["confidence_max"],
        sample["provenance"]["source_runs"][0]))

# ── 5. les angles morts sont hérités ──
origins = {b["origin"] for b in doc["blind_spots"]}
ok5 = (q["blind_spots"] >= 25
       and {"adapter-source-code", "adapter-tls-config",
            "adapter-ssh-config", "adapter-lockfiles",
            cbom.BUILDER_VERSION} <= origins
       and q["dangling_references"] == 4
       and q["skipped_files"] >= 0)
step(5, "Les angles morts sont hérités des énoncés de couverture des runs",
     ok5, "%d angles morts, origines : %s ; %d références déclarées non "
          "résolues (certificat/clé nginx, HostKey sshd) — déclarées "
          "dangling, jamais muettes"
     % (q["blind_spots"], ", ".join(sorted(origins)),
        q["dangling_references"]))

# ── 6. les portes de qualité refusent un CBOM malhonnête ──
def refuse(label, fn):
    try:
        fn()
        return label, "ACCEPTÉ ! (le refus a FAILLI)"
    except (cbom.CBOMError, discovery.DiscoveryError) as e:
        return label, str(e)


refusals = []
bad1 = json.loads(json.dumps(doc))
bad1["assets"].append({"id": "asset:invented0001", "kind": "library",
                       "environment": "lab", "functions": [],
                       "validation": {"observations": 0},
                       "provenance": {"source_types": ["file-scan"],
                                      "source_runs": [], "evidence_refs": []}})
refusals.append(refuse("identité inventée",
                       lambda: cbom.record_cbom(sess, bad1)))
bad2 = json.loads(json.dumps(doc))
rel = next(r for r in bad2["relations"]
           if r["provenance"]["source_type"] == "cbom-derivation")
rel["state"] = "confirmed"
rel["provenance"]["evidence_ref"] = "run:fabricated/evidence:ev_fab"
refusals.append(refuse("inférée→confirmée (preuve fabriquée)",
                       lambda: cbom.record_cbom(sess, bad2)))
bad3 = json.loads(json.dumps(doc))
bad3["blind_spots"] = []
refusals.append(refuse("angles morts supprimés",
                       lambda: cbom.record_cbom(sess, bad3)))
ok6 = all("REFUSED" in detail or "violates" in detail
          for _l, detail in refusals)
step(6, "Les portes de qualité refusent un CBOM malhonnête (3 refus)",
     ok6, " ; ".join("%s → %s" % (label, detail[:52])
                     for label, detail in refusals))

# ── 7. export → ré-ingestion : preuves immuables ──
rep = cbom.record_cbom(sess, doc)
blob = cbom.export_cbom(doc)
okv, doc2, sha, problems = cbom.verify_exported(blob)
store.create_org({"id": "org_archive", "name": "Archive Corp",
                  "kind": "client"})
arch = store.session("org_archive", actor="demo-78")
rep2 = cbom.reingest_cbom(arch, blob)
ok7 = (okv and not problems and rep["sha256"] == rep2["sha256"]
       and rep["evidence_id"] == rep2["evidence_id"]
       and arch.get("cbom", doc["id"]) == doc)
step(7, "Export → ré-ingestion : les preuves restent immuables (axe #4)",
     ok7, "sha256 %s… identique, preuve content-addressed %s identique "
          "dans le second tenant, document revalidé verbatim (%d octets)"
     % (sha[:12], rep["evidence_id"], len(blob)))

# ── 8. l'organisation rivale ne voit rien ──
store.create_org({"id": "org_rival", "name": "Rival Corp", "kind": "client"})
rival = store.session("org_rival", actor="demo-78")
try:
    rival.get("cbom", doc["id"])
    denied = False
except CrossTenantAccess:
    denied = True
ok8 = (rival.list("cbom") == [] and denied
       and doc["id"] not in json.dumps(rival.export()))
step(8, "Une organisation rivale ne voit rien des CBOM",
     ok8, "cbom listés : 0 ; lecture directe : %s ; export : absent"
     % ("refusée" if denied else "ACCÉDÉE"))

store.close()

# ── rapport ──
report = {"chantier": 78, "generated_at": TS,
          "title": "Démonstration de référence — Cryptographic Intelligence "
                   "& CBOM",
          "cbom": {"id": doc["id"], "assets": q["assets"],
                   "relations": q["relations"],
                   "relations_by_state": q["relations_by_state"],
                   "functions": q["functions"], "blind_spots": q["blind_spots"],
                   "dangling_references": q["dangling_references"],
                   "unmapped_algorithms": q["unmapped_algorithms"],
                   "evidence_id": rep["evidence_id"], "sha256": rep["sha256"],
                   "bytes": len(blob)},
          "steps": steps, "all_ok": all(s["ok"] for s in steps)}
out = os.path.join(ROOT, "qa", "chantier78", "demo-cbom.json")
json.dump(report, open(out, "w", encoding="utf-8"), ensure_ascii=False,
          indent=1)
print("=" * 72)
n_ok = sum(1 for s in steps if s["ok"])
print("%d/8 étapes passées → %s" % (n_ok, out))
sys.exit(0 if report["all_ok"] else 1)
