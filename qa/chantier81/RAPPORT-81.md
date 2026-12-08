# Chantier 81 — Orchestration (gouvernance de transformation) — Rapport de clôture

**Date** : 2026-12-08 · **Repo** : HarchCorp/harch-tsf · **Décisions** :
ADR-T012 · **Brief exécuté** : `qa/chantier81/BRIEF-81.md` (préparé à
l'OUVERTURE du 81 — le verdict fondateur sur le 80 codifié en brief
AVANT l'exécution : « faire du 81 le chantier de la gouvernance de
transformation, pas celui de l'automatisation aveugle. »)

## 0. Vérification de gouvernance (exécutée AVANT le chantier)

| Contrôle | Résultat |
|---|---|
| HEADs annoncés du 80 (`21a4399` tsf / `4d59a5f` security) | `21a4399` = HEAD distant harch-tsf master, PGP signé, **Verified (reason: valid)** ✓ ; harch-security : le HEAD distant était `2823ce4` (session 28 consignée — la clôture du 80 AVEC consignation master avait été poussée) — le clone local était en retard d'un commit et a été synchronisé (fast-forward) AVANT toute écriture ; `2823ce4` vérifié Verified par l'instrument bas niveau `/git/commits` (l'instrument exact, corrigé au 80) ✓ |
| Baseline repassée avant toute écriture | tsf **177/177**, démos 74/77/78/79/80 **8/8** chacune, exemples **14/14** VALID, registre **36/36**, engine 104/104, cryptomap 44/44, kb sync 10/10, sentinel 77/77, batterie site verte (build OK, e2e 37/37, api 43/43, kb sync OK) sur le site NON TOUCHÉ ✓ |
| L'écart local/distant harch-security | Détecté par l'instrument de gouvernance d'ouverture (annonce `4d59a5f` ≠ distant `2823ce4`), résolu par pull fast-forward — aucun écart restant au démarrage ✓ |

## 1. Ce que le 81 livre (les cinq capacités du fondateur, BRIEF §2)

### Capacité 1 — Package governance

**37 packages gouvernés**, un par work package de la migration consommée
(vérifié paire par paire aux portes) : périmètre confirmé/incertain
VERBATIM du 80, priorité héritée VERBATIM du 79 via le 80 (jamais
re-scannée), statut 80 en `inherited_status` (transparence), statut de
gouvernance `proposed` à la naissance, journal de décisions vide, et
**l'empreinte de périmètre** (sha256 du périmètre trié) — la matière du
détecteur de dérive. La gouvernance du programme commence à `proposed`
même si le 80 avait réglé le package : l'approbation du 80 règle la
fondation, celle du 81 gouverne le programme — deux objets distincts,
et la règle fondatrice « jamais automatiquement » interdit l'héritage
d'approbation.

### Capacité 2 — Approval workflow

Le passage humain (demande → règlement) exige **auteur, date, motif et
référence de périmètre** (règle 5 contractuelle : `motive` minLength 1,
`scope_ref` pattern) : demandé par le fondateur (« the founder asks
for a decision on this replacement program package »), réglé par
Vitalcheffe avec motif, contre l'empreinte enregistrée. Le moteur ne
peut JAMAIS régler sa propre proposition (refus exécuté) ; le règlement
sans motif est REFUSÉ ; le règlement sans passage est REFUSÉ.

### Capacité 3 — Dependency-aware scheduling

**37 positions déterministes** (fonction pure de la migration consommée
— reconstruction → ordre identique, démontré) sur **8 arêtes dures**
(dérivées du rayon d'explosion du 80 : la source de B dans le rayon de
la source de A, l'état de l'arête — confirmée/potentielle — porté, la
base citée) + arêtes de coordination (partage de périmètre confirmé,
orientées par la priorité héritée, ajoutées seulement si elles ne créent
pas de cycle — une préférence de priorité contredite par la topologie
est ABANDONNÉE, comptée et déclarée). **2 groupes de coordination
DÉCLARÉS** (5 packages mutuellement enchevtrés, leurs arêtes internes
citées) : l'enchevêtrement mutuel n'est jamais cassé en silence. Les
dépendances d'abord, la priorité n'ordonne que ce qu'elles laissent
libre. Un ORDRE, jamais un calendrier : aucune date, fenêtre ni
réservation n'existe à cette couche.

### Capacité 4 — Execution readiness

La disponibilité est **recomputée** depuis les préconditions lues sur
les données consommées : approbation valide, périmètre certain (les
scopes incertains du 80 restent bloquants), standardisation en attente,
internes inconnues, dépendants non évaluables, amont réglé. Sur
l'état de référence à la naissance : **15 bloqués** (b-not-assessable-
dependents ×7, b-internals-unknown ×4, b-standardization-pending ×4,
b-uncertain-scope ×1 — chaque blocage porte code, détail et base citée)
et **22 en attente d'approbation**, 0 prêt. Un package bloqué présenté
prêt : REFUSÉ (refus exécuté, démo étape 3).

### Capacité 5 — Verification & evidence

**Cinq vérifications indépendantes des déclarations** (tableau
`verifications`, recompute par les portes à chaque enregistrement et à
chaque vérification d'octets) : fidélité des périmètres au 80,
respect des arêtes par l'ordre, disponibilité recomptée, complétude des
journaux (dont « aucun règlement machine »), cohérence des empreintes.
Une valeur déclarée qui diverge du recomptage : REFUSÉ. La preuve du
document est content-addressed : export canonique → sha256 → id de
preuve, ré-ingestible immuablement dans DEUX tenants (mêmes octets →
même sha → même id de preuve, démontré), la version enregistrée à la
construction se ré-exporte à l'octet près, et l'organisation rivale ne
voit rien (CrossTenantAccess, ADR-T005).

## 2. LE CAS DE TEST EXIGÉ PAR LE FONDATEUR — exécuté (démo étape 5)

> « Un package approuvé dont une dépendance change ensuite. Le système
> doit détecter que l'approbation initiale ne suffit potentiellement plus. »

Exécution intégrale : le package `algo:ec-null` approuvé par Vitalcheffe
(empreinte `1802cdee…`, disponibilité « ready ») → **la dépendance
change** : un service est découvert utilisant ec-null (nouvelle relation
confirmée dans un second run moteur) → **nouveau CBOM** → **nouvel
assessment** → **nouvelle migration** (la chaîne stratifiée complète,
rejouée) → `revalidate_program` → **dérive détectée** : le périmètre
passe de 2 à 3 actifs confirmés, l'entrée `scope-drift` cite l'ancienne
et la nouvelle empreinte avec le détail du déplacement, **l'approbation
est marquée `stale` — elle ne suffit plus** ; la disponibilité retombe
à « blocked » (b-approval-stale, base citée) ; la **ré-approbation est
un passage humain neuf** (demande → règlement contre la NOUVELLE
empreinte — jamais automatique, exécuté). Et le mur : un document qui
force `decision_validity: valid` malgré la dérive est **REFUSÉ depuis
les seuls octets** (l'empreinte du règlement ≠ l'empreinte courante ⇒
stale obligatoire — v-fingerprints + porte scope-drift-invalidates).

## 3. Les huit murs anti-confusion — exécutables et REFUSANTS

Chaque confusion est refusée DEUX FOIS (par le contrat ET par la porte
d'enregistrement — le pattern 78/79/80) ; les refus sont démontrés par
exécution (démo étapes 3/4/5/6/7 + tests dédiés) :

| Mur (règle fondatrice) | Refus exécuté |
|---|---|
| a. jamais approuvé automatiquement (règle 1) | un doc arrivant avec un package réglé (même avec un enregistrement complet fabriqué) → REFUSÉ au record gate ; le moteur qui règle → REFUSÉ ; règlement sans passage → REFUSÉ |
| b. approbation ≠ exécution (règle 2) | vocabulaire d'exécution / `migrates-to` présent → REFUSÉ (contrat + porte, sondage du document hors quality.checks) |
| c. bloqué jamais présenté prêt (règle 3) | disponibilité déclarée ≠ disponibilité recomputée depuis les préconditions → REFUSÉ (un package bloqué déclaré « ready » avec journal fabriqué : refusé) |
| d. modification de périmètre = invalidation (règle 4) | l'approbation est bornée à l'empreinte enregistrée ; dérive ⇒ stale avec ancien/nouveau cités ; un doc qui cache la péremption → REFUSÉ (octets seuls) |
| e. décisions complètes (règle 5) | auteur/date/motif/référence de périmètre requis (contrat + porte) ; le règlement sans motif → REFUSÉ |
| f. aucune autorisation d'exécution — et déclarée (règle 6) | la limite propre `no-execution-authority` est REQUISE dans les limitations ; un document sans elle → REFUSÉ |
| g. vérification indépendante des déclarations (règle 7) | les 5 vérifications recomptent depuis les sources et comparent aux valeurs déclarées ; empreinte falsifiée → REFUSÉ |
| h. héritage des limites (discipline 78/79/80) | héritage QUADRUPLE verbatim (angles morts CBOM + 5 limites assesseur 79 + 6 limites moteur 80 + 7 limites moteur 81) ; un document aux limites vidées → REFUSÉ |

## 4. Immuabilité et isolation (axes hérités, étendus au 81)

Export canonique → `verify_exported` (contrat + cohérence interne des
huit murs + stabilité des octets) → `reingest_orchestration` dans
**deux** tenants distincts : mêmes octets → même sha256 → **même id de
preuve content-addressed** dans les deux. La version enregistrée à la
construction se ré-exporte à l'octet près (sha du record reproduit).
Une organisation rivale ne voit rien (ADR-T005). Store migration 13
(additive) : table `orchestrations` (org_id, id, version, index
migration_id).

## 5. Critères d'acceptation du brief (§7) — exécutés

| Critère | Seuil | Résultat |
|---|---|---|
| Contrat `orchestration-1.0.0` validé + exemple | vert | `orchestration__reference.json` VALID ; **15/15** exemples au check-all ✓ |
| Cinq capacités présentes et testées | vert | gouvernance 37 packages / approbations traçables / ordonnancement 37 positions + 2 groupes déclarés / disponibilité recomputée / 5 vérifications indépendantes ✓ |
| Huit murs avec refus démontré chacun | vert | refus exécutés (démo étapes 3/4/5/6/7 + 13 tests de refus) ✓ |
| Le cas de test fondateur (§4) exécuté | vert | **dérive → stale → blocked → ré-approbation par passage neuf → doc menteur REFUSÉ** ✓ |
| Passage humain (le moteur REFUSÉ) | vert | demande → règlement par Vitalcheffe avec auteur/date/motif/périmètre ✓ |
| Ordonnancement (positions, cycles déclarés, déterministe) | vert | permutation vérifiée, arêtes respectées, SCC recomputé == déclaré, rebuild → ordre identique ✓ |
| Export → verify → ré-ingestion immuable + isolation | vert | deux tenants, même sha, même id de preuve ; rivale aveugle ✓ |
| Suites existantes (tsf 177, engine 104, cryptomap 44, kb 10, sentinel 77) | toutes vertes | tsf **223/223** (177+46), engine 104/104, cryptomap 44/44, kb 10/10, sentinel 77/77 ✓ |
| Démos 74, 77, 78, 79, 80 | 8/8 repassées | 5 × 8/8 ✓ |
| Démo 81 | 8/8 par exécution | **9/9** (8 étapes + la ré-approbation du cas fondateur) ✓ |
| Registre mis à jour | preuves passantes | **38 composants** (placeholder migration-orchestration CONVERTI + orchestration-contract + orchestration-governance), **38/38** preuves ✓ |
| Site e2e / batterie | vert sur build non modifié | batterie verte (build OK, e2e 37/37, api 43/43, kb sync OK) — site NON TOUCHÉ ✓ |

## 6. Hors périmètre (respecté)

Aucun moteur d'exécution, aucune autorisation d'exécution, aucun
calendrier ou fenêtre, aucune API HTTP (83), aucun UI/dashboard
générique, aucune exposition site (85), CI (82), validation client
réel (86). **Le SITE n'a pas été touché** (aucun commit de contenu
site). **Rien n'est exécuté nulle part** : le programme organise des
décisions, des vérifications et un ordre — c'est tout. Le document est
cependant conçu comme un **programme de travail lisible** (par package :
titre, périmètre, ce qui bloque et pourquoi, décisions avec motifs) —
le substrat du parcours produit cohérent que le fondateur demande,
sans dashboard générique.

## 7. Héritage pour le 82

Ce que le 81 donne à l'étage suivant : des packages gouvernés dont
**aucun ne peut être présenté prêt sans preuve**, des approbations
**bornées à leur périmètre enregistré** avec invalidation par dérive,
et un ordre **vérifiable par recomputage**. Les réserves fondatrices
restent consignées et voyagent dans les limitations : la détection de
dérive ne voit que les changements ENREGISTRÉS (pas d'estate vivant à
cette couche), les résultats restent bornés aux fixtures et au dataset
de laboratoire, et la pertinence métier des blocages/ordres reste à
confronter (aucun workflow de gouvernance chez un client réel n'est
prouvé). Les trois réserves du verdict 80 (borne de profondeur non
démontrée sur graphes réels, 69 contraintes ≠ validation de
compatibilité, cibles = classes publiées) voyagent verbatim dans
l'héritage quadruple.
