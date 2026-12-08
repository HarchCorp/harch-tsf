# Chantier 79 — Assessment — Rapport de clôture

**Date** : 2026-12-08 · **Repo** : HarchCorp/harch-tsf · **Décisions** :
ADR-T010 · **Brief exécuté** : `qa/chantier79/BRIEF-79.md` (préparé à
l'OUVERTURE du 79 — le verdict fondateur sur le 78 codifié en brief
AVANT l'exécution : « l'Assessment doit devenir un véritable processus
d'analyse et de décision, pas un simple rapport généré à partir du
CBOM »).

## 0. Vérification de gouvernance (exécutée AVANT le chantier)

Les deux points posés par le fondateur à la clôture du 78, résolus par
exécution à l'ouverture du 79 :

| Contrôle | Résultat |
|---|---|
| « 32 composants mais 31 preuves exécutables » | **Le 32e composant est `tsf-registry-ops` lui-même** : le vérificateur du registre, dont la preuve EST l'exécution de toutes les autres — le mode `--self` l'exclut pour éviter la récursion. La formulation juste : 34 composants aujourd'hui, N-1 vérifiés par le self-proof. |
| `91ea842` → `d18f678` final, distant, signé, état maître | `d18f678` = HEAD distant harch-security main, PGP signé, parent `91ea842` (clôture 77) ✓ ; `90fe116` = HEAD distant harch-tsf master, PGP signé ✓ ; MASTER_ECOSYSTEM_STATE.md session 26 cohérente ✓ ; travail propre (worktrees propres des deux repos) ✓ |
| Baseline repassée avant toute écriture | tsf 111/111, registre 31/31 (le public-site e2e ayant été relancé localement après recyclage du bac à sable — le défaut était environnemental, pas structurel), site e2e 109/109 ✓ |

## 1. Ce que le 79 livre (les six transformations du fondateur, BRIEF §2)

### Livrable 1 — Évaluation de l'exposition (versionnée)

`assessment-1.0.0` : chaque actif du CBOM consommé porte EXACTEMENT une
entrée (87/87 sur l'état de référence) avec sa **classe d'exposition
d'une carte versionnée** (`assessment-engine-1.0.0`) : 28
quantum-exposed (familles à clef publique — propriété PUBLIÉE des
familles, projections NIST IR 8547 sur les familles normalisées du
78), 5 legacy-deprecated, 2 quantum-resistant-present (ml-kem), 14
quantum-safe, 4 unclassified, 34 not-assessable (les endpoints ne sont
pas des algorithmes — jamais devinés). **La zone unknown-exposure
hérite VERBATIM les 27 angles morts du CBOM** : mur #1 — un actif non
découvert n'est jamais compté « non exposé ».

### Livrable 2 — Analyse de risque (traçable)

37 analyses, chaque facteur porte son code (7 codes versionnés), sa
valeur observée et **sa base (asset:id champ observé — jamais
inventée)** : l'`algo:rsa-1024` porte f-key-size-below-published-
minimum (1024 < 2048 publié), les certificats portent
f-confidentiality-horizon-beyond-crqs-window (horizon 2036 > fenêtre
2030 — harvest-relevant) et f-business-criticality-high (crit 5/5
observé). **Aucun facteur ne prétend une vulnérabilité démontrée**
(mur #3 : le vocabulaire lui-même est refusé).

### Livrable 3 — Analyse des dépendances (états hérités des arêtes)

18 impacts : **17 confirmés** (arêtes engine confirmées, evidence_ref
de l'arête au dos, revérifié à l'enregistrement contre les relations
du CBOM) + **1 potentiel** (l'arête inférée unique, base de la
dérivation au dos) — jamais confondus (mur #2). La propagation est
 déclarée one-hop (limite d'assesseur : le blast radius multi-hop est
 l'étage 80).

### Livrable 4 — Préparation PQC (symétrique)

Capacités (ml-kem observé, familles sûres présentes) ET contraintes
(estate exposé, familles unclassified, références dangling, noms
unmapped) — chaque côté porte sa base ; ni cache ni invention.

### Livrable 5 — Priorisation justifiée, jamais validée d'office

37 priorités nées **`decision_status: "computed"`**, score déterministe
(fonction pure des facteurs, poids versionnés, cap 100, ordre total
(score, asset_id)), la justification EST la chaîne de facteurs.
**Le passage humain existe et est démontré** :
`request_human_validation` (computed → requires-human-validation,
demandeur consigné) puis `settle_decision` par Vitalcheffe (→
validated) — et l'assesseur machine qui tente de valider sa propre
computation est REFUSÉ (mur #4 : une priorité calculée n'est pas une
décision métier validée).

### Livrable 6 — Rapport cinq sections

Conclusions (dérivées des comptes, pas des adjectifs), preuves,
**limitations = les angles morts du CBOM cités verbatim + les 5 limites
de méthode de l'assesseur** (carte bornée, score déterministe borné,
aucun environnement client réel — la réserve fondatrice du verdict 78
conservée), incertitudes (zones inconnues, impacts potentiels,
familles non classées), recommandations (status « recommended »
uniquement — mur #5 : aucune migration accomplie parce qu'un plan
existe, aucun migrates-to émis).

## 2. Les cinq murs anti-confusion — exécutables et REFUSANTS

Chaque confusion posée par le fondateur est refusée DEUX FOIS (par le
contrat ET par la porte d'enregistrement — le pattern 78) ; les refus
sont démontrés par exécution (demo 79 étape 7, tests dédiés) :

| Mur | Refus exécuté |
|---|---|
| #1 découverte manquante ≠ absence d'exposition | zone inconnue vidée → REFUSÉ (contrat minItems + porte unknown-exposure-inherited) ; héritage partiel (un angle mort supprimé) → REFUSÉ |
| #2 inférée ≠ confirmée | impact potentiel promu « confirmed » avec preuve FABRIQUÉE → REFUSÉ (contrat conditionnel + porte impacts-inherit-edge-states) |
| #3 détecté ≠ vulnérabilité démontrée | champ `vulnerability_score` → REFUSÉ (contrat additionalProperties + porte no-vulnerability-vocabulary sur les noms de champs et les valeurs de classe) |
| #4 priorité calculée ≠ décision validée | priorité arrivant « validated » → REFUSÉ (porte priorities-computed) ; le passage humain légal démontré ; l'assesseur ne peut pas se valider |
| #5 recommandation ≠ migration réalisée | recommendation « accomplished » → REFUSÉ (contrat enum) ; texte migrates-to présent → REFUSÉ (porte recommendations-recommended-only, sondage hors du tableau des portes qui décrit la règle) |

Murs supplémentaires : inventé dans l'exposition → REFUSÉ (exposure-
covers-cbom-assets) ; score falsifié → REFUSÉ (recomputation) ;
CBOM source absent du store → REFUSÉ (« invents its input »).

## 3. Immuabilité et isolation (axes hérités du 78, étendus au 79)

Export canonique → `verify_exported` (contrat + cohérence interne des
cinq murs + stabilité des octets) → `reingest_assessment` dans un
SECOND tenant : mêmes octets → même sha256 → **même id de preuve
content-addressed**, contrat revalidé, document survit verbatim.
Migration store #11 (additive) : table `assessments` (org_id, id,
version). Une organisation rivale ne voit rien (ADR-T005).

## 4. Critères d'acceptation du brief (§5) — exécutés

| Critère | Seuil | Résultat |
|---|---|---|
| Contrat assessment-1.0.0 + exemple | vert | `assessment__reference.json` VALID ; **13/13** exemples au check-all ✓ |
| Six livrables présents et testés | vert | 87 entrées d'exposition / 37 analyses / 18 impacts / PQC symétrique / 37 priorités computed / rapport 5 sections ✓ |
| Cinq murs avec refus démontré chacun | vert | 5 refus exécutés à la démo étape 7 + 10 tests de refus ✓ |
| Rapport 5 sections + limites héritées | vert | angles morts CBOM verbatim + limites d'assesseur ✓ |
| Export → verify → ré-ingestion immuable | vert | même sha, même evidence id, second tenant ✓ |
| Isolation tenant | vert | rival : lecture refusée, listés 0 ✓ |
| Suites existantes (tsf 111, engine 104, cryptomap 44, kb 10, sentinel 77) | toutes vertes | tsf **145/145** (111 + 34 nouveaux), engine 104/104, cryptomap 44/44, kb 10/10, sentinel 77/77 ✓ |
| Démos 74, 77, 78 | 8/8 repassées | 8/8 + 8/8 + 8/8 ✓ |
| Démo 79 | 8/8 par exécution | **8/8** (`qa/chantier79/demo-assessment.json`) ✓ |
| Registre 32 → 34, preuves passantes | vert | **34 composants, 33/33** (self-proof, registry-ops exclu) ✓ |
| Site e2e 109/109 sur build non modifié | vert | repassé sur le dist servi localement, site NON touché ✓ |

## 5. Hors périmètre (respecté)

Le site n'a pas été touché (aucun commit harch-security de contenu
site en dehors de l'état maître) ; Risk Intelligence complète et
Migration Architecture (80), API HTTP (83), exposition site (85),
CI (82), intégration Sentinel au pipeline d'assessment (backlog —
les six livrables n'en dépendent pas).

## 6. Héritage pour le 80

Ce que le 79 donne à l'étage suivant : un assessment qui **sait ce
qu'il ne sait pas** (zones inconnues héritées), dont chaque priorité
est **explicable** (chaîne de facteurs) et **déjà passée ou prête à
passer par le passage humain** (decision_status), et dont les
recommandations sont des propositions — pas des migrations
déclarées. Le 80 (Risk Intelligence / Migration Architecture)
héritera : la frontière entre ce qui est calculé et ce qui est
décidé, la frontière entre impact confirmé et potentiel, et la
frontière entre recommander et réaliser. Les réerves fondatrices
restent les mêmes : rien ici ne prouve un fonctionnement chez un
client réel — les résultats sont bornés aux fixtures et au dataset
de laboratoire.
