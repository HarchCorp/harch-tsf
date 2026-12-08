# Chantier 82 — Governance, CI & Continuous Integrity — Rapport de clôture

**Date** : 2026-12-08 · **Repo** : HarchCorp/harch-tsf · **Décisions** :
ADR-T013 · **Brief exécuté** : `qa/chantier82/BRIEF-82.md` (préparé à
l'OUVERTURE du 82 — le verdict fondateur sur le 81 codifié en brief
AVANT l'exécution : « rendre les garanties des chantiers 77 à 81
systématiquement vérifiables et empêcher leur régression », avec la
limite « pas une nouvelle couche abstraite de gouvernance » et
l'avertissement « pas simplement 50 tests — des propriétés permanentes
du cycle de développement »).

## 0. Vérification de gouvernance (exécutée AVANT le chantier)

| Contrôle | Résultat |
|---|---|
| HEADs annoncés du 81 (`d87c078` tsf / distant security) | `d87c078` = HEAD local = HEAD distant harch-tsf master, PGP signé, **Verified (reason: valid)** par l'instrument bas niveau `/git/commits` ✓ ; harch-security : le distant avait consigné la session 29 (clôture 81, `602e12e`) — le clone local était en retard d'un commit, détecté par l'instrument d'ouverture et résolu par fast-forward AVANT toute écriture ; `602e12e` Verified ✓ |
| Baseline repassée avant toute écriture | tsf **223/223**, démos 74/77/78/79/80 **8/8** chacune et 81 **9/9**, exemples **15/15** VALID, registre **37/37** (self-proof, registry-ops exclu), engine 104/104, cryptomap 44/44, kb sync vert (37 entrées + 7 extensions TLS, zéro dérive), sentinel 77/77, batterie site verte sur le build NON TOUCHÉ (rebuild OK, 13/13 URLs servies, e2e 37/37, kb 10/10, api 43/43) ✓ |

## 1. Ce que le 82 livre (les cinq objectifs du fondateur, BRIEF §2)

### Objectif 1 — Contract enforcement

**La batterie obligatoire** `integrity-battery-1.0.0`
(`src/tsf/integrity.py`) : SEPT portes MANDATOIRES exécutées pour de
vrai à CHAQUE invocation — aucun profil partiel, aucun résultat mis en
cache. Contrats bien formés (22 fichiers, draft 2020-12, $id + title),
**16/16 exemples témoins** validés contre leurs contrats, et les
contrats **GELÉS par manifeste sha256 épinglé dans le moteur** : tout
changement d'octet d'un contrat — cassant ou non — est détecté.

### Objectif 2 — Regression protection

Deux mécanismes, tous deux exécutants :
- **`g-chain-replay`** — la chaîne stratifiée 77→78→79→80→81 est
  REJOUÉE de bout en bout sur les fixtures réelles et le dataset de
  laboratoire à chaque batterie : ingestion moteur, les quatre
  adaptateurs 77, CBOM 78, assessment 79, migration 80,
  orchestration 81 — chaque couche ENREGISTRÉE avec ses portes
  passantes (87 actifs, 44 relations, 37 priorités, 37 scénarios + 37
  packages de travail, 37 packages gouvernés sur 8 arêtes dures). Une
  régression de couche antérieure échoue ICI — démontré par sabotage
  (BRIEF §3.5) : le 80 aux limitations vidées fait passer la batterie
  « non-conform », la porte cite « layer migration-80 », la panne est
  déclarée dans les limitations — puis restaurée, la batterie
  redevient « conform ».
- **`g-regression-probes`** — HUIT sondes attaquent les murs de
  74/78/79/80/81 par les API PUBLIQUES et DOIVENT être refusées :
  promotion inférée au store (les deux variantes : sans validated_by,
  avec validated_by sans preuve), dérivation CBOM promue (refusée
  depuis les seuls octets — la modification indirecte), impact
  potentiel promu au 79, chaîne potentielle promue au 80, approbation
  automatique au 81, vocabulaire d'exécution, péremption cachée,
  mensonge de sha à l'écriture. **8/8 REFUSÉES** à chaque batterie.

### Objectif 3 — Provenance integrity

**`g-provenance-integrity`** — chaque preuve enregistrée du domaine
rejoué est RE-HACHÉE depuis ses octets (sha256(bytes) == sha
enregistré == sha déclaré par le doc), chaque document de couche
enregistré est REVALIDÉ contre son contrat. L'altération par SQL
direct — qui contourne toute API — est **DÉTECTÉE** par le scan
(démontré : la preuve `ev_*` retamponnée en base est signalée avec les
deux empreintes divergentes).

### Objectif 4 — Governance integrity

Les murs du 81 re-attaqués à chaque batterie par les sondes dédiées :
l'approbation périmée cachée (bornée à l'ancienne empreinte et
déclarée valide) REFUSÉE depuis les octets seuls, le package réglé à
l'arrivée REFUSÉ au record gate, le vocabulaire d'exécution REFUSÉ, le
mensonge de sha REFUSÉ. Plus **`g-registry-integrity`** : le registre
opérationnel valide contre son contrat, chaque preuve est bien formée,
et le fichier est **épinglé par son propre sha256** — une montée de
maturité silencieuse (une revendication éditée à la main) est
DÉTECTÉE.

### Objectif 5 — Release integrity

**L'attestation de release** (contrat `release-1.0.0`) : l'état de
validation reproductible et traçable d'une exécution de la batterie.
Chaque porte porte mandatory + executed + un **digest sha256 sur ses
faits stables** {code, ok, facts} — les valeurs variables (durées,
horodatages, identifiants du run) n'entrent JAMAIS dans le digest, ce
qui rend la batterie **déterministe** (deux exécutions → mêmes faits,
mêmes empreintes, même id — démontré) et la comparaison possible.
**`record_release` RÉ-EXÉCUTE la batterie** et compare portes par
portes (codes, verdicts, faits, empreintes) : l'attestation vraie
enregistrée avec ré-exécution, et les fabrications REFUSÉES.

## 2. LES SIX TESTS FONDATEURS — exécutés (tests + démo)

| Test fondateur | Exécution | Résultat |
|---|---|---|
| 1. « Une modification du contrat CBOM qui casse la compatibilité est détectée. » | contrat CBOM muté (relations minItems 1000) dans une copie ; témoins + manifeste | le document de référence CBOM ÉCHOUE contre le contrat muté : **DÉTECTÉ** ; et le manifeste gelé signale le fichier changé — tout changement d'octet, cassant ou pas, est détecté ✓ |
| 2. « Une relation inférée ne peut pas devenir confirmée par une modification indirecte. » | store : les deux promotions tentées ; octets : dérivation promue dans l'export | les deux promotions REFUSÉES (validated_by + preuve requis) ; l'octet exporté qui prétend confirmer une dérivation : REFUSÉ depuis ses seuls octets ✓ |
| 3. « Une approbation périmée ne peut pas être réutilisée après une évolution du périmètre. » | la sonde péremption cachée | le document qui déclare valide une décision bornée à une autre empreinte : REFUSÉ depuis les octets seuls ✓ |
| 4. « Une preuve altérée ou incohérente est rejetée. » | sha mensonger à l'écriture ; octets altérés par SQL direct | le blob dont les octets ne hachent pas au sha déclaré : REFUSÉ à l'écriture ; la preuve altérée en base : **DÉTECTÉE** par le scan d'intégrité ✓ |
| 5. « Un changement dans un chantier antérieur ne peut pas silencieusement casser une capacité ultérieure. » | sabotage du 80 (limitations vidées) puis restauration | la batterie passe « non-conform », la porte g-chain-replay cite « layer migration-80 » (la chaîne casse au 80/81 — l'héritage vidé du 80 fait échouer le mur du 81), la panne déclarée dans les limitations ; restaurée → « conform » ✓ |
| 6. « Une release ne peut pas être déclarée conforme si une batterie obligatoire n'a pas réellement été exécutée. » | les quatre fabrications contre record_release | verdict menteur (conform + porte en échec) : REFUSÉ (contrat + murs) ; porte absente du set versionné : REFUSÉ (battery-set-exact) ; empreinte incohérente avec les faits : REFUSÉ (battery-executed-consistent) ; **le mensonge PARFAITEMENT cohérent** (faits falsifiés + digest recalculé) : REFUSÉ **UNIQUEMENT par la ré-exécution** — ses propres octets sont impeccables, seul un run réel du monde le dément ✓ |

## 3. Les murs propres du 82 — exécutables et REFUSANTS

| Mur (BRIEF §4) | Refus exécuté |
|---|---|
| a. battery-set-exact | une porte absente du set versionné (ou ajoutée) : REFUSÉ |
| b. battery-executed-consistent | une porte non-executed ou à l'empreinte incohérente avec ses faits déclarés : REFUSÉ |
| c. verdict-honest | verdict « conform » ⇔ toutes les portes ok — le mensonge : REFUSÉ au niveau contractuel |
| d. contracts-frozen | le manifeste de l'attestation == l'épingle du moteur == le monde courant — une divergence : REFUSÉ (l'attestation ne survit pas à un contrat changé) |
| e. no-production-claim | vocabulaire de production (deployed, in-production, live-traffic, customer-facing, uptime, sla) : REFUSÉ ; la limite déclarée no-production-claim absente : REFUSÉ |
| f. limits-quintuple-inherited | angles morts CBOM + 5 assesseur + 6 moteur 80 + 7 moteur 81 + 5 moteur 82, verbatim — un héritage vidé : REFUSÉ (une panne de rejeu déclarée est le seul cas où zéro angle mort est légal) |
| g. ré-exécution | l'enregistrement re-exécute et compare — tout mensonge qui survit à la cohérence interne : REFUSÉ par le monde réel |
| h. immuabilité/isolation | export → verify → ré-ingestion dans DEUX tenants : mêmes octets → même sha256 → même preuve content-addressed ; la rivale aveugle ; la version enregistrée se ré-exporte à l'octet près |

## 4. Immuabilité et isolation (axes hérités, étendus au 82)

Export canonique → `verify_exported` (contrat + cohérence interne des
murs + stabilité des octets) → `reingest_release` dans **deux**
tenants distincts : mêmes octets → même sha256 → **même id de preuve
content-addressed** dans les deux. La version enregistrée à la
construction se ré-exporte à l'octet près. Une organisation rivale ne
voit rien (CrossTenantAccess, ADR-T005). Store migration 14
(additive) : table `releases` (org_id, id, version, engagement_id).

## 5. Critères d'acceptation du brief (§7) — exécutés

| Critère | Seuil | Résultat |
|---|---|---|
| Contrat `release-1.0.0` validé + exemple | vert | `release__reference.json` VALID — **16/16** exemples au check-all ✓ (l'exemple est une attestation RÉELLE dont le propre fichier est l'un des 16 témoins qu'elle atteste valides) |
| Les 7 portes présentes et exécutées | vert | 7/7 à chaque exécution — contrats (22), témoins (16/16), manifeste (0 changement), chaîne rejouée (87/44/37/37/37/37/8), sondes (8/8), provenance (8 preuves re-hachées, 4 documents revalidés), registre (40/40, épinglé) ✓ |
| Les six tests fondateurs exécutés | vert | §2 — chacun avec détection/refus démontré ✓ |
| Les murs du 82 exécutés — chacun avec refus | vert | §3 ✓ |
| Attestation enregistrée par ré-exécution (fabrications refusées) | vert | les 4 fabrications REFUSÉES — dont le mensonge cohérent attrapé par ré-exécution ✓ |
| Export → verify → ré-ingestion immuable + isolation tenant | vert | deux tenants, même sha, même preuve ; rivale aveugle ✓ |
| Suites existantes (tsf 223, engine 104, cryptomap 44, kb 10, sentinel 77) | toutes vertes | tsf **250/250** (223+27), engine 104/104, cryptomap 44/44, kb 10/10, sentinel 77/77 ✓ |
| Démos 74, 77, 78, 79, 80, 81 | repassées | 8/8, 8/8, 8/8, 8/8, 8/8, 9/9 ✓ |
| Démo 82 | 8/8 par exécution | **8/8** ✓ |
| Registre mis à jour | preuves passantes | **40 composants** (placeholder continuous-governance CONVERTI en integrity-battery + integrity-contract + integrity-release ; la limite tsf-registry-ops mise à jour — la batterie épingle et vérifie le fichier de registre), **39/39** preuves passantes au self-proof (le vérificateur exclu par architecture) ✓ |
| Site e2e / batterie | vert sur build non modifié | rebuild OK (13/13 URLs servies), e2e 37/37, kb 10/10, api 43/43 — site NON TOUCHÉ ✓ |

## 6. Hors périmètre (respecté)

Aucun moteur d'exécution, aucune API HTTP (83), aucun workspace
client, aucun UI/dashboard générique, aucune exposition site (85),
aucune validation client réel (86), **aucun câblage de CI hébergée**
(GitHub Actions, PR blocking) — la batterie est le point d'entrée
unique CI-READY, le câblage hébergé est une limite déclarée
(`hosted-ci-not-wired`), jamais une revendication. **Le SITE n'a pas
été touché.** L'attestation est un état de validation de LABORATOIRE
— reproductible et traçable — et déclare exactement cela
(`no-production-claim`, `point-in-time`, `battery-bounded-to-harch-tsf`).

## 7. Héritage pour la suite (l'arbitrage fondateur)

Le fondateur a posé la décision stratégique APRÈS le 82 : « 82, puis
validation terrain et parcours produit. Pas une succession indéfinie
de moteurs internes. » Les deux directions sont consignées dans le
brief et l'état : **Direction produit** (l'expérience commerciale
intégrée — comprendre son exposition, explorer ses dépendances,
examiner ses priorités, consulter un programme de transformation) vs
**Direction terrain** (confronter la chaîne entière à un environnement
représentatif autorisé). Les réserves fondatrices du 81 voyagent
intégralement dans l'héritage quintuple : la détection de dérive ne
voit que le ENREGISTRÉ, l'ordonnancement n'est pas un calendrier
opérationnel, la fiabilité en environnement réel n'est pas démontrée,
la pertinence métier reste à confronter — « il ne faut surtout pas
transformer ces résultats de laboratoire en promesses commerciales. »
