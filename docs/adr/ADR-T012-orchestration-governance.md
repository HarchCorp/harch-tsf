# ADR-T012 — L'orchestration gouverne la transformation et n'exécute rien

**Statut** : acceptée (chantier 81, 2026-12-08)
**Contexte** : le verdict fondateur sur la clôture du 80 valide la couche
multi-sauts comme fondation technique (« le système ne se contente plus
d'identifier les actifs et leurs risques ; il commence à comprendre comment
une transformation cryptographique pourrait affecter une architecture
entière ») et approuve le 81 (Orchestration) avec une distinction
explicite : « je ne voudrais pas que le 81 devienne un moteur d'exécution
de migrations ». L'objectif fixé : « transformer des packages de migration
proposés en programmes de travail gouvernés, approuvables, ordonnés et
vérifiables », cinq capacités (gouvernance des packages, workflow
d'approbation, ordonnancement respectant les dépendances, disponibilité
d'exécution, vérification et preuves), sept règles non négociables, et un
cas de test exigeé : « un package approuvé dont une dépendance change
ensuite — le système doit détecter que l'approbation initiale ne suffit
potentiellement plus ».

**Décision** :

1. **La couche orchestration consomme la migration enregistrée, jamais les
   couches en dessous directement** : entrée = un document
   migration-1.0.0 du store (par id), avec son assessment et son CBOM
   d'origine cités. La chaîne 77→78→79→80→81 reste stratifiée : chaque
   arête d'ordonnancement, précondition et blocage cite sa base dans la
   migration consommée. La couche 81 ne ré-observe rien, ne ré-analyse
   rien, ne ré-agrandit rien — elle organise des décisions sur des
   fondations déjà enregistrées.

2. **Le programme de travail est un document d'identité propre** :
   `orchestration-1.0.0`, un package gouverné par work package de la
   migration consommée. Chaque package gouverné porte : le périmètre
   confirmé et incertain VERBATIM du package 80, la priorité héritée du
   79 via le 80 (VERBATIM), le statut 80 en `inherited_status`
   (transparence), une **empreinte de périmètre** (sha256 du périmètre
   trié — la matière du détecteur de dérive), un statut de gouvernance, et
   un **journal de décisions** (chaque entrée : auteur, date, motif,
   référence de périmètre — la règle 5 rendue contractuelle).

3. **La gouvernance commence à `proposed`, même si le 80 avait déjà
   réglé le package** : l'approbation du 80 règle la *fondation* (le
   package vaut-il d'être gouverné ?) ; l'approbation du 81 gouverne le
   *programme* (le travail ordonné, vérifié, prêt ?). Ce sont deux objets
   de gouvernance distincts, et la règle fondateur « un package proposé ne
   devient jamais approuvé automatiquement » interdit l'héritage
   automatique d'une approbation : la gouvernance du programme exige son
   propre passage humain complet (auteur, date, motif, périmètre).

4. **L'ordonnancement respecte les dépendances AVANT la priorité, et les
   cycles sont déclarés** : arêtes dures (la source du package B est dans
   le rayon d'explosion de la source du package A — l'état de l'arête,
   confirmée ou potentielle, est portée), arêtes de coordination (partage
   de périmètre confirmé, orientées par priorité héritée, ignorées quand
   une arête dure existe déjà entre les deux). Les composantes
   fortement connexes (rayons mutuellement enchevêtrés) sont des **groupes
   de coordination** : détectés, comptés, déclarés avec leurs arêtes —
   jamais silencieusement cassés. L'ordre est déterministe (fonction pure
   de la migration consommée) ; la priorité n'ordonne que ce que les
   dépendances laissent libre. L'ordonnancement est un ORDRE de
   coordination, pas un calendrier : aucune date, fenêtre ou réservation
   n'existe à cette couche.

5. **La disponibilité d'exécution est une vérification de préconditions,
   pas une autorisation** : `ready` / `pending-approval` / `blocked` /
   `declined`, recalculée depuis les données consommées — approbation
   humaine valide (non périmée), périmètre certain (les scopes incertains
   du 80 restent bloquants), standardisation en attente, internes
   inconnues, dépendants non évaluables, amont non réglé. Chaque
   blocage porte son code d'un vocabulaire versionné et sa base citée.
   Un package bloqué n'est JAMAIS présenté comme prêt (règle 3) : la
   disponibilité déclarée doit coïncider avec la disponibilité recalculée —
   une divergence est REFUSÉE aux portes.

6. **L'approbation est bornée à l'empreinte du périmètre enregistré, et
   la dérive la périm** (le cas de test fondateur) : quand une dépendance
   de l'estate change — nouvelle relation confirmée → nouveau CBOM →
   nouvel assessment → nouvelle migration — la réévaluation du programme
   rapproche chaque empreinte enregistrée au périmètre courant de la
   nouvelle migration (rapprochement par source). Toute dérive : le
   périmètre du package gouverné est mis à jour, l'entrée de journal
   `scope-drift` cite l'ancien et le nouveau, et **toute décision réglée
   sur l'ancien périmètre devient `stale`** — la disponibilité retombe à
   bloquée. Le système ne ré-approve JAMAIS automatiquement : la
   ré-approbation repasse par le passage humain, contre la nouvelle
   empreinte. Un document qui présente une approbation dérivée comme
   suffisante est REFUSÉ aux portes (l'empreinte du règlement ≠
   l'empreinte courante ⇒ `stale` obligatoire).

7. **La couche ne confère AUCUNE autorisation d'exécution — et le dit** :
   zéro vocabulaire d'exécution (contrat + portes), et la limite propre
   `no-execution-authority` est REQUISE dans les limitations du rapport —
   un document d'orchestration sans cette limite déclarée est REFUSÉ. Une
   exécution réelle exigerait ses propres autorisations et contrôles
   (règle 6) : cette couche n'en fournit aucun, et rien n'est exécuté
   nulle part.

8. **La vérification est indépendante des déclarations** : le tableau
   `verifications` recompte depuis les sources (fidélité des périmètres au
   package 80, respect des arêtes par l'ordre, disponibilité recalculée,
   complétude des journaux, cohérence des empreintes) et compare aux
   valeurs déclarées — une divergence est REFUSÉE. La preuve du document
   est content-addressed (export canonique → sha256 → id de preuve),
   vérifiable depuis les seuls octets et ré-ingestible immuablement dans
   un second tenant (règle 7 : la preuve ne dépend pas de la déclaration).

9. **L'héritage des limites est quadruple et verbatim** : angles morts du
   CBOM + limites de méthode de l'assesseur 79 + limites du moteur 80 +
   limites propres du moteur 81 (ordonnancement-sans-exécution,
   disponibilité-sans-autorisation, approbation bornée au périmètre,
   détection de dérive bornée aux documents enregistrés — pas d'estate
   vivant, ordonnancement borné au programme enregistré, pas de contexte
   client). Les trois réserves fondatrices sur le 80 voyagent aussi :
   borne de profondeur déclarée non démontrée sur graphes réels,
   contraintes ≠ validation de compatibilité réelle, cibles = classes
   publiées.

10. **Store migration 13** : table `orchestrations` (tenant-scopée,
    index migration_id), additive — le reste du store inchangé.

**Conséquences** :

- Nouveau module `tsf.orchestration` (moteur versionné
  `orchestration-1.0.0`), contrat `orchestration-1.0.0` + exemple de
  référence, huit murs anti-confusion exécutables et testés par des
  refus démontrés, passages humains (demande → règlement), réévaluation
  avec détection de dérive, immuabilité export→ré-ingestion et isolation
  tenant.
- Le registre convertit le placeholder `migration-orchestration` en
  composant réel + `orchestration-contract` + `orchestration-governance`
  (36 → 38 composants), preuves exécutables passantes.
- Le document est conçu comme un **programme de travail lisible** (par
  package : titre, périmètre, ce qui bloque et pourquoi, décisions avec
  motifs) — le substrat du parcours produit cohérent que le fondateur
  demande, sans construire de dashboard générique.
- Ce que le 81 NE prouve PAS (consigné) : aucun workflow de gouvernance
  chez un client réel ; l'ordonnancement n'est démontré que sur l'état
  de laboratoire ; la détection de dérive ne voit que les documents
  enregistrés (une dépendance que personne n'enregistre n'est pas vue) ;
  la pertinence métier des blocages reste à confronter.
- Hors périmètre : exécution (jamais), API HTTP (83), UI (85), CI (82),
  validation client réel (86). Le site n'est pas touché.
