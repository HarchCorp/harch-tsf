# Brief de transition — Chantier 81 : Orchestration (gouvernance de transformation)

> **Origine du mandat.** Écrit à l'OUVERTURE du 81, avant exécution ; le
> rapport viendra le citer. Le fondateur a rendu son verdict le 2026-12-08
> sur le 80 : « 80 validé comme fondation technique de l'intelligence
> multi-sauts et de la préparation à la migration. » Sur le 81 : « Je suis
> favorable à l'Orchestration, mais je ne voudrais pas que le 81 devienne
> un moteur d'exécution de migrations. » Le verdict EST le mandat ci-dessous.

**Mandat** (programme 73–86, couche 6 du blueprint — Orchestration) :
**transformer des packages de migration proposés en programmes de travail
gouvernés, approuvables, ordonnés et vérifiables.** La recommandation
stratégique du fondateur : « faire du 81 le chantier de la gouvernance de
transformation, pas celui de l'automatisation aveugle. »

## 1. Baseline vérifiée (fin du chantier 80 — référence de départ)

Vérifiée par exécution à l'ouverture du 81 (gouvernance, instrument bas
niveau `/git/commits` — l'instrument exact) :

- **harch-tsf** : HEAD local = HEAD distant `21a4399` (master), PGP signé,
  GitHub **Verified (reason: valid)**.
- **harch-security** : HEAD distant `2823ce4` (main, session 28 consignée —
  clôture 80), le clone local était en retard et a été synchronisé
  (fast-forward) avant toute écriture.
- Baselines repassées avant toute écriture : tsf **177/177**, démos
  74/77/78/79/80 **8/8** chacune, exemples **14/14** VALID, registre
  **36/36** preuves passantes, engine 104/104, cryptomap 44/44, kb sync
  10/10, sentinel 77/77, batterie site verte (build OK, e2e 37/37, api
  43/43, kb sync OK) sur le site NON TOUCHÉ.
- Migration de référence : `mig_*` — 37 sources propagées, 59 paires
  impactées (58 confirmées, 1 potentielle), 173 chemins, 69 contraintes,
  37 scénarios `drafted` + 37 packages `proposed`.

## 2. Livrables attendus du 81 (les cinq capacités du fondateur)

| # | Capacité | Ce qu'elle doit démontrer |
|---|---|---|
| 1 | **Package governance** | Cycle de vie contrôlé des packages — chaque package gouverné porte son statut de gouvernance, son journal de décisions et son empreinte de périmètre. |
| 2 | **Approval workflow** | Approbations humaines explicites et traçables — chaque décision enregistre un auteur, une date, un motif et une référence au périmètre concerné. |
| 3 | **Dependency-aware scheduling** | Ordonnancement respectant les dépendances — les positions dérivent des arêtes de propagation (rayon d'explosion) et des partages de périmètre ; les cycles de coordination sont détectés et DÉCLARÉS, jamais silencieusement cassés. |
| 4 | **Execution readiness** | Vérification des préconditions et blocages — la disponibilité est RECALCULÉE depuis les données consommées (approbation valide, périmètre certain, standardisation, internes, dépendants évaluables, amont réglé) ; un package bloqué n'est JAMAIS présenté comme prêt. |
| 5 | **Verification & evidence** | Vérification des résultats et conservation des preuves — les valeurs déclarées (périmètre, ordonnancement, disponibilité, empreintes) sont vérifiées par RECALCUL indépendant des déclarations ; l'export est une preuve content-addressed immuable et ré-ingestible. |

## 3. Les règles non négociables (le fondateur, verbatim) — murs exécutables

| # | Règle fondateur | Porte exécutable |
|---|---|---|
| 1 | « Un package proposé ne devient jamais approuvé automatiquement. » | À l'enregistrement, tout package gouverné arrive `proposed` avec journal vide — un doc arrivant réglé est REFUSÉ ; l'approbation n'existe que par le passage humain (demande → règlement) ; le moteur ne peut JAMAIS régler sa propre proposition. |
| 2 | « Une approbation ne signifie pas qu'une opération a été exécutée. » | Zéro vocabulaire d'exécution (`executed`, `completed`, `accomplished`, `in-progress`, `migrates-to`, `execution-authorization`) — un doc qui en porte est REFUSÉ. |
| 3 | « Un package bloqué ne peut pas être présenté comme prêt. » | La disponibilité déclarée doit coïncider avec la disponibilité RECALCULÉE depuis les préconditions et blocages — un package bloqué déclaré prêt est REFUSÉ. |
| 4 | « Une modification de périmètre doit invalider ou réévaluer les validations concernées. » | Chaque approbation est bornée à une empreinte de périmètre ; toute dérive détectée à la réévaluation marque la décision `stale` avec l'ancien et le nouveau périmètre cités — un doc qui cache la péremption est REFUSÉ. |
| 5 | « Chaque décision doit avoir un auteur, une date, un motif et une référence au périmètre concerné. » | Toute entrée de journal incomplète (auteur, date, motif ou référence de périmètre manquant) est REFUSÉE ; le règlement sans motif est REFUSÉ. |
| 6 | « Une exécution réelle devra disposer de ses propres autorisations et contrôles, distincts de l'approbation du plan. » | La couche ne porte AUCUNE autorisation d'exécution — et le document DOIT le déclarer comme limite propre (`no-execution-authority`) ; une doc sans cette limite déclarée est REFUSÉ. |
| 7 | « Les preuves de vérification doivent être indépendantes de la simple déclaration de réussite de l'opération. » | Le tableau `verifications` recompte périmètre/ordonnancement/disponibilité/empreintes depuis les données sources et les compare aux valeurs déclarées — une divergence est REFUSÉE. |

Plus le mur d'héritage (discipline 78/79/80 étendue) : les limitations
héritent QUADRUPLE verbatim — angles morts du CBOM + limites de méthode de
l'assesseur 79 + limites du moteur 80 + limites propres du moteur 81 — un
document aux limites vidées est REFUSÉ.

## 4. Le cas de test exigé par le fondateur (à exécuter, pas à narrer)

> « Un package approuvé dont une dépendance change ensuite. Le système
> doit détecter que l'approbation initiale ne suffit potentiellement plus. »

Exécution attendue : approuver un package (passage humain complet) →
faire changer une dépendance de l'estate (nouvelle relation confirmée →
nouveau CBOM → nouvel assessment → nouvelle migration) → réévaluer le
programme → le système détecte la dérive de périmètre, marque l'approbation
`stale` avec l'ancien et le nouveau périmètres cités, repasse la
disponibilité à bloquée — et REFUSE tout document qui présenterait
l'approbation périmée comme suffisante.

## 5. Discipline héritée (les règles des verdicts 77–80, non négociables)

1. Pas de données inventées — chaque arête d'ordonnancement, chaque
   précondition et chaque entrée de journal cite sa base dans la migration
   consommée (la couche est stratifiée : 77 → 78 → 79 → 80 → 81, elle
   hérite, elle ne ré-observe rien).
2. Pas de couverture exagérée — le moteur 81 déclare SES limites
   (ordonnancement sans exécution, disponibilité sans autorisation,
   approbation bornée au périmètre enregistré, détection de dérive bornée
   aux documents enregistrés, pas d'estate vivant, pas de contexte client)
   en plus des limites héritées.
3. Les réserves fondatrices sur le 80 restent consignées : la borne de
   profondeur quatre sauts est déclarée, pas démontrée sur des graphes
   réels plus vastes ; les 69 contraintes ne sont pas une validation de
   compatibilité réelle ; les cibles PQC restent des propositions — les
   trois réserves voyagent dans les limitations.
4. Un plan approuvé n'est pas une migration réalisée — et un programme
   ordonné n'est pas un calendrier d'exécution : le 81 ne planifie ni
   n'exécute rien.
5. Les résultats restent bornés aux **fixtures et au dataset de
   laboratoire** : le 81 ne prouve pas un workflow de gouvernance chez un
   client réel (réserve fondatrice, conservée).

## 6. Note stratégique du fondateur (direction, pas périmètre du 81)

« Il manque encore une démonstration essentielle : un utilisateur
professionnel doit pouvoir comprendre son problème, examiner les preuves,
prendre des décisions et suivre son programme de transformation dans une
expérience produit cohérente. » — Le présent chantier y prépare
le substrat SANS construire de dashboard générique : le document
d'orchestration est conçu comme un **programme de travail lisible** (par
package : titre, périmètre, ce qui le bloque et pourquoi, décisions avec
motifs), la matière première du parcours produit des chantiers suivants.

## 7. Critères d'acceptation

| Critère | Seuil |
|---|---|
| Contrat `orchestration-1.0.0` validé + exemple | vert au check-all examples/ |
| Cinq capacités (§2) présentes et testées | vert |
| Les huit murs (§3 + héritage) exécutés — chacun avec un refus démontré | vert |
| Le cas de test fondateur (§4) exécuté : approbation → dépendance changée → stale détecté | vert |
| Passage humain des packages gouvernés (demande → règlement par le fondateur ; le moteur REFUSÉ) | vert |
| Ordonnancement : positions respectant les arêtes, cycles détectés et déclarés, déterministe | vert |
| Export → verify → ré-ingestion immuable + isolation tenant | vert |
| Suites existantes (tsf 177, engine 104, cryptomap 44, kb 10, sentinel 77) | toutes vertes |
| Démos 74, 77, 78, 79, 80 | 8/8 repassées |
| Démo 81 | 8/8 par exécution |
| Registre mis à jour (conversion du placeholder + composants réels) | preuves passantes |
| Site e2e / batterie | vertes sur build non modifié servi localement |

## 8. Hors périmètre 81

Moteur d'exécution de migrations, autorisations d'exécution, calendrier ou
réservation de fenêtres, API HTTP (83), UI/dashboard générique, exposition
site (85), CI (82), validation client réel (86). **Le SITE n'est pas
touché.** Rien n'est exécuté : le programme organise des décisions, des
vérifications et un ordre — c'est tout.

## 9. Note sécurité (règle réaffirmée)

Le PAT du fondateur entre uniquement par fichier local jamais imprimé
(`/home/z/my-project/.git-pat`, permissions 600). Commits signés
Vitalcheffe `<amineharchelkorane5@gmail.com>`, `Verified` sur GitHub.
