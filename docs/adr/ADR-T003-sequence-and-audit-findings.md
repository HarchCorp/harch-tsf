# ADR-T003 — La séquence 74–84 suit les dépendances, pas l'ambition

**Statut** : acceptée (chantier 73, 2026-12-07)
**Contexte** : le fondateur a fixé la séquence initiale 73→84 et donné à
l'agent le pouvoir de la réordonner si l'audit révèle une meilleure
structure de dépendances. L'audit (exécuté sur les 7 repos) confirme la
séquence proposée, avec deux précisions.

**Décision** : garder la séquence 74 (Data Foundation) → 75 (Discovery) →
76 (Intelligence/CBOM) → 77 (Assessment) → 78 (Architecture migration) →
79 (Orchestration) → 80 (Gouvernance) → 81 (Workspace client) → 82
(Intégration) → 83 (Site) → 84 (Validation), pour la raison structurelle
suivante : chaque chantier consomme les sorties du précédent via les
contrats TSF posés en 74 — construire 77 avant 76 imposerait de réécrire
l'assessment quand l'intelligence changerait.

**Précisions apportées par l'audit** :

1. **Le chantier 82 (intégration) a un livrable qui n'attend pas** : la
   resynchronisation KB site↔moteur. La dérive (site v0.2.0 vendored vs
   moteur v0.2.3) est un défaut réel de la classe « copies vendored sans
   point de sync ». Le chantier 74 doit poser le mécanisme de contrôle
   (contrat + test de sync), et la resynchronisation effective est le
   premier livrable du 82 — mais si un chantier intermédiaire touche la
   KB du site, il doit resyncer en même temps (règle : jamais agrandir la
   dérive).

2. **Le chantier 77 (Assessment) hérite d'un actif prêt** : Sentinel est
   déjà CI-verified (77 tests, 6 sources, 2135 records, ingestion
   planifiée active). Le 77 n'a pas à construire l'intelligence — il doit
   la *connecter* avec provenance : un record Sentinel peut enrichir une
   évaluation, jamais devenir silencieusement un fait sur un actif client.

**Conséquences** : chaque chantier ouvre par la mise à jour du registre
(composants concernés, maturité cible) et ferme par sa mise à jour réelle
+ preuves. Le BRIEF-74 résume ce qui précède pour le chantier suivant.
