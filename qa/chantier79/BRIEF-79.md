# Brief de transition — Chantier 79 : Assessment

> **Origine du mandat.** Préparé à l'OUVERTURE du 79 (le brief du 78
> n'existait pas à la clôture 78 ; ce brief est écrit AVANT l'exécution
> et le rapport viendra le citer). Le fondateur a rendu son verdict le
> 2026-12-08 sur le 78 : « 78 est techniquement convaincant sur son
> périmètre de laboratoire. Il constitue une bonne fondation pour le
> Chantier 79, mais pas encore une preuve de fonctionnement chez un
> client réel. » Le verdict EST le mandat ci-dessous.

**Mandat** (programme 73–86, couche 4 du blueprint — Assessment) :
l'Assessment doit devenir un **vrai processus d'analyse et de décision**,
pas un simple rapport généré à partir du CBOM. Le fondateur : « Le 79 doit
franchir une nouvelle frontière : passer de “voici ce que nous avons
découvert” à “voici ce que cela signifie pour votre organisation,
pourquoi cela compte et ce qu'il faudrait faire ensuite”. C'est là que
Harch commence véritablement à matérialiser sa proposition de valeur
commerciale. »

## 1. Baseline vérifiée (fin du chantier 78 — référence de départ)

Vérifiée par exécution à l'ouverture du 79 (gouvernance) :

- **harch-tsf** : HEAD local = HEAD distant `90fe116` (master, PGP
  signé, GitHub Verified consigné), 111/111 pytest, démo 78 8/8,
  registre **32 composants / 31 preuves passantes** (self-proof,
  `tsf-registry-ops` exclu — le 32e composant EST le vérificateur :
  sa preuve c'est l'exécution du reste).
- **harch-security** : HEAD local = HEAD distant `d18f678` (main, PGP
  signé), MASTER_ECOSYSTEM_STATE.md session 26 consignée.
- **Site harchsecurity.tech** : vivant, NON TOUCHÉ pendant le 79
  (l'e2e 109/109 a été repassé sur le build servi localement à
  l'ouverture — public-site 31/31 rétabli).
- CBOM de référence : `cbom_34d2409791` — 87 actifs, 44 relations
  (43 confirmées + 1 inférée), 27 angles morts hérités, 4 références
  dangling, unmapped comptés.

## 2. Livrables attendus du 79 (les six transformations du fondateur)

| # | Livrable | Contenu exigé |
|---|---|---|
| 1 | **Évaluation de l'exposition** | Quels actifs cryptographiques sont réellement concernés — par classe d'exposition VERSIONNÉE (quantum-exposed / legacy-deprecated / quantum-resistant-present / quantum-safe / unclassified), jamais par intuition. |
| 2 | **Analyse de risque** | Pourquoi certains actifs sont prioritaires : facteurs traçables (classe d'exposition, taille de clé vs minimum, horizon de confidentialité vs fenêtre harvest-now-decrypt-later, cycle de vie, criticité métier, dépendances portées) — chaque facteur avec sa preuve au dos. |
| 3 | **Analyse des dépendances** | Quels systèmes, applications et services sont concernés par une transformation — propagation sur les arêtes du CBOM avec états : impact **confirmé** sur chaîne confirmée, impact **potentiel** sur chaîne inférée — jamais confondus. |
| 4 | **Évaluation de préparation PQC** | Capacités identifiées (actifs PQC présents, familles) et contraintes (angles morts, unmapped, dépendances dangling) — symétrique : ce qui existe ET ce qui manque. |
| 5 | **Priorisation justifiée** | Chaque priorité est explicable et traçable : score déterministe, justification = la chaîne de facteurs, statut de décision **computed** (jamais « validée » sans passage humain). |
| 6 | **Rapport d'Assessment** | Conclusions, preuves, limites, incertitudes, recommandations — cinq sections OBLIGATOIRES, les limites héritant les angles morts du CBOM consommé. |

## 3. Les cinq confusions interdites — murs exécutables (le cœur du 79)

Chaque confusion posée par le fondateur devient une porte machine :

| Confusion interdite | Porte exécutable |
|---|---|
| Absence de découverte ≠ absence d'exposition | L'exposition hérite les angles morts du CBOM comme zone `unknown-exposure` — un actif non découvert n'est JAMAIS compté « non exposé » ; un assessment sans zone inconnue héritée est REFUSÉ. |
| Relation inférée ≠ dépendance confirmée | La propagation d'impact sur arête inférée porte `impact: potential` + la base ; sur arête confirmée `impact: confirmed` + evidence_ref — une propagation inférée promue « confirmed » est REFUSÉE même avec preuve fabriquée. |
| Algorithme détecté ≠ vulnérabilité démontrée | Un actif quantum-exposed porte `exposure_class` + facteurs observés — JAMAIS un champ « vulnerability » : la classe d'exposition est une propriété publiée de l'algorithme, pas un exploit démontré chez le client. |
| Priorité calculée ≠ décision métier validée | Toute priorité porte `decision_status: "computed"` — la passer à « validated » exige le passage humain du states ladder (requires-human-validation), sinon REFUS. |
| Recommandation de migration ≠ migration réalisée | Les recommandations portent `status: "recommended"` — le 79 n'émet AUCUN `migrates-to` (l'étage 80 n'existe pas) et aucune recommandation n'est « accomplished » parce qu'un plan existe. |

## 4. Discipline héritée (les règles du verdict 78, non négociables)

1. Pas de données inventées — tout facteur cite un actif/une observation
   du CBOM consommé.
2. Pas de couverture exagérée — l'assessment déclare SES limites de
   méthode (score déterministe borné par la carte d'exposition versionnée)
   en plus des angles morts hérités.
3. Pas de relations présentées comme certaines sans preuve.
4. Pas de migration déclarée accomplie parce qu'un plan existe.
5. Les résultats restent bornés aux **fixtures et au dataset de
   laboratoire** : le 79 ne prouve pas le fonctionnement chez un client
   réel (réserve fondatrice explicite sur le 78, conservée ici).

## 5. Critères d'acceptation

| Critère | Seuil |
|---|---|
| Contrat `assessment-1.0.0` validé + exemple | vert au check-all examples/ |
| Six livrables (§2) présents et testés | vert |
| Cinq murs anti-confusion (§3) exécutés — chacun avec un refus démontré | vert |
| Rapport d'assessment : 5 sections obligatoires + limites héritées | vert |
| Export → verify → ré-ingestion immuable | vert |
| Isolation tenant (assessment invisible pour l'organisation rivale) | vert |
| Suites existantes (tsf 111, engine 104, cryptomap 44, kb 10, sentinel 77) | toutes vertes |
| Démos 74, 77, 78 | 8/8 repassées |
| Démo 79 | 8/8 par exécution |
| Registre mis à jour | 32 → 34 composants, preuves passantes |
| Site e2e | 109/109 repassés sur build non modifié servi localement |

## 6. Hors périmètre 79

Risk Intelligence complète (80), Migration Architecture (80), plans de
transformation émis comme exécutés, API HTTP (83), UI, exposition du
CBOM/de l'assessment au site (85), CI (82), intégration Sentinel au
pipeline d'assessment (les six livrables du fondateur n'en dépendent
pas — elle reste backlog). **Le SITE n'est pas touché.**

## 7. Note sécurité (règle réaffirmée)

Le PAT du fondateur entre uniquement par fichier local jamais imprimé
(`/home/z/my-project/.git-pat`, permissions 600). Commits signés
Vitalcheffe `<amineharchelkorane5@gmail.com>`, `Verified` sur GitHub.
