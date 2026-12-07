# ADR-T001 — TSF enveloppe les contrats gelés, ne les remplace pas

**Statut** : acceptée (chantier 73, 2026-12-07)
**Contexte** : le moteur expose un contrat de graphe gelé
(`harch-crypto-dependency-graph/1.0`, ADR-E006/E007) et des formats
d'inventaire/rapport/CBOM testés. Le programme 73-84 doit unifier la
représentation des données sans casser les consommateurs existants
(CryptoMap, tests de parité TS/Python, dataset publié).

**Décision** : les contrats TSF (`asset`, `dependency`…) **enveloppent**
les formats du moteur : mêmes vocabulaires (kinds engine, arêtes
uses_algorithm/serves/key_match/chains, ids `asset:*`/`algo:*`), champs
ajoutés seulement en additive. Un document engine v0.2.3 valide doit
pouvoir être converti en document TSF sans perte ni réinterprétation ;
l'inverse n'est pas requis (TSF est plus riche : provenance obligatoire,
échelle d'états, contexte métier).

**Conséquences** :
- Le champ `evidence: "inventory"` du graphe engine devient un enregistrement
  `provenance` complet côté TSF — conversion additive, jamais destructive.
- Aucun chantier ne modifie un contrat gelé ; une incompatibilité
  éventuelle se traite par nouvelle version mineure TSF + note de
  migration, et par avis explicite sur le contrat engine concerné.
- La parité TS/Python de CryptoMap continue de tester le format engine ;
  TSF ajoute ses propres tests de conformité par-dessus.

**Alternatives rejetées** : (a) tout refondre dans un modèle unique —
casserait la parité testée et le dataset publié pour un bénéfice
architectural pur ; (b) laisser chaque repo définir son format — c'est
précisément ce qui a produit la dérive KB site v0.2.0 vs moteur v0.2.3
(trouvaille de l'audit 73).
