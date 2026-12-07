# Chantier 77 — Discovery Infrastructure — Rapport de clôture

**Date** : 2026-12-08 · **Repo** : HarchCorp/harch-tsf · **Décision** :
ADR-T008 · **Brief exécuté** : `qa/chantier75/BRIEF-76.md` (préparé
comme « 76 », exécuté comme 77 après la deuxième redirection fondateur
vers le site — renumérotation consignée dans le brief, le blueprint et
TSF_STATE).

## 0. Vérification de gouvernance (exécutée AVANT le chantier)

Le mandat de la session : repartir de l'état canonique, pas d'une
ancienne photographie. Vérifié par exécution :

| Contrôle | Résultat |
|---|---|
| harch-security : HEAD local = HEAD distant | `e88fffe` = `e88fffe` ✓ |
| harch-tsf : HEAD local = HEAD distant | `68c2efb` = `68c2efb` ✓ |
| Déploiement Vercel = build du commit | capture live ≡ `dist/en/index.html` (diff = couche cache d'actifs Vercel uniquement, 99,84 % identique) ✓ |
| MASTER_ECOSYSTEM_STATE.md | session 24 consignée (chantier 76-site clôturé, 77 renuméroté) ✓ |
| Sandbox recyclé → environnement reconstruit | cryptomap + sentinel re-clonés, fixtures moteur régénérés (selftest 34/34), suites repassées AVANT toute écriture ✓ |

## 1. Ce que le 77 livre (les cinq livrables du brief, §2)

### Livrable 1 — Contrat d'adaptateur + limites explicites

`discovery-adapter-1.0.0` : chaque adaptateur déclare kind, version,
formats d'entrée, `sees` et `does_not_see` — **minimum une limite, refus
par le contrat** (la règle fondatrice exécutable : « un scan TLS n'est
pas un inventaire complet »). Extension additive `discovery-run-1.1.0`
(adapter_id + `coverage` REQUISE pour source.kind=adapter|import ;
tous les runs 1.0 restent valides — testé). `coverage-statement-1.0.0`
: l'énoncé par run avec manifeste par fichier (sha256), les fichiers
sautés avec raison, les limites héritées.

### Livrable 2 — Quatre adaptateurs réels sur fixtures réelles (≥3 exigés)

| Adaptateur | Trouvailles (fixtures réelles) | État des trouvailles | La distinction clé |
|---|---|---|---|
| `adapter-source-code-1.0.0` | 20 (2 fichiers : app.py, auth_service.js) | `inferred` + confiance par contexte | **Analyse contextuelle, pas du grep** : classement code / import / config-literal / comment (suivi des blocs /* */) — une mention en commentaire n'est JAMAIS une trouvaille d'usage ; littéraux extraits (`key_size=2048`, `modulusLength`, `AES-256-GCM`, `RS256`) ; import ≠ usage |
| `adapter-tls-config-1.0.0` | 7 (nginx-tls.conf) | `declared` | Config DÉCLARÉE ≠ handshake live du moteur (deux provenances, deux faits) |
| `adapter-ssh-config-1.0.0` | 19 (sshd_config) | `declared` | Directives Ciphers/MACs/Kex/HostKeyAlgorithms/PubkeyAccepted/CASignature + refs HostKey non lues |
| `adapter-lockfiles-1.0.0` | 8 (requirements.txt + package-lock.json) | `declared` | Manifeste parsé ENTIER (pas de filtrage silencieux) ; pertinence crypto par carte explicite versionnée ; **les dépendances non-crypto ne deviennent jamais des actifs cryptographiques** |

Chacun porte ses limites déclarées (`does_not_see` : no-dataflow,
no-cross-file-resolution, declared-not-live, includes-not-resolved,
package-internals, formats-bounded…) — visibles dans les énoncés de
couverture de chaque run.

### Livrable 3 — Pipeline reproductible par source

`tsf/discovery.py:submit_adapter_run` : périmètre autorisé → fingerprint
des entrées (`ingest.fingerprint_inputs`, l'unité du 74 étendue aux
sources non-moteur) → exécution déterministe → preuve adressée par
contenu (sha256, idempotente : re-soumettre les mêmes octets réutilise
la preuve) → énoncé de couverture → run enregistré À TRAVERS la porte →
trouvailles ingérées (assets + observations VALIDÉS avant écriture).
L'ingestion cesse d'être engine-only. Chaque run porte version
d'adaptateur + commit (`engine_commit`).

### Livrable 4 — Couverture et limites (exigée par le store)

La porte `record_run` REFUSE un run d'adaptateur sans énoncé de
couverture, le valide contre le contrat et vérifie la liaison
(run_id / adapter_id). Chaque énoncé porte : fichiers
considérés/scannés/sautés (avec raison), manifeste sha256 par fichier,
`sees` appliquées, `does_not_see` héritées + spécifiques au run. **No
coverage, no run — exécuté dans la démo (étape 3) et testé.**

### Livrable 5 — Tests, preuves, registre

- `tests/test_discovery.py` : 29 tests (contrats, adaptateurs sur
  fixtures réelles, portes, reproductibilité, multi-tenancy,
  honnêteté).
- Démo du fondateur 8/8 par exécution : `qa/chantier77/demo-discovery.py`
  → `qa/chantier77/demo-discovery.json`.
- Registre : **26 composants, 26/26 preuves exécutables passantes**
  (`discovery-source-code` passe « designed » → « locally-tested » ;
  +5 composants : tls-config, ssh-config, lockfiles, adapter-contract,
  pipeline).

## 2. Défaut racine trouvé et corrigé pendant le chantier

Mesure de préparation : **8/19 assets du dataset lab stockés par
l'ingestion 74 violaient silencieusement `asset-1.0.0`** (kinds
`source-reference`, `jwt`, `jwk`, `tls-endpoint` hors enum — le store
ne valide pas à l'écriture). Corrigé à la racine, additivement :
`asset-1.1.0` élargit l'enum (+ `config-file`) ; le chemin d'adaptateur
valide chaque asset/observation AVANT stockage (fail-closed) ;
`test_engine_ingest_validates_under_asset_v11` prouve que TOUT le
baseline 74 est désormais contract-valide sous v1.1.

## 3. Critères d'acceptation du brief (§4) — exécutés

| Critère | Seuil | Résultat |
|---|---|---|
| Contrat adaptateur validé + exemples | vert | 11/11 exemples VALIDES (check-all) ✓ |
| ≥ 3 adaptateurs implémentés et testés sur fixtures réelles | vert | 4/4 ✓ |
| Énoncés de couverture générés par chaque run | vert | 4 runs → 4 énoncés validés, porte exécutée ✓ |
| Suites existantes (tsf 49, engine 104, cryptomap 44, kb 10) | toutes vertes | tsf **78**/78, engine 104/104, cryptomap 44/44, kb 10/10, sentinel 77/77 ✓ |
| Démo de référence 8/8 avec les nouvelles sources | vert | 8/8 ✓ |
| Registre mis à jour (maturités + preuves exécutables) | 21+, preuves passantes | 26/26 ✓ |

## 4. Hors périmètre (respecté)

Le site n'a pas été touché (aucune dette visuelle du 76 mélangée) ;
CBOM/chaînes (78), assessment/Sentinel (79), API HTTP (83), UI,
déploiements. Les limites restantes sont consignées dans le registre
(no HTTP API, no scheduling, coverage pas encore exposée au site).

## 5. Héritage pour le 78 (l'assessment connaîtra ses angles morts)

Chaque run d'adaptateur produit un énoncé de couverture que le 79
héritera : ce que chaque source a vu, comment, ce qu'elle n'a PAS pu
voir, et pourquoi les conclusions restent fiables (fingerprint +
preuve + confiance). La règle du fondateur est désormais exécutable
dans le store : Harch ne prétend pas savoir ce qui existe dans une
infrastructure — il montre ce qu'il a découvert, comment il l'a
découvert, ce qu'il n'a pas pu découvrir, et pourquoi ses conclusions
sont fiables.
