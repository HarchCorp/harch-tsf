# Brief de transition — Chantier 76 : Discovery Infrastructure

> **Note de renumérotation (session 24, 2026-12-08 — exécuté comme
> chantier 77).** Le fondateur a redirigé le 76 vers le SITE une
> deuxième fois (clôture de la dette design mesurée au 75, commits
> `8b841dd` + `381b648`, Verified — voir HarchCorp/harch-security
> `qa/chantier76/`). La Discovery Infrastructure préparée par ce brief
> a donc ÉTÉ EXÉCUTÉE comme **chantier 77** : rapport
> `qa/chantier77/RAPPORT.md`, décision ADR-T008, démo 8/8
> `qa/chantier77/demo-discovery.py`. La queue du programme décale d'un
> cran de plus (78 CBOM, 79 Assessment, …, 86 Validation d'entreprise).
> Le texte du brief ci-dessous reste tel que préparé (« 76 ») : c'est le
> document de référence du mandat, pas une réécriture a posteriori.

**Mandat** (programme 73–85, couche 1 du blueprint) : construire le
véritable système de découverte multi-sources côté TSF. La fondation de
données (74) est livrée et opérationnelle ; le site est vérifié en
production (75). Le 76 bâtit sur les deux.

## 0. Contexte de renumérotation (décision fondateur, 2026-12-08)

Le programme d'origine plaçait la Discovery Infrastructure au chantier 75.
Le fondateur a redirigé le 75 vers le SITE (« screenshot and VLM analyse
the website — continue what already exist ») : le 75 a donc été un chantier
QA production (clôturé — voir §1). La Discovery Infrastructure prend le
numéro **76** et la queue du programme est décalée d'un cran : 77 =
Intelligence/CBOM, 78 = Assessment/Sentinel, 79 = Architecture de
migration, 80 = Orchestration, 81 = Gouvernance, 82 = Espace client,
83 = Intégration, 84 = Reconstruction du site, 85 = Validation
d'entreprise. Le blueprint (`docs/blueprint.md`) est renuméroté en
conséquence à la préparation de ce chantier.

## 1. Baseline vérifiée (fin du chantier 75 — nouvelle référence)

- **TSF opérationnel** (HarchCorp/harch-tsf, `f23e9b0`) : 9 contrats v1.1,
  store versionné tenant-scopé (SQLite, ADR-T004/T005), ingestion engine
  sans perte (49/49 tests), export CryptoMap équivalent (44/44 vitest sur
  l'export), registre **21/21 preuves exécutables** (ADR-T007).
- **Collecteurs engine existants** (v0.2.3, 104/104 tests) : certfile
  (PEM certs/clés/publiques, SPKI), ssh (clés d'hôte, empreintes wire),
  jose (JWK/tokens), source (références code), tls (handshake live).
  Chaque sortie a un format gelé depuis les chantiers 30/53.
- **KB canonique** : `sync_kb.py` — le scanner public est généré depuis le
  moteur (ADR-T006), mur de dérive 10/10. **Nouveau (preuve live du 75)** :
  la production Vercel tourne SUR la KB générée (`api/scan` rapporte
  `engine-v0.2.3+tls-ext`, sha `9ebf4afacab6`) — l'ancienne limite
  « production encore sur l'ancienne KB » est FERMÉE.
- **Site vérifié en production** (chantier 75 clôturé, commits `6496e1a` +
  `a6f5311`, GitHub Verified, déploiement vérifié) : 26 captures live,
  47 analyses VLM, mur C lecture à froide 7/7 pages à 4/4, doublon
  « Today: Today: » de /platform corrigé (14 chaînes), 174 liens internes
  verts, 0 image cassée, 0 erreur JS. Les dettes design mesurées restent
  au backlog (route du clone protocol — jamais de redesign ad hoc).
- **Démo de référence 8/8** (`qa/chantier74/demo-reference.json`) : le
  parcours fondateur passe — à rejouer après chaque changement du 76.

## 2. Livrables attendus du 76

1. **Contrat d'adaptateur de découverte** : extension du
   `discovery-run-1.x` — chaque source déclare son kind, sa version, son
   SCOPE et ses LIMITES explicites (règle du mandat : « un scan TLS n'est
   pas un inventaire complet »). Extension additive → version mineure,
   jamais d'édition des contrats gelés.
2. **Adaptateurs réels** (au-delà des collecteurs engine), chacun avec
   fixtures réelles — pas de données inventées :
   - **source-code** : analyse de code avec contexte et confiance — PAS du
     grep (le composant `discovery-source-code` du registre est à ce jour
     « designed » : c'est lui qu'on implémente) ;
   - **tls-configuré** : configuration TLS déclarée, à distinguer du
     handshake live déjà collecté ;
   - **ssh-configs** : fichiers de configuration SSH comme source déclarée ;
   - **lockfiles** : dépendances d'applications (formats déclarés) ;
   - **inventaires importés** : formats d'import déclarés avec leurs limites.
   Seuil minimal du brief : ≥ 3 adaptateurs implémentés et testés.
3. **Pipeline reproductible** : chaque adaptateur → `discovery_run` avec
   fingerprint d'entrées, version, commit — la reproductibilité du 74
   s'étend à chaque source, engine ou non-engine (l'ingestion cesse d'être
   engine-only).
4. **Couverture et limites** : chaque run produit un énoncé de couverture
   (ce que la source voit / ne voit pas) — contrat TSF
   `coverage-statement`, exigé par le store avant acceptation du run.
5. **Tests et preuves** : chaque adaptateur a ses fixtures réelles, ses
   tests, la démo de référence repasse 8/8 avec les nouvelles sources, et
   le registre est mis à jour (maturités + preuves exécutables).

## 3. Traçabilité vision (règle fondateur du 76)

« Chaque nouveau composant doit contribuer à la capacité de Harch à
conduire une véritable mission de transformation cryptographique, de la
découverte jusqu'à la gouvernance. » Concrètement, chaque livrable se
rattache à une étape du cycle d'engagement (blueprint §0) :

| Livrable | Étape servie | Contribution à la mission |
|---|---|---|
| Contrat adaptateur + limites | discovery | L'honnêteté de la découverte : ce que chaque source PEUT voir est déclaré, donc ce que l'inventaire NE voit pas est connu avant l'assessment |
| Adaptateurs réels | discovery → evidence | Le volume de couverture réelle : plus de classes d'actifs entières invisibles (code, configs, dépendances) |
| Pipeline reproductible | evidence → gouvernance | La fraîcheur prouvable : un run rejouable avec le même fingerprint est auditable en continu (gouvernance, chantier 81) |
| Coverage-statement | assessment (78) | L'assessment saura quels angles morts il hérite de la découverte — fini les faux « zéro risque » par angle mort |
| Registre + preuves | gouvernance | Chaque affirmation de maturité reste exécutable, jamais déclarative |

## 4. Critères d'acceptation

| Critère | Seuil |
|---|---|
| Contrat adaptateur validé + exemples | vert |
| ≥ 3 nouveaux adaptateurs implémentés et testés sur fixtures réelles | vert |
| Énoncés de couverture générés par chaque run | vert |
| Suites existantes (tsf 49, engine 104, cryptomap 44, kb 10) | toutes vertes |
| Démo de référence 8/8 avec les nouvelles sources | vert |
| Registre mis à jour (maturités + preuves exécutables) | 21+ composants, preuves passantes |

## 5. Hors périmètre 76

CBOM/chaînes (77), assessment/Sentinel (78), UI, déploiement Vercel
(founder-gated). Le site n'est pas touché sauf preuve à ajouter. Les
dettes design post-75 (colonne FAQ 800 px, monotonie des grilles,
micro-capitales 10–11 px) restent gouvernées par le clone protocol, hors
de ce chantier.

## 6. Note d'exécution sécurité (incident PAT, 2026-12-08)

Le PAT du fondateur a été exposé en clair dans le chat : révoqué par le
fondateur, à remplacer avant les prochains pushes. Règle réaffirmée pour
toutes les sessions d'exécution : un PAT entre uniquement par variable
d'environnement ou fichier local jamais imprimé (modèle
`scripts/push_v3.sh` du site : « env var only. Never printed, never in
argv, never stored ») ; jamais dans un prompt, un rapport ou un commit.
Commits signés Vitalcheffe `<amineharchelkorane5@gmail.com>`, signature
vérifiée `Verified` sur GitHub.
