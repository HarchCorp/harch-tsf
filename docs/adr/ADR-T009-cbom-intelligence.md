# ADR-T009 — Le CBOM hérite ses angles morts et ne confirme jamais une relation inférée

**Statut** : acceptée (chantier 78, 2026-12-08)
**Contexte** : le verdict fondateur sur la clôture du 77 pose la règle du
78 : « un CBOM ne doit pas être une simple exportation JSON contenant des
algorithmes détectés » — il doit préserver identité et type, algorithme
et fonction réelle, source et preuves, relations, confiance et statut de
validation, version de la découverte, angles morts hérités des
déclarations de couverture ; et « une relation inférée ne doit jamais
être présentée comme une relation confirmée ». La discipline : pas de
données inventées, pas de couverture exagérée, pas de relations certaines
sans preuve, pas de migration déclarée accomplie parce qu'un plan existe.

**Décision** :

1. **Le contrat `cbom-1.0.0` porte la liste du fondateur** : chaque
   actif porte id+kind, algorithme canonique + famille fonctionnelle
   (la « fonction réelle », d'une carte versionnée — jamais devinée),
   fonctions projetées d'observations réelles (chaque entrée porte
   `basis` = l'id de l'observation), états + confiance verbatim,
   provenance (source_types, source_runs, evidence_refs). Le document
   porte les sources (runs consommés avec leurs versions et
   fingerprints), les relations, les angles morts et la qualité.

2. **Un CBOM sans angle mort déclaré est INVALIDE** (`blind_spots`
   minItems 1, miroir de la règle « un adaptateur sans limite est
   invalide » du 77) : les angles morts sont HÉRITÉS des énoncés de
   couverture des runs consommés + les limites déclarées du bâtisseur
   (dérivation par nom, joins par chemin exact, états gelés, pas de
   risk, internes de packages inconnues).

3. **Les relations à états, trois classes exécutables** :
   (a) les arêtes du graphe engine passent VERBATIM — état confirmé,
   evidence_ref au dos, vocabulaire engine intégral (via
   dependency-1.1.0) ; (b) les relations DÉRIVÉES (jointure
   import↔manifeste par nom, jointure référence déclarée↔localisation
   par égalité exacte) portent `state: inferred`, une `basis` exigée
   par le contrat, une confiance, et une provenance
   `provenance-1.1.0:source_type=cbom-derivation` — une classe de
   source à part entière, distincte de tout `model-generated` et de
   toute source de découverte ; (c) les références déclarées non
   résolues sont DÉCLARÉES dangling dans la qualité — jamais muettes.
   Une relation dérivée n'est jamais confirmée, QUOI QU'ON lui
   attache (porte `derived_promoted`) ; le bâtisseur n'émet AUCUN
   `migrates-to` (l'étage migration n'existe pas).

4. **La normalisation est versionnée et honnête** : carte canonique
   explicite (rsaEncryption→RSA/asymmetric, id-ecPublicKey→EC,
   ml-kem→ML-KEM/kem, jwt rs256→RS256…) ; les noms hors carte restent
   verbatim, famille `unclassified`, comptés dans
   `quality.unmapped_algorithms` — jamais réécrits.

5. **La qualité des données est exécutable** : 9 portes à la
   construction et à l'enregistrement — identités existantes réellement,
   endpoints résolus, inférée- jamais-confirmée, angles morts hérités
   réellement, unmapped comptés, sans-provenance comptés, dangling
   déclarés, zéro migrates-to, comptes cohérents. Un CBOM malhonnête
   est REFUSÉ (démontré : identité inventée, inférée promue avec preuve
   fabriquée, angles morts supprimés).

6. **L'immuabilité se prouve par round-trip** (axe #4 du radar
   fondateur) : export canonique → `verify_exported` (contrat +
   cohérence interne + stabilité des octets canoniques) → ré-ingestion
   dans un second tenant : la preuve content-addressed donne le MÊME
   id (migration store #10 : la table evidence devient tenant-scopée —
   la clef globale `id` faisait crasher la ré-ingestion des mêmes
   octets par un autre tenant, violation mesurée de l'isolation
   ADR-T005).

7. **Trois défauts racine de la même classe, mesurés puis corrigés
   additivement pendant le chantier** (la classe du gap asset-1.0
   mesuré au 77) : (a) `dependency-1.1.0` — les arêtes `issued_by` du
   graphe gelé (2/43), le champ `id` des enregistrements stockés et le
   vocabulaire des endpoints (`sys:*`, `#`) étaient tous refusés par
   dependency-1.0.0 silencieusement ; (b) `asset-1.2.0` — 21/39
   nœuds-graphes stockés échouaient le pattern d'id v1.1 (`algo:*`,
   `sys:*`, `#`) et 10 portaient le kind `system` hors enum ; (c) la
   location de la table evidence ci-dessus. Mesuré avant de corriger,
   preuve par test (`test_dependency_v11_closes_measured_enum_gap`,
   `test_asset_v12_closes_measured_node_id_gap`).

8. **Le périmètre devient realpath** (axe #1 du radar) : la porte
   `check_perimeter` exige désormais que le chemin RÉSOLU (liens
   symboliques suivis, `..` normalisés) reste dans le scope accordé —
   un lien symbolique dans le scope pointant dehors, ou un chemin dont
   la chaîne matche le glob (`*` matche les `/`) mais résout dehors,
   est refusé AVANT toute lecture d'octet. Les liens bénins dans le
   scope continuent de fonctionner.

9. **L'adaptateur source-code passe en 1.1.0** (axe #2 du radar) : les
   fixtures « tricky » ont mesuré deux faux négatifs réels — les ids
   d'algorithmes en casse différente dans les chaînes (« MD5 ») et
   `hashlib.sha384` en référence sans appel — corrigés, avec bump de
   version (règle de reproductibilité : les résultats changent, la
   version change).

**Conséquences** :

- Le registre passe à 32 composants : +6 (cbom-contract, cbom-builder,
  cbom-quality-gates, cbom-roundtrip, perimeter-hardening,
  fpfn-source-code), tous à preuves exécutables passantes.
- L'assessment (79) héritera d'un CBOM qui sait ce qu'il ne couvre pas
  et ce qui n'est pas confirmé — les « zéro risque » par angle mort et
  les relations certaines sans preuve deviennent des refus de contrat.
- Hors périmètre confirmé : assessment/Sentinel (79), Risk Intelligence,
  Architecture de migration (80), API HTTP (83), UI — et le site
  public n'est pas touché.
