#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Export dataset CryptoMap depuis TSF — chantier 74 (P8).

Démontre le chemin aval : TSF (source canonique après ingestion du run
de référence) → fichiers dataset consommables par harch-cryptomap
(inventory.json / register.json / graph.json au format engine gelé).

L'équivalence est SÉMANTIQUE et vérifiée : les fichiers exportés sont
comparés au dataset engine d'origine (les 19 actifs, 10 chaînes, 43
arêtes). L'export prouve que CryptoMap peut demain consommer TSF sans
réinterpréter les règles métier : les formats gelés engine sont la
langue commune (ADR-T001), TSF les reconstruit fidèlement depuis ses
documents internes.

Usage :
    python3 scripts/export_cryptomap.py <db.sqlite> <outdir>
    python3 scripts/export_cryptomap.py --check <db.sqlite> <outdir> <engine_dataset_dir>
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "src"))

from tsf import ingest  # noqa: E402
from tsf.store import Store  # noqa: E402


def export_dataset(db_path, outdir, org_id="org_labref"):
    store = Store(db_path)
    sess = store.session(org_id)
    assets_tsf = sess.list("asset", limit=1000)
    deps_tsf = sess.list("dependency", limit=2000)

    # ── inventory.json (format engine gelé) ──
    assets = []
    for t in assets_tsf:
        # graph nodes are NOT inventory assets (they live in graph.json)
        if t.get("location", "").startswith("graph-node://"):
            continue
        a = {"kind": t["kind"], "location": t["location"]}
        for o in t.get("observations", []):
            if o["predicate"] == "uses-algorithm":
                a["algorithm"] = o["value"]
            elif o["predicate"] == "has-key-size":
                a["key_size"] = o["value"]
            elif o["predicate"] == "has-curve":
                a["curve"] = o["value"]
            elif o["predicate"] == "matches-key":
                a["spki_sha256"] = o["value"]
            elif o["predicate"] == "declared-by":
                a["source"] = o["value"]
        if "spki_sha256" in t:
            a["spki_sha256"] = t["spki_sha256"]
        a.setdefault("source", "certfile")
        assets.append(a)
    inventory = {"engine": "harch-crypto-engine/0.2.3",
                 "scope": ["lab://"],
                 "assets": assets}

    # ── register.json (contexte métier) ──
    register = {}
    for t in assets_tsf:
        loc = t["location"]
        entry = {}
        if "business_criticality" in t:
            entry["sensitivity"] = t["business_criticality"]
        if "confidentiality_horizon" in t:
            entry["horizon"] = t["confidentiality_horizon"]
        for o in t.get("observations", []):
            if o["predicate"] == "protects":
                entry["protects"] = o["value"]
        if entry:
            register[loc] = entry

    # ── graph.json (contrat gelé 1.0 : nodes+edges ; chains préservées
    #    côté evidence — chantier 76 les modélisera) ──
    edges = [{"from": d["from"], "to": d["to"], "type": d["type"],
              "evidence": d["provenance"].get("method", "inventory")}
             for d in deps_tsf]
    # nodes reconstruits depuis les assets graph-node:// (ingest chantier 74)
    nodes = []
    for t in assets_tsf:
        loc = t.get("location", "")
        if not loc.startswith("graph-node://"):
            continue
        node = {"id": t["id"], "type": t["kind"]}
        for o in t.get("observations", []):
            if o["predicate"] == "declared-by":
                node["label"] = o["value"]
            elif o["predicate"] == "uses-algorithm":
                node["family"] = o["value"]
            elif o["predicate"] == "quantum-vulnerable":
                node["quantum_vulnerable"] = o["value"]
        if "key_size" in t:
            node["key_size"] = t["key_size"]
        nodes.append(node)
    # chains: transported verbatim on the run record (no re-derivation)
    chains = []
    for r in sess.list("discovery-run", limit=10):
        chains = r.get("derived", {}).get("chains", [])
        if chains:
            break
    graph = {"schema": "harch-crypto-dependency-graph/1.0",
             "engine": "harch-crypto-engine/0.2.3",
             "generated_at": deps_tsf[0].get(
                 "provenance", {}).get("captured_at", "") if deps_tsf else "",
             "nodes": nodes, "edges": edges, "chains": chains}

    os.makedirs(outdir, exist_ok=True)
    json.dump(inventory, open(os.path.join(outdir, "inventory.json"), "w"),
              indent=1, ensure_ascii=False)
    json.dump(register, open(os.path.join(outdir, "register.json"), "w"),
              indent=1, ensure_ascii=False)
    json.dump(graph, open(os.path.join(outdir, "graph.json"), "w"),
              indent=1, ensure_ascii=False)
    store.close()
    return {"assets": len(assets), "register": len(register),
            "edges": len(edges)}


def check_equivalence(outdir, engine_dir):
    """Compare l'export TSF au dataset engine d'origine."""
    problems = []
    inv_t = json.load(open(os.path.join(outdir, "inventory.json")))
    inv_e = json.load(open(os.path.join(engine_dir, "inventory.json")))
    if len(inv_t["assets"]) != len(inv_e["assets"]):
        problems.append("assets: %d exportés vs %d engine"
                        % (len(inv_t["assets"]), len(inv_e["assets"])))

    def norm(a):
        return (a.get("kind"), a.get("location"), a.get("algorithm"),
                a.get("key_size"), a.get("curve"), a.get("spki_sha256"))
    have = {norm(a) for a in inv_t["assets"]}
    for a in inv_e["assets"]:
        if norm(a) not in have:
            problems.append("asset engine manquant dans l'export : %s"
                            % a.get("location"))
    reg_t = json.load(open(os.path.join(outdir, "register.json")))
    reg_e = json.load(open(os.path.join(engine_dir, "register.json")))
    for loc, entry in reg_e.items():
        got = reg_t.get(loc, {})
        for k in ("sensitivity", "horizon"):
            if k in entry and got.get(k) != entry[k]:
                problems.append("register %s: %s %r → %r"
                                % (loc, k, entry[k], got.get(k)))
    g_t = json.load(open(os.path.join(outdir, "graph.json")))
    g_e = json.load(open(os.path.join(engine_dir, "graph.json")))
    e_t = {(e["from"], e["to"], e["type"]) for e in g_t["edges"]}
    for e in g_e["edges"]:
        if (e["from"], e["to"], e["type"]) not in e_t:
            problems.append("edge manquante : %s" % e)
    n_t = {n["id"]: n for n in g_t["nodes"]}
    for n in g_e["nodes"]:
        got = n_t.get(n["id"])
        if got is None:
            problems.append("node manquant : %s" % n["id"])
        elif got.get("type") != n.get("type"):
            problems.append("node %s : type %r → %r"
                            % (n["id"], n.get("type"), got.get("type")))
    if len(g_t["chains"]) != len(g_e["chains"]):
        problems.append("chains: %d exportées vs %d engine"
                        % (len(g_t["chains"]), len(g_e["chains"])))
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("db")
    ap.add_argument("outdir")
    ap.add_argument("--check", metavar="ENGINE_DIR", default=None)
    args = ap.parse_args()
    counts = export_dataset(args.db, args.outdir)
    print("export: %s" % counts)
    if args.check:
        problems = check_equivalence(args.outdir, args.check)
        if problems:
            print("ÉQUIVALENCE EN ÉCHEC (%d):" % len(problems))
            for p in problems[:10]:
                print("  ✗ " + p)
            return 1
        print("ÉQUIVALENCE SÉMANTIQUE OK — export TSF ≡ dataset engine")
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
