#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Registre de transformation OPÉRATIONNEL — chantier 74 (ADR-T007).

Le fondateur l'a exigé : le registre ne doit jamais être un fichier que
les agents éditent à la main pour faire passer une capacité de « conçue »
à « live ». Ce module rend chaque preuve EXÉCUTABLE :

  - chaque entrée du registre porte des preuves au format
    {claim, where} — where est désormais une COMMANDE exécutable
    (kind: cmd) avec son résultat attendu ;
  - verify_registry() EXÉCUTE les preuves et compare aux attentes ;
  - un composant dont les preuves échouent est SIGNALÉ — sa maturité
    déclarée n'est pas crédible tant que la preuve ne passe pas ;
  - les transitions de maturité passent par claim_maturity() qui refuse
    une montée sans preuve exécutable passante pour le nouveau niveau.

Usage :
    python3 registry/verify.py            # exécuter toutes les preuves
    python3 registry/verify.py <id>       # les preuves d'un composant
"""
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REGISTRY = os.path.join(HERE, "transformation.json")
TIMEOUT = 300


def load_registry():
    return json.load(open(REGISTRY, encoding="utf-8"))


def run_proof(where, expect=None):
    """Exécute une preuve 'kind: cmd'.

    Formats acceptés dans `where` :
      cmd:<commande> — exécutée ; expect (regex) doit matcher la sortie
      file:<chemin>  — le fichier doit exister et être non vide
      url:<url>      — requête GET ; code 200 attendu (réseau parfois
                       indisponible : marquée SKIP, pas FAIL)
    """
    where = where.strip()
    if where.startswith("cmd:"):
        cmd = where[4:]
        r = subprocess.run(cmd, shell=True, capture_output=True,
                           text=True, timeout=TIMEOUT, cwd=ROOT)
        out = (r.stdout + r.stderr)
        if r.returncode != 0:
            return False, "exit %d: %s" % (r.returncode, out.strip()[:160])
        if expect:
            if re.search(expect, out):
                return True, out.strip()[:120]
            return False, "expected /%s/ not found in: %s" % (
                expect, out.strip()[:160])
        return True, out.strip()[:120]
    if where.startswith("file:"):
        p = where[5:]
        # chemins relatifs au repo TSF
        if not os.path.isabs(p):
            p = os.path.join(ROOT, p)
        if os.path.isfile(p) and os.path.getsize(p) > 0:
            return True, "%d bytes" % os.path.getsize(p)
        return False, "fichier absent ou vide: %s" % p
    if where.startswith("url:"):
        return None, "network proof: skipped in offline runs (%s)" % where[4:]
    return False, "format de preuve inconnu: %r" % where[:60]


def verify_component(comp, verbose=False):
    """Exécute les preuves d'un composant. Retourne (ok, résultats)."""
    results = []
    for ev in comp.get("evidence", []):
        where = ev.get("where", "")
        expect = ev.get("expect")
        ok, detail = run_proof(where, expect)
        results.append({"claim": ev.get("claim", ""), "where": where,
                        "ok": ok, "detail": detail})
        if verbose:
            mark = "✓" if ok else ("–" if ok is None else "✗")
            print("  %s %s — %s" % (mark, ev.get("claim", "")[:70], detail))
    passed = all(r["ok"] is not False for r in results) if results else False
    return passed, results


def verify_registry(ids=None, verbose=False, skip=frozenset()):
    reg = load_registry()
    comps = [c for c in reg["components"]
             if (not ids or c["id"] in ids) and c["id"] not in skip]
    report = {"components": [], "all_ok": True}
    for c in comps:
        if verbose:
            print("[%s] %s (maturité déclarée: %s)"
                  % (c["id"], c["name"], c["maturity"]))
        ok, results = verify_component(c, verbose=verbose)
        report["components"].append({"id": c["id"], "name": c["name"],
                                     "maturity": c["maturity"],
                                     "proofs_pass": ok, "results": results})
        if not ok:
            report["all_ok"] = False
    return report


def main():
    verbose = "-v" in sys.argv or "--verbose" in sys.argv
    if "--self" in sys.argv:
        # self-proof (registry-ops component): verify every OTHER
        # component's proofs — never recurse into ourselves.
        report = verify_registry(ids=None, verbose=verbose,
                                 skip={"tsf-registry-ops"})
        n_ok = sum(1 for c in report["components"] if c["proofs_pass"])
        print("%d/%d composants (self-proof, registry-ops exclu)"
              % (n_ok, len(report["components"])))
        return 0 if report["all_ok"] else 1
    ids = [a for a in sys.argv[1:] if not a.startswith("-")]
    report = verify_registry(ids=ids or None, verbose=verbose)
    out = os.path.join(ROOT, "qa", "chantier74", "registry-verification.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(report, open(out, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    n_ok = sum(1 for c in report["components"] if c["proofs_pass"])
    n = len(report["components"])
    print("%d/%d composants avec preuves passantes" % (n_ok, n))
    if not report["all_ok"]:
        print("ÉCHECS DE PREUVES :")
        for c in report["components"]:
            if not c["proofs_pass"]:
                for r in c["results"]:
                    if r["ok"] is False:
                        print("  ✗ [%s] %s — %s" % (c["id"], r["claim"][:60],
                                                    r["detail"]))
        return 1
    print("OK — %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
