# ADR-T010 — L'assessment analyse et refuse de conclure à la place du client

**Statut** : acceptée (chantier 79, 2026-12-08)
**Contexte** : le verdict fondateur sur la clôture du 78 valide l'étage
intelligence mais exige la frontière suivante : « le 79 doit franchir une
nouvelle frontière : passer de “voici ce que nous avons découvert” à
“voici ce que cela signifie pour votre organisation, pourquoi cela
compte et ce qu'il faudrait faire ensuite” ». L'assessment doit devenir
« un véritable processus d'analyse et de décision, pas un simple rapport
généré à partir du CBOM ». Le fondateur a listé SIX transformations
(exposition, risque, dépendances, préparation PQC, priorisation
justifiée, rapport d'assessment) et CINQ confusions interdites —
découverte manquante ≠ absence d'exposition ; relation inférée ≠
dépendance confirmée ; algorithme détecté ≠ vulnérabilité démontrée ;
priorité calculée ≠ décision métier validée ; recommandation de migration
≠ migration réalisée.

**Décision** :

1. **L'assessment consomme le CBOM enregistré, jamais la découverte
   brute** : entrée = un document cbom-1.0.0 du store (par id). La
   chaîne 77→78→79 reste stratifiée : découverte → inventaire
   structuré → analyse. L'assessment ne ré-observe rien — il hérite.

2. **Le contrat `assessment-1.0.0` porte les six livrables du
   fondateur** : `exposure` (par actif, avec classe d'exposure
   VERSIONNÉE), `risk` (facteurs traçables, chacun avec `asset_id` +
   base d'observation), `dependencies` (impact propagé avec états),
   `pqc_readiness` (capacités + contraintes, symétrique),
   `priorities` (score déterministe + justification en chaîne de
   facteurs + `decision_status`), et le `report` en cinq sections
   OBLIGATOIRES (conclusions, evidence, limitations, uncertainties,
   recommendations).

3. **Les classes d'exposition sont une carte versionnée
   (`ASSESSOR_VERSION`), pas une intuition** : quantum-exposed /
   legacy-deprecated / quantum-resistant-present / quantum-safe /
   unclassified — fondée sur la famille fonctionnelle du CBOM
   (normalisation 78), alignée sur les catégories publiées de NIST IR
   8547. Une famille hors carte reste `unclassified` et est comptée —
   jamais devinée.

4. **« Absence de découverte ≠ absence d'exposition » est une porte** :
   le document d'assessment porte une zone `unknown_exposure` HÉRITÉE
   des angles morts du CBOM consommé (chacun cité par son origine) ; un
   assessment qui supprime cette zone ou la déclare vide sans que le
   CBOM source soit aveugle est REFUSÉ. Les actifs non découverts ne
   sont jamais comptés « non exposés ».

5. **La propagation d'impact hérite les états des relations** : sur
   arête confirmée, l'impact est `confirmed` avec l'evidence_ref de
   l'arête au dos ; sur arête inférée, l'impact est `potential` avec la
   base de la dérivation — une propagation potentielle promue
   « confirmed » (même avec une preuve fabriquée) est REFUSÉE (porte
   machine, miroir de la porte `derived_promoted` du 78).

6. **Aucun actif ne porte de champ « vulnérabilité »** : la classe
   d'exposition est la propriété PUBLIÉE de l'algorithme (quantum-
   exposed pour les familles à clef publique, etc.) — pas un exploit
   démontré chez le client. Le vocabulaire du rapport dit « exposition
   », jamais « vulnérabilité confirmée ».

7. **Toute priorité naît `decision_status: "computed"`** : le score est
   une fonction pure des facteurs (déterministe, ordre total par
   (score, id) — same input, same queue). Passer à « validated » exige
   le passage humain du states ladder (requires-human-validation) —
   une priorité computée directement « validated » est REFUSÉE.

8. **Les recommandations portent `status: "recommended"`, et le 79
   n'émet AUCUN `migrates-to`** (l'étage migration 80 n'existe pas) :
   une recommandation « accomplished »/« planned » parce qu'un plan
   existe est REFUSÉE. Les recommandations héritent les mêmes états
   d'honnêteté que le reste de l'écosystème.

9. **Le rapport porte `limitations` HÉRITÉES + propres** : les angles
   morts du CBOM consommé sont cités dedans (l'assessment connaît ses
   angles morts, miroir du 78), PLUS les limites de méthode de
   l'assesseur (carte bornée, score déterministe borné aux facteurs
   observés, aucun contexte client réel). Les `uncertainties`
   énumèrent les zones unknown-exposure et les dépendances potentielles.

10. **Immuabilité et isolation héritées du 78** : export canonique →
    verify (contrat + cohérence interne + stabilité des octets) →
    ré-ingestion inter-tenant — mêmes octets, même id de preuve ; une
    organisation rivale ne voit rien (ADR-T005).

**Conséquences** :

- Nouveau module `tsf.assessment` (assesseur versionné), contrat
  `assessment-1.0.0` + exemple, cinq portes anti-confusion exécutables
  et testées par des refus démontrés.
- Le registre passe à 34 composants (assessment-contract,
  assessment-layer), preuves exécutables passantes.
- Ce que le 79 NE prouve PAS (consigné) : le fonctionnement chez un
  client réel — les résultats restent bornés aux fixtures et au dataset
  de laboratoire (réserve fondatrice du verdict 78, conservée).
- Hors périmètre : Risk Intelligence complète et Migration
  Architecture (80), API HTTP (83), exposition site (85), CI (82),
  intégration Sentinel au pipeline (backlog — les six livrables n'en
  dépendent pas). Le site n'est pas touché.
