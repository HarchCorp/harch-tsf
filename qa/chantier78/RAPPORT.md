# Chantier 78 — Cryptographic Intelligence & CBOM — Rapport de clôture

**Date** : 2026-12-08 · **Repo** : HarchCorp/harch-tsf · **Décisions** :
ADR-T009 · **Brief exécuté** : `qa/chantier78/BRIEF-78.md` (préparé à
l'ouverture du 78 — la clôture 77 n'en avait pas laissé ; le mandat est
le verdict fondateur sur le 77, codifié intégralement dans le brief).

## 0. Vérification de gouvernance (exécutée AVANT le chantier)

Le mandat de la session : repartir de l'état canonique, pas d'une
ancienne photographie. Vérifié par exécution :

| Contrôle | Résultat |
|---|---|
| harch-tsf : HEAD local = HEAD distant | `f14563d` = `f14563d` (master) ✓ |
| harch-security : HEAD local = HEAD distant | `91ea842` = `91ea842` (main) ✓ |
| MASTER_ECOSYSTEM_STATE.md | session 25 consignée (77 clôturé, point de départ `f14563d` + état maître) ✓ |
| Production harchsecurity.tech | vivante (redirect i18n normal) — **non touchée** ✓ |
| Baseline exécutée avant toute écriture | tsf 78/78 repassés verts ✓ |

## 1. Ce que le 78 livre (les cinq livrables du brief, §2)

### Livrable 1 — Contrat CBOM + limites héritées

`cbom-1.0.0` : chaque actif porte **identité + type, algorithme
canonique + famille fonctionnelle** (la « fonction réelle », d'une
carte versionnée — jamais devinée), **fonctions projetées
d'observations réelles** (chaque entrée porte `basis` = l'id de
l'observation), **états + confiance verbatim**, **provenance**
(source_types, source_runs, evidence_refs), **version de découverte**
(sources = les runs consommés, avec fingerprints et couvertures). Les
**angles morts sont hérités** des énoncés de couverture des runs
consommés + les limites déclarées du bâtisseur : **un CBOM sans angle
mort déclaré est INVALIDE** (miroir de la règle adaptateur du 77).
Extension additive `provenance-1.1.0` : `source_type
'cbom-derivation'` — une relation dérivée est une classe de source à
part entière, distincte de tout `model-generated` et de toute source de
découverte.

### Livrable 2 — Normalisation versionnée

Carte canonique explicite couvrant le vocabulaire **mesuré** du moteur
(rsaEncryption→RSA/asymétrique, id-ecPublicKey→EC, ssh-rsa→RSA,
ml-kem→ML-KEM/kem, ES256/HS256/RS256, sha1, 3des…) ET celui des
adaptateurs 77 (jwt rs256→RS256/signature…). Les noms hors carte
restent **verbatim**, famille `unclassified`, **comptés** dans
`quality.unmapped_algorithms` — jamais réécrits silencieusement
(prové : la démo éprouve un nom inconnu).

### Livrable 3 — Relations à états, jamais confondues

| Classe | Portée | Discipline exécutable |
|---|---|---|
| Arêtes engine (43) | verbatim | `confirmed` + `evidence_ref` au dos + vocabulaire engine intégral (via dependency-1.1.0) |
| Dérivées (jointure import↔manifeste par nom ; référence déclarée↔localisation par égalité exacte) | `inferred` | `basis` **exigée par le contrat** + confiance + provenance `cbom-derivation` |
| Références déclarées non résolues (4 : cert/clé nginx, HostKey sshd) | déclarées | `quality.dangling_references` — jamais muettes |

**Une relation inférée n'est jamais présentée comme confirmée** —
exécutable deux fois : par le contrat (inférée⇒base, confirmée⇒preuve)
ET par la porte `derived_promoted` (une dérivation promue est refusée
MÊME avec une preuve fabriquée). Le bâtisseur n'émet **aucun
`migrates-to`** : l'étage migration n'existe pas, et une migration
n'est pas accomplie parce qu'un plan existe.

### Livrable 4 — Qualité des données exécutable

Neuf portes à la construction/à l'enregistrement/à la vérification :
identités existantes réellement, endpoints résolus, inférée-jamais-
confirmée, angles morts hérités réellement, unmapped comptés,
sans-provenance comptés, dangling déclarés, zéro migrates-to, comptes
cohérents. **Un CBOM malhonnête est REFUSÉ** — démontré par trois
refus exécutés (identité inventée ; inférée promue avec preuve
fabriquée ; angles morts supprimés) + falsification de comptes refusée
à la vérification.

### Livrable 5 — Immuabilité prouvée (axe #4 du fondateur)

`export_cbom` (octets canoniques) → `verify_exported` (contrat +
cohérence interne + stabilité des octets) → `reingest_cbom` dans un
**second tenant** : la preuve content-addressed donne le **même id**
d'octets identiques, le contrat revalide, le document survit verbatim.

## 2. Défauts racine trouvés, mesurés, corrigés pendant le chantier

Même classe que le gap asset-1.0 mesuré au 77 — le vocabulaire réel du
moteur vs les contrats — **mesuré avant de corriger, preuve par test** :

| Défaut mesuré | Gravité | Correction additive |
|---|---|---|
| 2/43 arêtes `issued_by` hors enum dependency-1.0.0 | stockées silencieusement invalides | `dependency-1.1.0` (+ issued_by) |
| Le champ `id` des dépendances stockées rejeté par additionalProperties | **100 % des dépendances** invalides au seul champ id | v1.1 (+ id optionnel) |
| Endpoints `sys:*`, `#` hors patterns from/to | 14 arêtes concernées | v1.1 (vocabulaire wrappé verbatim) |
| 21/39 nœuds-graphes hors pattern d'id asset-1.1 (`algo:*`, `sys:*`, `#`) | stockés silencieusement invalides | `asset-1.2.0` (+ pattern mesuré) |
| kind `system` (10 nœuds d'affaires) hors enum asset | idem | v1.2 (+ system) |
| Table evidence à clef `id` GLOBALE : les mêmes octets ré-ingérés par un second tenant → crash CrossTenantAccess | violation de l'isolation ADR-T005 — attrapée par l'axe #4 | migration #10 : clef composite `(org_id, id)` |

Preuves : `test_dependency_v11_closes_measured_enum_gap`,
`test_asset_v12_closes_measured_node_id_gap`,
`test_export_reingest_immutable_roundtrip`.

## 3. Les quatre axes du radar fondateur sur le 77 — murs exécutables du 78

| Axe | Mur livré | Preuve |
|---|---|---|
| #1 périmètre (relatifs/absolus/symlinks/évasion) | `check_perimeter` vérifie le **realpath** : lien symbolique dans le scope pointant dehors refusé AVANT lecture ; traversée `..` DANS un glob matchant refusée ; liens bénins et formes relatives inchangés | 6 tests `test_perimeter_*` |
| #2 FP/FN contextuels | fixtures « tricky » (py + js) : mentions en commentaire jamais des trouvailles, identifiants/propriétés nus jamais des trouvailles, usages réels TOUJOURS trouvés — **deux faux négatifs réels mesurés et corrigés** (ids d'algorithmes insensibles à la casse « MD5 » ; `hashlib.sha384` en référence) → `adapter-source-code-1.1.0` (version bumpée : règle de reproductibilité) | `test_fpfn_*` |
| #3 reproductibilité | identité de run DISTINCTE de l'horodatage : mêmes octets → runs distincts, même preuve idempotente, même hash de résultat ; findings déterministes | `test_run_identity_distinct_from_content` |
| #4 preuves immuables | round-trip export → vérification → ré-ingestion inter-tenant : même sha256, même id de preuve, contrat revalidé | `test_export_reingest_immutable_roundtrip` |

## 4. Critères d'acceptation du brief (§5) — exécutés

| Critère | Seuil | Résultat |
|---|---|---|
| Contrat cbom-1.0.0 validé + exemple | vert | `cbom__reference.json` VALID ; **12/12** exemples au check-all ✓ |
| Normalisation versionnée + comptage unmapped | vert | carte mesurée + unmapped verbatim/comptés ✓ |
| Relations confirmed verbatim + inferred avec base | vert | 43 verbatim + 1 dérivée, discipline double-exécutable ✓ |
| Portes de qualité : CBOM malhonnête refusé | vert | 3 refus exécutés + falsification de comptes ✓ |
| Angles morts hérités des couvertures réelles | vert | 27 angles morts, 5 origines dont les 4 adaptateurs ✓ |
| Axes #1–#4 du radar | tests verts | 6+3+1+1 tests verts ✓ |
| Suites existantes (tsf, engine 104, cryptomap 44, kb 10, sentinel 77) | toutes vertes | tsf **111/111**, engine 104/104, cryptomap 44/44, kb 10/10, sentinel 77/77 ✓ |
| Démos de référence 74 et 77 | 8/8 repassées | 8/8 + 8/8 ✓ |
| Démo 78 | 8/8 par exécution | **8/8** (`qa/chantier78/demo-cbom.json`) ✓ |
| Registre mis à jour | 26 → 30+, preuves passantes | **32 composants, 31/31** (self-proof, registry-ops exclu) ✓ |

Mur site : l'e2e 109/109 a été **repassé** sur le build de production
NON MODIFIÉ servi localement (`scripts/serve_dist.py`, clean URLs) —
aucune dette visuelle du 76 mélangée.

## 5. Hors périmètre (respecté)

Le site n'a pas été touché (aucun commit harch-security de contenu
site) ; assessment/Sentinel (79), Risk Intelligence, Architecture de
migration (80), API HTTP (83), UI, déploiements. Les limites restantes
sont consignées dans le registre (portes de qualité pas encore en CI —
82 ; CBOM pas encore exposé au site — 85).

## 6. Héritage pour le 79 (l'assessment connaîtra ses angles morts)

Chaque CBOM porte l'héritage du verdict fondateur : ce qui a été
découvert (identités vérifiables, fonctions basées sur observations),
comment (versions + fingerprints + couvertures des runs consommés), ce
qui n'a PAS pu être découvert (angles morts hérités + limites du
bâtisseur + références dangling déclarées), et pourquoi les
conclusions restent fiables (états jamais promus, inférée jamais
confirmée — machine-vérifié). La règle du fondateur est désormais
exécutable à l'étage intelligence : l'assessment (79) héritera d'un
CBOM qui sait ce qu'il ne sait pas.
