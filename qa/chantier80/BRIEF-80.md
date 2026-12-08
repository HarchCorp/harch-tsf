# Brief de transition — Chantier 80 : Multi-hop Dependency Intelligence & Migration Foundations

> **Origine du mandat.** Écrit à l'OUVERTURE du 80, avant exécution ; le
> rapport viendra le citer. Le fondateur a rendu son verdict le 2026-12-08
> sur le 79 : « 79 est une bonne clôture technique et une progression
> majeure vers le produit commercial. Mais il reste une frontière à
> franchir : démontrer que les conclusions sont pertinentes sur des
> environnements d'entreprise réels. » Sur le 80 : « Je suis favorable à
> la prochaine étape : Multi-hop Dependency Intelligence & Migration
> Foundations. Mais je fixerais une règle : ne pas construire
> prématurément un moteur qui prétend planifier et exécuter toutes les
> migrations. » Le verdict EST le mandat ci-dessous.

**Mandat** (programme 73–86, couche 5 du blueprint — Migration
Intelligence) : démontrer qu'Harch sait comprendre **les conséquences
d'une transformation cryptographique sur une architecture entière** —
pas un scanner de plus, pas un générateur de rapports de plus. Le
fondateur : « Je ne chercherais pas à maximiser le nombre de
fonctionnalités du 80. Je chercherais à démontrer qu'Harch sait
comprendre les conséquences d'une transformation cryptographique sur
une architecture entière. »

## 1. Baseline vérifiée (fin du chantier 79 — référence de départ)

Vérifiée par exécution à l'ouverture du 80 (gouvernance) :

- **harch-tsf** : HEAD local = HEAD distant `3ab3c4a` (master), PGP
  signé, GitHub **Verified (reason: valid)** — l'écart apparent était
  un bug de l'instrument de vérification (l'endpoint `/commits/{ref}`
  renvoie `verification: null` ; l'endpoint bas niveau
  `/git/commits/{sha}` porte la vraie réponse). Instrument corrigé
  avant exécution. 145/145 pytest, démo 79 8/8, registre **34
  composants / 33 preuves passantes** + le vérificateur (le 34e
  composant EST le vérificateur — sa preuve, c'est l'exécution du
  reste).
- **harch-security** : HEAD local = HEAD distant `4d59a5f` (main), PGP
  signé, Verified (reason: valid), MASTER_ECOSYSTEM_STATE.md session 27
  consignée.
- **Site harchsecurity.tech** : vivant, NON TOUCHÉ pendant le 80
  (l'e2e 109/109 sera repassé sur le build non modifié servi
  localement).
- Assessment de référence : `asm_*` — 87 actifs évalués (28
  quantum-exposed, 5 legacy-deprecated, 2 PQC-present, 14
  quantum-safe, 4 unclassified, 34 not-assessable), 27 zones inconnues
  héritées, 18 impacts one-hop (17 confirmés + 1 potentiel), 37
  priorités toutes `computed`.

## 2. Livrables attendus du 80 (les cinq capacités du fondateur)

| # | Axe | Résultat attendu (le tableau du verdict, intégralement) |
|---|---|---|
| 1 | **Multi-hop propagation** | Identifier les impacts indirects à plusieurs niveaux — le rayon d'explosion d'une transformation, saut par saut, pas seulement les voisins immédiats du 79. |
| 2 | **Dependency paths** | Expliquer chaque chemin avec ses preuves et états — chaque saut cite SA relation du CBOM (identité, état, preuve ou base) ; un chemin n'est jamais une flèche anonyme. |
| 3 | **Impact propagation** | Propager les risques sans transformer les inférences en certitudes — l'état d'un impact dérive de l'état de ses chemins : confirmé seulement s'il existe un chemin ENTIÈREMENT confirmé. |
| 4 | **Migration constraints** | Identifier les contraintes techniques et incompatibilités — chaque contrainte dérivée d'un fait observé (exposition, taille, horizon, internes inconnues, références non résolues, standardisation manquante) avec sa base. |
| 5 | **Migration foundations** | Construire des scénarios et des work packages, sans prétendre les avoir exécutés — des FONDATIONS : cibles proposées au niveau classe publiée, découpage proposé, statuts drafted/proposed, passage humain requis pour toute approbation. |

## 3. Les confusions interdites — murs exécutables (le cœur du 80)

La règle du fondateur : « les scénarios devront hériter des limites du
CBOM et de l'Assessment. Une chaîne comportant une relation incertaine
doit rester explicitement incertaine. »

| Confusion interdite | Porte exécutable |
|---|---|
| Une chaîne avec une relation incertaine devient « certaine » | L'état d'un chemin = l'état de son maillon le plus faible : `confirmed` seulement si TOUS les hops sont confirmés, sinon `potential` avec `inferred_hops ≥ 1` ; l'état d'un impact = confirmé seulement s'il existe un chemin entièrement confirmé — une promotion est REFUSÉE au record gate, même avec une preuve fabriquée. |
| La propagation fabrique des relations | Chaque hop cite une relation RÉELLE du CBOM consommé (identité, état, preuve au dos) — la propagation est une LECTURE du graphe, jamais une écriture ; un hop inventé est REFUSÉ. |
| Un scénario / un work package = une migration réalisée | Statuts `drafted` / `proposed` à la naissance ; aucun vocabulaire d'exécution ; le record gate REFUSE tout statut d'approbation sans passage humain ; aucun `migrates-to` n'est jamais émis (une cible PROPOSÉE au niveau classe publiée n'est pas une migration accomplie). |
| Les limites ne se transmettent pas | Les limitations du document héritent VERBATIM les angles morts du CBOM ET les limites de méthode de l'Assessment (les deux couches consommées) PLUS les propres limites du moteur 80 — un document aux limites vidées est REFUSÉ. |
| Le 80 contredit le 79 | À un saut, les impacts du 80 coïncident exactement avec les impacts de l'assessment consommé (les mêmes paires, les mêmes états) ; le 80 consomme l'assessment ENREGISTRÉ, il ne ré-observe rien. |
| Un scénario au rayon incertain se présente comme certain | Chaque scénario porte SES incertitudes héritées (chemins dégradés, angles morts concernés) ; un scénario sans incertitude déclarée alors que son rayon contient du potentiel est REFUSÉ. |

## 4. Discipline héritée (les règles des verdicts 77–79, non négociables)

1. Pas de données inventées — chaque hop, contrainte et action cite sa
   base observée dans le CBOM ou l'assessment consommé.
2. Pas de couverture exagérée — le moteur 80 déclare SES limites
   (profondeur bornée, chemins tronqués comptés, propagation = lecture
   sans découverte) en plus des limites héritées.
3. Pas de relations présentées comme certaines sans preuve.
4. Pas de migration déclarée accomplie parce qu'un plan existe — et
   pas de moteur qui planifie et exécute : l'orchestration est 81+.
5. Les résultats restent bornés aux **fixtures et au dataset de
   laboratoire** : le 80 ne prouve pas le fonctionnement chez un client
   réel (réserve fondatrice conservée) ; les dépendances multi-sauts
   d'une organisation complexe réelle restent à confronter.

## 5. Critères d'acceptation

| Critère | Seuil |
|---|---|
| Contrat `migration-1.0.0` validé + exemple | vert au check-all examples/ |
| Cinq capacités (§2) présentes et testées | vert |
| Six murs (§3) exécutés — chacun avec un refus démontré | vert |
| Impacts multi-sauts (≥ 2 sauts) réellement présents sur l'estate de référence | vert |
| Chemins explicites : chaque hop = relation réelle + état + preuve | vert |
| Cohérence depth-1 avec les impacts de l'assessment consommé | vert |
| Passage humain des work packages (proposed → approved par le fondateur ; le moteur REFUSÉ) | vert |
| Export → verify → ré-ingestion immuable + isolation tenant | vert |
| Suites existantes (tsf 145, engine 104, cryptomap 44, kb 10, sentinel 77) | toutes vertes |
| Démos 74, 77, 78, 79 | 8/8 repassées |
| Démo 80 | 8/8 par exécution |
| Registre mis à jour | 34 → 37 composants, preuves passantes |
| Site e2e | 109/109 repassés sur build non modifié servi localement |

## 6. Hors périmètre 80

Moteur d'exécution ou d'orchestration de migrations (81), scheduling
de work packages (81), cibles d'implémentation précises (version
d'algorithme, paramètres, bibliothèque) — les cibles restent au
niveau classe publiée, API HTTP (83), UI, exposition au site (85), CI
(82), validation client réel (86). **Le SITE n'est pas touché.**

## 7. Note sécurité (règle réaffirmée)

Le PAT du fondateur entre uniquement par fichier local jamais imprimé
(`/home/z/my-project/.git-pat`, permissions 600). Commits signés
Vitalcheffe `<amineharchelkorane5@gmail.com>`, `Verified` sur GitHub.
