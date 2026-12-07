#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pipeline de référence du chantier 74 — construit la base TSF de
référence (qa/chantier74/reference.db) depuis le dataset engine v0.2.3.

Étapes : org → evidence (5 artefacts hachés) → engagement v1.1 →
discovery run (fingerprint) → ingestion inventory+register+graph →
export CryptoMap + équivalence.

Rejouable : même inputs + même version = même résultat (reproductibilité
du run, ADR-T004 §reproducibility).
"""
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "src"))

from tsf import ingest, ids  # noqa: E402
from tsf.store import Store  # noqa: E402

DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                  "qa", "chantier74", "reference.db")  # <repo>/qa/chantier74/
DS = "/home/z/my-project/ecosystem/harch-cryptomap/data/lab"
TS = "2026-12-07T20:30:00Z"


def build():
    if os.path.exists(DB):
        os.remove(DB)
    store = Store(DB)
    store.create_org({"id": "org_labref",
                      "name": "Harch Reference Estate (lab)",
                      "kind": "reference-lab"})
    sess = store.session("org_labref", actor="reference-pipeline")

    evs = {}
    for name in ("inventory", "register", "graph", "report", "cbom"):
        raw = open("%s/%s.json" % (DS, name), "rb").read()
        sha = hashlib.sha256(raw).hexdigest()
        ev = {"id": ids.new_evidence_id(sha), "sha256": sha,
              "acquired_at": TS, "source_type": "engine-output",
              "content_type": "application/json", "size_bytes": len(raw),
              "description": "engine v0.2.3 %s.json — reference run 002" % name,
              "retention_class": "engagement-lifetime"}
        sess.add_evidence(ev, blob=raw)
        evs[name] = ev["id"]

    eng = {"id": "eng_labref001", "org_id": "org_labref",
           "client": {"name": "Harch Reference Estate (lab)",
                      "sector": "technology", "country": "MA"},
           "offering": "pq-exposure-discovery", "status": "discovery",
           "authorization": {
               "scope": ["lab://certs/*", "lab://pubkeys/*",
                         "lab://tokens/*", "lab://src/*"],
               "scope_version": 1, "granted": True, "granted_by": "founder",
               "granted_at": TS},
           "operators": [{"name": "Reference Pipeline",
                          "role": "delivery-lead"}],
           "environments": [{"name": "reference-estate", "kind": "lab"}]}
    sess.upsert("engagement", eng)

    fp = ingest.fingerprint_inputs(
        [(n, open("%s/%s.json" % (DS, n), "rb").read())
         for n in ("inventory", "register", "graph")])
    run = {"id": ids.new_run_id("eng_labref001"),
           "engagement_id": "eng_labref001",
           "source": {"kind": "engine-scan", "version": "v0.2.3",
                      "fingerprint": fp, "engine_commit": "af60123"},
           "scope": eng["authorization"]["scope"],
           "config": {"collectors": ["certfile", "ssh", "jose", "source"]},
           "started_at": TS, "finished_at": TS, "status": "completed",
           "outputs": [{"kind": k, "evidence_id": evs[k],
                        "result_sha256": hashlib.sha256(
                            open("%s/%s.json" % (DS, k), "rb").read()
                        ).hexdigest()}
                       for k in ("inventory", "graph")]}
    sess.upsert("discovery-run", run)

    meta = {"run_id": run["id"], "engine_version": "v0.2.3",
            "evidence_id": evs["inventory"], "acquired_at": TS}
    inv = json.load(open("%s/inventory.json" % DS))
    reg = json.load(open("%s/register.json" % DS))
    graph = json.load(open("%s/graph.json" % DS))
    r1 = ingest.ingest_inventory(inv, reg, meta, sess)
    # the run record carries the engine-derived chains (transport, not
    # reinterpretation) — upsert AFTER ingestion so the doc includes them
    r2 = ingest.ingest_graph(graph, meta, sess, run_doc=run)
    sess.upsert("discovery-run", run)
    store.close()
    return {"run_id": run["id"], "assets": r1["assets"],
            "observations": r1["observations"], "edges": r2["edges"],
            "nodes": r2["nodes"], "chains": r2.get("chains", 0),
            "unsupported": len(r1["unsupported"]),
            "fingerprint": fp}


if __name__ == "__main__":
    print(json.dumps(build(), indent=1))
