# ADR-T002 — Une échelle d'états et une échelle de maturité, partout

**Statut** : acceptée (chantier 73, 2026-12-07)
**Contexte** : le programme manipule deux notions de « vrai » différentes :
(a) l'état d'une *observation* sur un actif client (ce qui est su, et avec
quelle preuve) ; (b) la maturité d'un *composant logiciel* (ce qui est
construit, et avec quelle validation). Les confondre — ou laisser chaque
module inventer sa taxonomie — produit exactement le genre d'excès
d'affirmation que le fondateur a interdit (« ne jamais créer une
impression de maturité supérieure à la réalité »).

**Décisions** :

1. **Échelle d'états des observations** (contrat `observation-1.0.0`) :
   `confirmed` (preuve préservée + validateur identifié) · `declared`
   (affirmé par le client) · `inferred` (déduit — règle ou modèle,
   `confidence` requise quand mesurable) · `unknown` · `invalidated`
   (remplacée, historique conservé via `supersedes`) ·
   `requires-human-validation` · `simulated` (données d'exercice
   contrôlé) · `illustrative` (démo publique, jamais données client).
   Règle absolue : **aucune promotion silencieuse** — seul un humain ou
   une règle de validation explicite (`validated_by`) passe `inferred` →
   `confirmed`.

2. **Échelle de maturité des composants** (contrat
   `component-registry-1.0.0`) : `designed` · `implemented` ·
   `locally-tested` · `integration-tested` · `end-to-end-tested` ·
   `ci-verified` · `deployed` · `production-verified` ·
   `independently-validated`. Un composant porte le **plus haut niveau
   justifié par une preuve vérifiable** (`evidence[].where`), jamais le
   niveau espéré. Un test unitaire qui passe n'est pas une preuve de
   préparation entreprise ; une capture d'écran n'est pas une preuve
   d'intégration.

3. **Mapping site public** : toute affirmation publique de capacité doit
   mapper sur une entrée `component-registry` dont `maturity` la justifie.
   Le champ `public_site_claim` du registre rend l'audit de vérité
   mécanique (chantier 83 l'exécutera sur chaque page).

**Conséquences** : le registre de transformation
(`registry/transformation.json`) est l'unique source de vérité sur l'état
du programme ; les STATE.md des repos continuent de raconter l'historique,
mais leurs affirmations de statut se calquent sur l'échelle.
