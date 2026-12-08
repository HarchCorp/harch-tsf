# Brief de transition — Chantier 78 : Cryptographic Intelligence & CBOM

> **Origine du mandat.** Préparé à l'OUVERTURE du 78 (et non à la clôture
> du 77) : la clôture 77 n'avait pas laissé de brief, et le fondateur a
> rendu son verdict le 2026-12-08 — verdict qui constitue intégralement
> le mandat ci-dessous. Le 77 est validé comme clôture technique avec
> limites déclarées ; le fondateur valide le passage au 78 sous réserve
> de conserver la discipline : « pas de données inventées, pas de
> couverture exagérée, pas de relations présentées comme certaines sans
> preuve, et pas de migration déclarée accomplie simplement parce qu'un
> plan existe. »

**Mandat** (programme 73–86, couche 3 du blueprint) : construire l'étage
d'intelligence cryptographique — normalisation, CBOM, relations,
dépendances, qualité des données — sur les fondations du 77. Le fondateur
a été explicite : « Je ne lancerais pas immédiatement un énorme moteur
d'intelligence cryptographique. Je construirais le prochain étage sur
les fondations du 77. »

## 1. Baseline vérifiée (fin du chantier 77 — référence de départ)

- **TSF opérationnel** (HarchCorp/harch-tsf, `f14563d`, GitHub Verified,
  local = distant vérifié à l'ouverture du 78) : 78/78 pytest (49
  fondation + 29 découverte), démo 8/8, registre 26/26 preuves
  exécutables, 13 contrats actifs dont le set 77 (discovery-adapter,
  coverage-statement, discovery-run-1.1, asset-1.1).
- **La découverte est contractuelle** : chaque adaptateur déclare ses
  capacités et limites ; chaque run porte son énoncé de couverture
  (manifeste sha256 par fichier, sauts avec raison) ; le périmètre est
  refusé avant lecture ; les états restent honnêtes (inferred avec
  confiance / declared — jamais confirmed pour un détecteur).
- **Quatre axes de vigilance posés par le fondateur sur le 77** (axes
  d'approfondissement, pas des défauts affirmés) :
  1. sécurité du périmètre face aux chemins relatifs, absolus, liens
     symboliques et tentatives de sortie ;
  2. faux positifs / faux négatifs de l'analyse contextuelle sur cas
     limites ;
  3. reproductibilité sans confondre identité du run et horodatage ;
  4. immuabilité des preuves après export, réingestion et évolution des
     contrats.

## 2. Livrables attendus du 78

1. **Contrat CBOM** (`cbom-1.0.0`) : un CBOM qui préserve, pour chaque
   actif — identité et type ; algorithme ET sa fonction réelle (famille
   fonctionnelle) ; source et preuves ; confiance et statut de
   validation ; version de la découverte ; et, document-level, les
   angles morts HÉRITÉS des déclarations de couverture des runs
   consommés. **Un CBOM sans angle mort déclaré est INVALIDE** (miroir
   de la règle « un adaptateur sans limite est invalide »).
   Extension additive `provenance-1.1.0` : la source_type
   `cbom-derivation` — une relation dérivée par le bâtisseur est une
   classe de source à part entière, distincte de tout `model-generated`.
2. **Normalisation versionnée** : carte canonique explicite
   (algorithmes → nom canonique + famille fonctionnelle) ; les noms hors
   carte restent verbatim et sont comptés dans le rapport de qualité —
   jamais réécrits silencieusement.
3. **Relations à états** : les arêtes du graphe engine passent verbatim
   (confirmed, preuve au dos) ; les relations DÉRIVÉES (jointures
   import↔manifeste, références déclarées) portent `state: inferred`,
   une base explicite et une confiance — **une relation inférée n'est
   jamais présentée comme une relation confirmée** (règle fondatrice du
   verdict, rendue exécutable par le contrat ET par une porte).
4. **Qualité des données exécutable** : portes de qualité avant
   enregistrement — identités réelles dans le store, endpoints résolus
   (les références non résolues sont DÉCLARÉES dangling, jamais
   muettes), états honnêtes, angles morts réellement hérités. Un CBOM
   malhonnête est refusé, pas corrigé en silence.
5. **Immuabilité prouvée** : export → ré-ingestion → les hashes et
   références restent vérifiables (axe #4 du fondateur, exécuté).

## 3. Traçabilité vision (règle du fondateur, reformulée pour le 78)

« Un CBOM ne doit pas être une simple exportation JSON contenant des
algorithmes détectés. » Chaque livrable sert une étape :

| Livrable | Étape servie | Contribution |
|---|---|---|
| Contrat CBOM + angles morts | inventory → assessment | L'assessment (79) héritera un CBOM qui sait ce qu'il NE couvre pas |
| Normalisation | inventory | Inventaires crédibles : mêmes noms d'algorithmes à travers toutes les sources |
| Relations à états | intelligence | Comprendre l'organisation et les dépendances SANS prétendre la certitude |
| Portes de qualité | gouvernance | La qualité des données est exécutable, pas déclarative |
| Immuabilité | gouvernance | Un CBOM exporté reste vérifiable dans le temps |

## 4. Les quatre axes du radar (mur de test du 78)

Les axes de vigilance posés par le fondateur sur le 77 sont intégrés
comme exigences de test du 78 :

| Axe | Exigence exécutable |
|---|---|
| #1 périmètre | `check_perimeter` vérifie le realpath : un lien symbolique dans le scope pointant dehors est refusé AVANT lecture ; chemins relatifs/absolus hors scope refusés |
| #2 FP/FN | fixtures « tricky » (python + js) : chaque mention en commentaire/absent, chaque usage réel présent — assertions exactes par ligne |
| #3 reproductibilité | mêmes entrées → mêmes findings, même preuve idempotente ; identité de run distincte de l'horodatage |
| #4 immuabilité | round-trip export → ré-ingestion : sha256 vérifiable, contrat revalidé, preuve identique |

## 5. Critères d'acceptation

| Critère | Seuil |
|---|---|
| Contrat cbom-1.0.0 validé + exemple | vert (check-all examples/ passe, exemples cumulés) |
| Normalisation versionnée + comptage unmapped | vert |
| Relations : confirmed verbatim engine + inferred avec base | vert, discipline exécutable |
| Portes de qualité : CBOM malhonnête refusé | vert (refus exécutés) |
| Angles morts hérités des couvertures réelles | vert (≥ 1, vérifié contre les runs) |
| Axes #1–#4 du radar | tests verts |
| Suites existantes (tsf, engine 104, cryptomap 44, kb 10, sentinel 77) | toutes vertes |
| Démos de référence 74 et 77 | 8/8 repassées |
| Démo 78 | 8/8 par exécution |
| Registre mis à jour | 26 → 30 composants, preuves passantes |

## 6. Hors périmètre 78

Assessment/Sentinel (79), Risk Intelligence, Migration Architecture
(80), plans de transformation, API HTTP (83), UI, déploiements. Le SITE
n'est pas touché — aucune dette visuelle du 76 mélangée. La discipline
du fondateur s'applique en particulier : **aucune migration ne sera
déclarée accomplie parce qu'un plan existe** (aucun `migrates-to` ne
sera émis par le 78 — la relation existe dans le vocabulaire, l'étage
qui l'émettra n'existe pas encore).

## 7. Note sécurité (règle réaffirmée)

Le PAT du fondateur entre uniquement par fichier local jamais imprimé
(en pratique : `/home/z/my-project/.git-pat`, permissions 600, jamais
imprimé, jamais dans un prompt/rapport/commit). Commits signés
Vitalcheffe `<amineharchelkorane5@gmail.com>`, `Verified` sur GitHub.
