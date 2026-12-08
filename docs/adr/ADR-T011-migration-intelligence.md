# ADR-T011 — La couche migration comprend les conséquences et refuse d'exécuter

**Statut** : acceptée (chantier 80, 2026-12-08)
**Contexte** : le verdict fondateur sur la clôture du 79 valide l'étage
assessment comme fondation technique et fixe la frontière suivante :
« passer de l'analyse d'actifs à la compréhension de l'architecture et
des conséquences de sa transformation ». Le fondateur approuve le 80
(Multi-hop Dependency Intelligence & Migration Foundations) avec une
règle explicite : « ne pas construire prématurément un moteur qui
prétend planifier et exécuter toutes les migrations », cinq capacités
attendues (propagation multi-sauts, chemins de dépendance expliqués,
propagation sans promotion, contraintes de migration, fondations de
migration), et une exigence d'héritage : « les scénarios devront
hériter des limites du CBOM et de l'Assessment. Une chaîne comportant
une relation incertaine doit rester explicitement incertaine. »

**Décision** :

1. **La couche migration consomme l'assessment enregistré, jamais le
   CBOM brut directement** : entrée = un document assessment-1.0.0 du
   store (par id), avec son CBOM d'origine. La chaîne 77→78→79→80
   reste stratifiée : découverte → inventaire structuré → analyse →
   compréhension des conséquences. La couche 80 ne ré-observe rien et
   ne ré-analyse rien — elle hérite, y compris les priorités du 79
   (projetées verbatim dans chaque scénario).

2. **La propagation est multi-sauts et bornée, la borne est
   déclarée** : parcours des relations du CBOM (arêtes confirmed/
   inferred seulement — les autres états ne portent pas d'impact,
   exactement comme le 79) jusqu'à `max_depth` (défaut 4, borne
   supérieure 8, consignée dans le document). Un impact au-delà de la
   borne n'est PAS vu et la limite le dit. Les chemins gardés par
   paire sont bornés (8) et les chemins tronqués sont comptés
   (`quality.paths_truncated`), jamais cachés.

3. **« Une chaîne comportant une relation incertaine doit rester
   explicitement incertaine » est une porte machine** : l'état d'un
   chemin = l'état de son maillon le plus faible (`confirmed` seulement
   si tous les hops sont confirmés, sinon `potential` avec
   `inferred_hops ≥ 1`) ; l'état d'une paire (source, impacté) est
   `confirmed` UNIQUEMENT s'il existe un chemin entièrement confirmé —
   une promotion (même avec une preuve fabriquée) est REFUSÉE au record
   gate. L'accumulation de chemins ne fabrique jamais de certitude.

4. **La propagation LIT le graphe, elle n'écrit jamais d'arête** :
   chaque hop cite SA relation réelle du CBOM consommé (identité,
   extrémités, état, preuve ou base au dos) ; un hop citant une relation
   que le CBOM ne porte pas est REFUSÉ. La transitive closure n'est pas
   une nouvelle relation — c'est un chemin explicite, auditable saut
   par saut.

5. **Le 80 ne contredit jamais le 79** : à un saut, les paires du 80
   coïncident avec les impacts de l'assessment consommé (les
   confirmés restent confirmés — jamais rétrogradés) ; une montée
   d'état ne peut venir QUE d'un nouveau chemin entièrement confirmé
   multi-sauts, cité dans `via_paths`. C'est la cohérence
   inter-couches, machine-vérifiée.

6. **Les contraintes de migration sont des observations, pas des
   intuitions** : carte de contraintes VERSIONNÉE avec le moteur
   (exposition nécessitant remplacement, taille sous minimum publié,
   horizon au-delà de la fenêtre CRQS, internes inconnues → aucune
   revendication de compatibilité possible, largeur de coordination
   confirmée, rayon partiellement incertain, standardisation JOSE/PQC
   en attente pour jwt-signature, références dangling, noms non
   mappés, capacité PQC existante, dépendants non évaluables) —
   chacune porte `observed` + `basis`, scope par actif ou estate.

7. **Les fondations de migration sont des PROPOSITIONS traçables,
   jamais des migrations** : un scénario `drafted` par source exposée
   (rayon, contraintes activées, incertitudes héritées, cible
   PROPOSÉE au niveau classe publiée — FIPS 203/204 pour ML-KEM/
   ML-DSA — une famille sans cible publiée n'en reçoit PAS) ; un work
   package `proposed` par scénario (scope confirmé SÉPARÉ du scope
   incertain, actions du vocabulaire versionné, bases citées).
   Aucun vocabulaire d'exécution, aucun `migrates-to`, aucun
   scheduling (81) — et le record gate REFUSE tout package arrivant
   avec un statut d'approbation : l'approbation n'existe que par le
   passage humain.

8. **L'approbation humaine est la seule voie hors de `proposed`** :
   `proposed` → `requires-human-decision` (demande enregistrée,
   `requested_by`) → `approved`/`declined` par un humain
   (`decided_by`, contractuellement requis) — et le moteur ne peut
   JAMAIS setter sa propre proposition. Une approbation est une
   décision métier sur une fondation, jamais une livraison.

9. **L'héritage des limites est triple et verbatim** : les
   `limitations` du rapport portent les angles morts du CBOM consommé
   ET les cinq limites de méthode de l'assesseur 79 ET les six limites
   propres du moteur 80 (profondeur bornée, chemins tronqués comptés,
   propagation-lecture-sans-découverte, fondations-sans-exécution,
   cibles-au-niveau-classe, pas de contexte client). Chaque scénario
   porte en plus SES incertitudes héritées — un scénario au rayon
   incertain sans incertitude déclarée est REFUSÉ.

10. **Immuabilité et isolation héritées du 79** : export canonique →
    verify (contrat + cohérence interne des murs + stabilité des
    octets) → ré-ingestion inter-tenant — mêmes octets, même id de
    preuve content-addressed ; une organisation rivale ne voit rien
    (ADR-T005). Store migration 12 (table `migrations`, tenant-scopée,
    index assessment_id).

**Conséquences** :

- Nouveau module `tsf.migration` (moteur versionné
  `migration-intelligence-1.0.0`), contrat `migration-1.0.0` +
  exemple de référence, neuf portes anti-confusion exécutables et
  testées par des refus démontrés, passage humain des packages.
- Le registre passe à 37 composants (migration-contract,
  migration-propagation, migration-foundations), preuves exécutables
  passantes.
- Ce que le 80 NE prouve PAS (consigné) : le fonctionnement chez un
  client réel — les résultats restent bornés aux fixtures et au
  dataset de laboratoire (réserve fondatrice, conservée) ; les
  dépendances multi-sauts d'une organisation complexe réelle restent
  à confronter (verdict 79, §5.3) ; l'ordre des priorités calculées
  vs les priorités métier d'une entreprise reste à éprouver.
- Hors périmètre : orchestration et exécution (81), API HTTP (83),
  exposition site (85), CI (82), cibles d'implémentation précises
  (version d'algorithme, paramètres, bibliothèque). Le site n'est pas
  touché.
