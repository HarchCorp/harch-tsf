# Chantier 80 — Multi-hop Dependency Intelligence & Migration Foundations — Rapport de clôture

**Date** : 2026-12-08 · **Repo** : HarchCorp/harch-tsf · **Décisions** :
ADR-T011 · **Brief exécuté** : `qa/chantier80/BRIEF-80.md` (préparé à
l'OUVERTURE du 80 — le verdict fondateur sur le 79 codifié en brief
AVANT l'exécution : « Je ne chercherais pas à maximiser le nombre de
fonctionnalités du 80. Je chercherais à démontrer qu'Harch sait
comprendre les conséquences d'une transformation cryptographique sur
une architecture entière. »)

## 0. Vérification de gouvernance (exécutée AVANT le chantier)

Le point de gouvernance de l'ouverture du 80 — résolu par exécution :

| Contrôle | Résultat |
|---|---|
| HEADs annoncés du 79 (`3ab3c4a` tsf / `4d59a5f` security) | Les deux = HEADs distants, PGP signés, **GitHub Verified (reason: valid)**. L'écart apparent (`verification: null`) était un bug de l'INSTRUMENT de vérification : l'endpoint agrégé `/commits/{ref}` renvoie null sur ce compte, l'endpoint bas niveau `/git/commits/{sha}` porte la vraie réponse — script corrigé (gouvernance : l'instrument de mesure doit être exact avant de mesurer) ✓ |
| 34 composants / 33 preuves | Confirmé par re-exécution, + le 34e composant = le vérificateur (rapport 79, §0) ✓ |
| Baseline repassée avant toute écriture | tsf 145/145, démos 74/77/78/79 8/8, registre 33/33+1 — le bac à sable ayant été recyclé (dataset lab, clone site, deps cryptomap perdus), l'environnement de preuves a été RESTAURÉ AVANT écriture : clones recréés, `bun install` repassé, build du site reconstruit et servi localement ✓ |

## 1. Ce que le 80 livre (les cinq capacités du fondateur, BRIEF §2)

### Capacité 1 — Multi-hop propagation

Sur l'état de référence (87 actifs, 44 relations), les 37 sources
exposées (28 quantum-exposed + 5 legacy-deprecated + 4 unclassified —
les racines du 79) sont propagées sur **≤ 4 sauts** (borne déclarée
dans le document) : **59 paires impactées (58 confirmées, 1
potentielle), dont 41 à ≥ 2 sauts** — 41 conséquences d'architecture
que le one-hop du 79 ne voyait pas, chacune avec sa profondeur
minimale et ses chemins cités.

### Capacité 2 — Dependency paths explicites

**173 chemins** (172 entièrement confirmés + 1 dégradé ; 9 tronqués
comptés, jamais cachés) : chaque saut cite SA relation réelle du CBOM
consommé — identité, extrémités, état, et **la preuve au dos**
(evidence_ref pour un saut confirmé, base de dérivation pour un saut
inféré). La gate revérifie à l'enregistrement que chaque hop existe
dans le CBOM avec les mêmes extrémités et le même état, et que la
chaîne marche réellement de la source à l'atteint.

### Capacité 3 — Impact propagation sans promotion

**L'état d'un chemin = l'état de son maillon le plus faible** :
`confirmed` seulement si TOUS les hops sont confirmés, sinon
`potential` avec `inferred_hops ≥ 1` ; **l'état d'une paire est
confirmé UNIQUEMENT s'il existe un chemin entièrement confirmé**. À un
saut, les 18 impacts du 79 sont préservés (paires et états — le 80 ne
contredit jamais le 79) ; une montée d'état ne peut venir que d'un
nouveau chemin entièrement confirmé multi-sauts, cité dans
`via_paths`.

### Capacité 4 — Migration constraints (observées, versionnées)

**69 contraintes** (67 par actif + 2 d'estate) — chaque contrainte
porte son code d'une carte versionnée, sa valeur observée et sa base
citée : exposition nécessitant remplacement, taille sous minimum
publié, horizon au-delà de la fenêtre CRQS, **internes inconnues →
aucune revendication de compatibilité possible**, largeur de
coordination confirmée, rayon partiellement incertain,
**standardisation JOSE/PQC en attente (jwt-signature — une
incompatibilité réelle, pas une commodité narrative)**, références
dangling, noms non mappés, capacité PQC existante, dépendants non
évaluables.

### Capacité 5 — Migration foundations (jamais exécutées)

**37 scénarios `drafted`** (un par source exposée) : chacun hérite la
priorité du 79 VERBATIM (score, justification, decision_status), porte
son rayon (confirmé/potentiel/profondeur atteinte), ses contraintes
activées, et SES incertitudes héritées (chaînes dégradées citées,
angles morts, limites d'assesseur) ; une **cible PROPOSÉE au niveau
classe publiée** (FIPS 203/204 — ML-KEM/ML-DSA) quand la famille en a
une, et PAS de cible sinon (investigate first). **37 work packages
`proposed`** : scope confirmé SÉPARÉ du scope incertain, actions d'un
vocabulaire versionné (remplacer-cible-classe, coordonner les
dépendants confirmés, vérifier les internes inconnues, tourner les
clefs sous minimum). **L'approbation n'existe que par le passage
humain** : `proposed` → `requires-human-decision` (demandeur consigné)
→ `approved`/`declined` par un humain (`decided_by` contractuellement
requis) — et le moteur ne peut JAMAIS setter sa propre proposition.

## 2. Les six murs anti-confusion — exécutables et REFUSANTS

Chaque confusion est refusée DEUX FOIS (par le contrat ET par la
porte d'enregistrement — le pattern 78/79) ; les refus sont démontrés
par exécution (demo 80 étapes 4/6, tests dédiés) :

| Mur | Refus exécuté |
|---|---|
| a. chaîne incertaine → « certaine » | chemin `potential` promu `confirmed` avec preuve FABRIQUÉE sur le saut inféré → REFUSÉ (porte hops-carry-real-relations + chain-state-is-weakest-edge) ; entrée de rayon potentielle promue confirmée alors que tous ses chemins restent dégradés → REFUSÉ |
| b. la propagation fabrique des relations | hop citant une relation que le CBOM ne porte pas → REFUSÉ ; hop aux extrémités/état divergents de la relation réelle → REFUSÉ ; chaîne qui ne marche pas de la source à l'atteint → REFUSÉ |
| c. scénario / package = migration réalisée | package arrivant « approved » (même avec un decided_by rempli) → REFUSÉ (le passage humain est la seule voie) ; texte `migrates-to` présent → REFUSÉ ; vocabulaire d'exécution sondé hors du tableau des portes |
| d. limites non transmises | limitations vidées de leurs angles morts hérités → REFUSÉ ; l'héritage est TRIPLE verbatim (CBOM + 79 + moteur 80) et porte-muraille |
| e. contradiction avec le 79 | les 18 impacts one-hop du 79 absents ou rétrogradés dans le 80 → REFUSÉ (porte one-hop-preserves-assessment) |
| f. scénario certain au rayon incertain | scénario avec rayon potentiel et sans incertitude de chaîne dégradée déclarée → REFUSÉ (contrat minItems + porte scenarios-inherit-uncertainty) |

## 3. Immuabilité et isolation (axes hérités, étendus au 80)

Export canonique → `verify_exported` (contrat + cohérence interne des
six murs + stabilité des octets — un compteur menti est détecté des
octets seuls) → `reingest_migration` dans un SECOND tenant : mêmes
octets → même sha256 → **même id de preuve content-addressed**. Store
migration 12 (additive) : table `migrations` (org_id, id, version,
index assessment_id). Une organisation rivale ne voit rien (ADR-T005).

## 4. Critères d'acceptation du brief (§5) — exécutés

| Critère | Seuil | Résultat |
|---|---|---|
| Contrat migration-1.0.0 + exemple | vert | `migration__reference.json` VALID ; **14/14** exemples au check-all ✓ |
| Cinq capacités présentes et testées | vert | 41 impacts ≥ 2 sauts / 173 chemins à hops réels / états hérités / 69 contraintes à bases / 37 scénarios + 37 packages ✓ |
| Six murs avec refus démontré chacun | vert | refus exécutés (démo étapes 4/6 + 11 tests de refus) ✓ |
| Impacts multi-sauts réellement présents | vert | **41** paires à ≥ 2 sauts sur l'état de référence ✓ |
| Chemins explicites (relation réelle + état + preuve) | vert | revérifiés à l'enregistrement contre le CBOM ✓ |
| Cohérence depth-1 avec l'assessment consommé | vert | 18/18 paires préservées ✓ |
| Passage humain des work packages | vert | proposed → requires-human-decision → approved par Vitalcheffe ; le moteur REFUSÉ ✓ |
| Export → verify → ré-ingestion immuable + isolation | vert | même sha, même evidence id, second tenant, rival aveugle ✓ |
| Suites existantes (tsf 145, engine 104, cryptomap 44, kb 10, sentinel 77) | toutes vertes | tsf **177/177** (145 + 32 nouveaux), engine 104/104, cryptomap 44/44, kb sync + 10/10, sentinel 77/77 ✓ |
| Démos 74, 77, 78, 79 | 8/8 repassées | 4 × 8/8 ✓ |
| Démo 80 | 8/8 par exécution | **8/8** (`qa/chantier80/demo-migration.json`) ✓ |
| Registre 34 → 37, preuves passantes | vert | **36 composants** (placeholder migration-architecture converti + 2 nouveaux), **36/36** preuves (self : 35/35 + le vérificateur) ✓ |
| Site e2e 109/109 sur build non modifié | vert | repassé sur le dist reconstruit servi localement, site NON touché ✓ |

Note d'honnêteté sur le dernier seuil : le brief annonçait « 34 → 37
composants » ; le décompte exécuté est **36** (le composant
`migration-architecture` existait déjà comme placeholder — il a été
CONVERTI en composant réel au lieu d'en ajouter un douzième à côté).
La formulation juste : 34 composants avant, 36 après, dont 3
composants du chantier 80 (migration-architecture, migration-contract,
migration-foundations).

## 5. Hors périmètre (respecté)

Le site n'a pas été touché (aucun commit harch-security de contenu
site en dehors de l'état maître) ; aucun moteur d'orchestration ou
d'exécution (81), aucun scheduling de packages (81), aucune cible
d'implémentation précise (les cibles restent au niveau classe
publiée), API HTTP (83), exposition site (85), CI (82). **Rien n'est
exécuté** : les fondations sont drafted/proposed, l'approbation est
humaine, et même l'approbation n'est pas une livraison.

## 6. Héritage pour le 81

Ce que le 80 donne à l'étage suivant : une compréhension des
conséquences qui est **explicable saut par saut** (chaque chemin
porte ses preuves), **bornée honnêtement** (profondeur déclarée,
chemins tronqués comptés, propagation = lecture sans découverte), et
**décidable par des humains** (le passage d'approbation existe déjà).
Le 81 (Orchestration) héritera : des packages proposés à approuver,
des scopes confirmés séparés des incertains, et la frontière
fondatrice — un plan approuvé n'est pas une migration réalisée. Les
réserves fondatrices restent les mêmes : rien ici ne prouve un
fonctionnement chez un client réel, et les dépendances multi-sauts
d'une organisation complexe réelle restent à confronter (verdict 79,
§5) — les 41 impacts multi-sauts du laboratoire démontrent la
CAPACITÉ, pas la couverture du monde.
