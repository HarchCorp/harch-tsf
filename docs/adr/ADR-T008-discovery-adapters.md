# ADR-T008 — Les adaptateurs de découverte déclarent ce qu'ils ne voient pas

**Statut** : acceptée (chantier 77, 2026-12-08)
**Contexte** : le mandat du fondateur pour le 77 est précis : Harch doit
découvrir des actifs cryptographiques dans un périmètre autorisé,
produire des observations vérifiables, expliquer les limites de
couverture et transmettre des résultats traçables au TSF — et « il ne
doit pas transformer un scanner de code en prétendu système de
découverte universelle ». La fondation 74 avait la provenance et le
store ; il manquait la couche source (code, configs, dépendances) et
l'honnêteté exécutable sur la couverture.

**Décision** :

1. **Un adaptateur EST sa déclaration** (`discovery-adapter-1.0.0`) :
   kind, version, formats d'entrée, `sees` (ce qu'il voit) et
   `does_not_see` (ce qu'il ne voit pas — **minimum 1, refusé par le
   contrat**). Un adaptateur sans limite déclarée est INVALIDE : c'est
   la règle fondatrice du chantier rendue exécutable, pas une
   recommandation.

2. **Pas de run sans énoncé de couverture** (`coverage-statement-1.0.0`) :
   `tsf.discovery.record_run` REFUSE un run `source.kind=adapter|import`
   sans son énoncé — validé, lié (`run_id`, `adapter_id`). L'énoncé
   porte le manifeste par fichier (sha256), les fichiers sautés avec
   raison (jamais de silence), et les limites héritées de la
   déclaration. Le contrat `discovery-run` passe en v1.1.0 (additif :
   `adapter_id`, `coverage` requise pour les runs d'adaptateur ;
   `adapter-findings` rejoint les kinds d'outputs).

3. **Le périmètre est une porte, pas une intention** :
   `check_perimeter` refuse tout chemin hors du scope autorisé de
   l'engagement AVANT de lire un octet, et refuse un engagement non
   accordé ou à scope vide. L'autorisation reste first-class
   (engagement-1.1) : pas de découverte hors périmètre accordé, jamais.

4. **Les états restent honnêtes par source** : les trouvailles du
   source-code sont `inferred` avec confiance par contexte (détecteur,
   jamais `confirmed`) ; les directives de configuration et les
   dépendances sont `declared` (le fichier est écrit par le client).
   La promotion reste réservée au passage par preuve (ADR-T002).

5. **Le code-source : analyse contextuelle, pas du grep**
   (`adapter-source-code-1.0.0`, `lexical-context-analysis-v1`) :
   chaque ligne est classée code / import / config-literal / comment
   (avec suivi des blocs /* */ en C-style). Une mention d'algorithme
   dans un commentaire est comptée mais N'EST JAMAIS une trouvaille
   d'usage. Les littéraux de paramètres sont extraits (`key_size=2048`,
   `modulusLength`, `'AES-256-GCM'`), les imports sont suivis (import ≠
   usage), et chaque trouvaille porte la confiance de son contexte. Les
   limites sont déclarées : pas de dataflow, pas de résolution
   inter-fichiers, pas d'élimination de code mort, pas de sémantique.

6. **Déclaré ≠ négocié** : `adapter-tls-config` et
   `adapter-ssh-config` lisent la configuration DÉCLARÉE (nginx,
   Apache, sshd_config) — distincts du handshake live du moteur
   (deux provenances, deux faits, jamais confondus). `adapter-lockfiles`
   parse le manifest ENTIER (pas de filtrage silencieux de l'entrée) ;
   la pertinence cryptographique vient d'une carte explicite versionnée,
   et les dépendances non-crypto ne deviennent JAMAIS des actifs
   cryptographiques par invention.

7. **Fingerprints du 74 étendus aux sources non-moteur** : chaque run
   d'adaptateur porte `fingerprint` (hash des entrées,
   `ingest.fingerprint_inputs`), version d'adaptateur et commit. Les
   preuves sont adressées par contenu (sha256) et idempotentes —
   re-soumettre les mêmes octets réutilise la preuve existante.
   L'ingestion cesse d'être engine-only.

8. **`asset` passe en v1.1.0 (défaut racine mesuré)** : le 74 stockait
   des assets dont le kind (`source-reference`, `jwt`, `jwk`,
   `tls-endpoint`) échouait la validation `asset-1.0` — le store ne
   valide pas à l'écriture, donc personne ne l'avait vu. Mesuré : 8/19
   assets du dataset lab. v1.1 élargit l'enum additivement (+ les kinds
   des adaptateurs) et le chemin d'adaptateur valide CHAQUE asset et
   observation AVANT écriture (fail-closed) — testé par
   `test_engine_ingest_validates_under_asset_v11`.

**Conséquences** :

- La couverture déclarée devient l'héritage de l'assessment (79) : les
  angles morts sont connus AVANT, fini les « zéro risque » par angle
  mort.
- Le registre passe à 26 composants : `discovery-source-code` passe de
  « designed » à « locally-tested » (preuve exécutable), +5 composants
  (tls-config, ssh-config, lockfiles, adapter-contract, pipeline).
- Hors périmètre confirmé : CBOM/chaînes (78), assessment/Sentinel
  (79), API HTTP (83), site public inchangé — aucune dette visuelle du
  76 n'est mélangée ici.
