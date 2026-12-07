#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sync KB canonique — chantier 74 (ADR-T006).

Architecture de la base de connaissance du scanner public :

  1. SOURCE CANONIQUE : la KB du moteur
     (harch-crypto-engine/harch_crypto/risk.py) — générée verbatim dans
     api/scan.py, jamais éditée à la main côté site.

  2. EXTENSIONS DÉCLARÉES : le scanner public classifie des noms de
     suites TLS que le moteur ne voit jamais (TLS_AES_128_GCM_SHA256,
     sha384withrsaencryption…). Ces entrées vivent ICI, dans
     TLS_KB_EXTENSIONS, explicitement déclarées et justifiées — jamais
     mélangées silencieusement à la KB moteur.

Le bloc KB de api/scan.py est GÉNÉRÉ par --apply et porte l'en-tête de
provenance (SHA du fichier moteur). --check valide les trois invariants :
  (a) toute entrée moteur présente côté site, identique ;
  (b) aucune entrée site-only hors extension déclarée ;
  (c) aucune extension ne masque une entrée moteur.

Usage :
    python3 scripts/sync_kb.py --check   # détection de dérive (CI)
    python3 scripts/sync_kb.py --apply   # régénérer le bloc KB du site
"""
import argparse
import hashlib
import re
import sys

ENGINE_RISK = ("/home/z/my-project/ecosystem/harch-crypto-engine/"
               "harch_crypto/risk.py")
SITE_SCAN = "/home/z/my-project/harch-security/api/scan.py"

KB_RE = re.compile(r"(?ms)^KB = \{\n(.*?)^\}")
ENTRY_RE = re.compile(r'^\s*"([^"]+)":\s*dict\((.*?)\)\s*,?\s*$', re.M)

# Extensions scanner-local : suites TLS et variantes de signature que le
# moteur ne classifie pas (il ne parse pas de handshakes TLS). Chaque
# entrée est justifiée ici — c'est le registre des écarts VISIBLE.
TLS_KB_EXTENSIONS = {
    # noms de suites TLS v1.3 (normalisés par le scanner)
    "tlsaes128gcmsha256":   dict(family="aes-gcm", qv=False, min_ok=128, nist="ok"),
    "tlsaes256gcmsha384":   dict(family="aes-gcm", qv=False, min_ok=256, nist="ok"),
    # variantes de signature SHA-384/512 (le moteur voit sha256*)
    "ecdsa-with-sha384":    dict(family="ec",  qv=True, min_ok=384, nist="deprecated_2030"),
    "ecdsa-with-sha512":    dict(family="ec",  qv=True, min_ok=512, nist="deprecated_2030"),
    "sha384withrsaencryption": dict(family="rsa", qv=True, min_ok=3072, nist="deprecated_2030"),
    "sha512withrsaencryption": dict(family="rsa", qv=True, min_ok=3072, nist="deprecated_2030"),
    # faute de frappe historique vue dans des certificats réels
    "id-eccPublicKey":      dict(family="ec",  qv=True, min_ok=256, nist="deprecated_2030"),
}


def _parse_kb(path):
    src = open(path, encoding="utf-8").read()
    m = KB_RE.search(src)
    if not m:
        raise SystemExit("KB introuvable dans %s" % path)
    kb = {}
    for key, body in ENTRY_RE.findall(m.group(1)):
        kb[key] = eval("dict(%s)" % body,
                       {"__builtins__": {}, "dict": dict}, {})
    if not kb:
        raise SystemExit("KB vide dans %s — parser cassé ?" % path)
    return kb, hashlib.sha256(src.encode()).hexdigest()[:12]


def load_engine_kb():
    return _parse_kb(ENGINE_RISK)


def load_site_kb():
    return _parse_kb(SITE_SCAN)


def render_kb_block(eng_kb, ext_kb, engine_sha):
    lines = [
        "# ── Knowledge base (GENERATED — DO NOT EDIT BY HAND) ──────────────",
        "# Canonical source : harch-crypto-engine/harch_crypto/risk.py",
        "# Engine source sha256[:12] : %s" % engine_sha,
        "# + scanner-local TLS extensions, declared & justified in",
        "#   harch-tsf/scripts/sync_kb.py (TLS_KB_EXTENSIONS)",
        "# Regenerate : harch-tsf/scripts/sync_kb.py --apply",
        "# Drift check : harch-tsf/scripts/sync_kb.py --check (CI-enforced)",
        "KB = {",
    ]
    for key, props in eng_kb.items():
        body = ", ".join("%s=%r" % (k, v) for k, v in props.items())
        lines.append('    "%s": dict(%s),' % (key, body))
    lines.append("    # ── scanner-local TLS extensions (declared) ──")
    for key, props in ext_kb.items():
        body = ", ".join("%s=%r" % (k, v) for k, v in props.items())
        lines.append('    "%s": dict(%s),' % (key, body))
    lines.append("}")
    return "\n".join(lines)


def replace_site_kb(new_block):
    src = open(SITE_SCAN, encoding="utf-8").read()
    m = KB_RE.search(src)
    if not m:
        raise SystemExit("KB introuvable dans %s" % SITE_SCAN)
    return src[:m.start()] + new_block + src[m.end():]


def check(eng_kb, ext_kb, site_kb):
    problems = []
    for k, v in eng_kb.items():
        if k not in site_kb:
            problems.append("missing on site: %s" % k)
        elif site_kb[k] != v:
            problems.append("differs from engine: %s site=%s engine=%s"
                            % (k, site_kb[k], v))
    for k in site_kb:
        if k not in eng_kb and k not in ext_kb:
            problems.append("site-only UNDECLARED entry: %s (remove it or "
                            "declare it in TLS_KB_EXTENSIONS)" % k)
        elif k in ext_kb and k in eng_kb:
            problems.append("extension shadows engine entry: %s" % k)
    for k, v in ext_kb.items():
        if k in site_kb and site_kb[k] != v:
            problems.append("declared extension drifted: %s site=%s declared=%s"
                            % (k, site_kb[k], v))
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    eng_kb, eng_sha = load_engine_kb()
    site_kb, _ = load_site_kb()

    if args.check:
        problems = check(eng_kb, TLS_KB_EXTENSIONS, site_kb)
        if problems:
            print("KB DRIFT DETECTED (%d):" % len(problems))
            for p in problems:
                print("  " + p)
            return 1
        print("KB in sync: %d engine entries + %d declared TLS extensions "
              "(engine sha %s)" % (len(eng_kb), len(TLS_KB_EXTENSIONS), eng_sha))
        return 0

    if args.apply:
        # Écriture atomique et prudente :
        # 1. construire le nouveau source EN MÉMOIRE
        new_src = replace_site_kb(render_kb_block(eng_kb, TLS_KB_EXTENSIONS, eng_sha))
        # 2. garde-fou : jamais plus court que l'original (sinon refuse)
        orig_src = open(SITE_SCAN, encoding="utf-8").read()
        if len(new_src) < len(orig_src) * 0.9:
            raise SystemExit(
                "REFUS: le nouveau source (%d octets) est anormalement plus "
                "court que l'original (%d) — sync annulée"
                % (len(new_src), len(orig_src)))
        # 3. valider le nouveau source AVANT d'écrire (il doit parser)
        import ast
        ast.parse(new_src)
        # 4. écriture atomique : fichier temporaire puis rename
        tmp = SITE_SCAN + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(new_src)
        import os
        os.replace(tmp, SITE_SCAN)
        # 5. re-vérifier depuis le disque
        site_kb2, _ = load_site_kb()
        problems = check(eng_kb, TLS_KB_EXTENSIONS, site_kb2)
        assert not problems, "post-apply check failed: %s" % problems
        print("KB site regenerated: %d engine + %d declared extensions "
              "from engine sha %s" % (len(eng_kb), len(TLS_KB_EXTENSIONS),
                                      eng_sha))
        return 0

    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
