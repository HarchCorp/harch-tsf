# ADR-T006 — Source canonique unique pour la KB du scanner public

**Statut** : acceptée (chantier 74, 2026-12-07)
**Contexte** : l'audit du 73 a trouvé la KB du scanner public (api/
scan.py) en v0.2.0 vendored contre une KB moteur à v0.2.3 — 13 clés
manquantes, dont les entrées du chantier 53. Classe de défaut :
copie vendored sans point de synchronisation machine-vérifiable.
Le mandat 74 §6 exige que cette dérive devienne « impossible à
ignorer ».

**Décision** :

1. **Source canonique** : `harch-crypto-engine/harch_crypto/risk.py`.
   La KB du site est GÉNÉRÉE (`harch-tsf/scripts/sync_kb.py --apply`),
   porte un en-tête `GENERATED — DO NOT EDIT BY HAND` avec le SHA du
   fichier moteur source, et ne s'édite jamais à la main.

2. **Extensions déclarées** : le scanner classifie des noms que le
   moteur ne voit pas (suites TLS v1.3, variantes sha384/512). Ces
   entrées vivent dans `TLS_KB_EXTENSIONS` DU SCRIPT DE SYNC —
   visibles, justifiées, jamais mélangées à la KB moteur. Le check
   détecte une entrée site-only non déclarée comme dérive.

3. **Trois invariants vérifiés par `--check`** : (a) toute entrée
   moteur présente côté site à l'identique ; (b) aucune entrée
   site-only hors extensions déclarées ; (c) aucune extension ne
   masque une entrée moteur.

4. **Écriture atomique** : après l'incident du 74 (un --apply a tronqué
   api/scan.py — fichier restauré depuis git, cause : écriture directe
   sans validation préalable), le script : valide le nouveau source
   par `ast.parse`, refuse un source anormalement plus court que
   l'original, écrit dans un `.tmp` puis `os.replace`.

5. **Mur de régression** : `harch-security/scripts/test_kb_sync.py`
   (10/10) — sync check, classifications v0.2.3 calées sur la KB
   canonique (md5=broken, x25519/ed448=qv : mes premières attentes
   étaient fausses, la KB a raison), parité engine↔site, dérive
   simulée détectée, garde d'atomicité.

**Conséquences** : le déploiement Vercel (fondateur-gated) activera
la KB resynchronisée en production — le registre porte la limite
jusque-là. Toute évolution de la KB moteur passe par le moteur, puis
`--apply` ; jamais par le fichier du site.
