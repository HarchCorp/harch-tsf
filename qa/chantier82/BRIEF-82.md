# Brief de transition — Chantier 82 : Governance, CI & Continuous Integrity

> **Origine du mandat.** Écrit à l'OUVERTURE du 82, avant exécution ; le
> rapport viendra le citer. Le fondateur a rendu son verdict le 2026-12-08
> sur le 81 : « **Chantier 81 validé.** Et surtout, il marque une évolution
> importante : Harch ne sait plus seulement identifier une exposition
> cryptographique, l'évaluer et proposer une migration. Il sait désormais
> transformer cette proposition en **programme de travail gouverné**, avec des
> décisions humaines, des dépendances explicites, des blocages justifiés
> et une vérification indépendante. » Sur le 82 : « Je recommande
> **Chantier 82 — Governance, CI & Continuous Integrity**. » Le verdict
> EST le mandat ci-dessous.

**Mandat** (programme 73–86, couche 7 du blueprint — Continuous
Governance / CI) : **rendre les garanties des chantiers 77 à 81
systématiquement vérifiables et empêcher leur régression.** La limite
du fondateur, verbatim : « ce chantier ne doit pas devenir une nouvelle
couche abstraite de gouvernance. » Et l'avertissement : « le 82 ne doit
pas simplement ajouter 50 tests. Il doit démontrer que les garanties
accumulées deviennent des propriétés permanentes du cycle de
développement. »

## 1. Baseline vérifiée (fin du chantier 81 — référence de départ)

Vérifiée par exécution à l'OUVERTURE du 82 (gouvernance, instrument bas
niveau `/git/commits`) :

- **harch-tsf** : HEAD local = HEAD distant `d87c078` (master), PGP
  signé, GitHub **Verified (reason: valid)**.
- **harch-security** : le distant avait consigné la session 29 (clôture
  81, `602e12e`) ; le clone local était en retard d'un commit — détecté
  par l'instrument d'ouverture, résolu par fast-forward AVANT toute
  écriture ; `602e12e` Verified (reason: valid).
- Baselines repassées avant toute écriture : tsf **223/223**, démos
  74/77/78/79/80 **8/8** chacune et 81 **9/9**, exemples **15/15**
  VALID, registre **37/37** (self-proof, registry-ops exclu), engine
  104/104, cryptomap 44/44, kb sync vert (37 entrées + 7 extensions
  TLS, zéro dérive), sentinel 77/77, batterie site verte sur le build
  NON TOUCHÉ (rebuild OK, 13/13 URLs servies, e2e 37/37, kb 10/10, api
  43/43).
- Programme de référence du 81 : 37 packages gouvernés, 37 positions
  déterministes sur 8 arêtes dures, 2 groupes de coordination déclarés,
  15 bloqués à bases citées, dérive `algo:ec-null` → approbation stale
  → ré-approbation par passage humain neuf.

## 2. Les cinq objectifs du fondateur (verbatim — livrables attendus)

| # | Capacité | Résultat attendu |
|---|---|---|
| 1 | **Contract enforcement** | Tous les contrats et invariants critiques sont vérifiés automatiquement — les fichiers de contrat épinglés par empreinte (FROZEN), chaque exemple validé, chaque contrat bien formé. |
| 2 | **Regression protection** | Une modification ne peut pas réintroduire une violation des murs 77–81 — la chaîne stratifiée est REJOUÉE de bout en bout (77→78→79→80→81) sur les fixtures réelles à chaque batterie, et les sondes de régression attaquent chaque mur par les API publiques : chaque sonde doit être REFUSÉE. |
| 3 | **Provenance integrity** | Les preuves, leurs références et leurs relations restent vérifiables — chaque preuve enregistrée est re-hachée depuis ses octets (content-addressing reverifié par scan), une preuve altérée même en base est DÉTECTÉE. |
| 4 | **Governance integrity** | Les approbations périmées, les décisions incomplètes et les états impossibles sont rejetés — les murs du 81 sont re-attaqués à chaque batterie (approbation périmée cachée, promotion automatique, vocabulaire d'exécution, décision incomplète). |
| 5 | **Release integrity** | Chaque version possède un état de validation reproductible et traçable — l'ATTESTATION DE RELEASE : un document enregistré, content-addressed, dont le verdict « conform » n'existe que si la batterie obligatoire a RÉELLEMENT été exécutée (l'enregistrement RE-EXÉCUTE la batterie et compare porte par porte). |

## 3. Les six tests fondateurs (à exécuter, pas à narrer)

1. « Une modification du contrat CBOM qui casse la compatibilité est
   détectée. » — manifeste épinglé (tout changement d'octet d'un
   contrat gelé = détection) + la compatibilité est prouvée par les
   témoins (exemples + chaîne rejouée validés contre le contrat
   courant) — un contrat CBOM muté qui invalide le document de
   référence est DÉTECTÉ.
2. « Une relation inférée ne peut pas devenir confirmée par une
   modification indirecte. » — le store refuse la promotion sans
   validated_by+preuve ; un octet exporté qui prétend confirmer une
   dérivation est REFUSÉ depuis ses seuls octets.
3. « Une approbation périmée ne peut pas être réutilisée après une
   évolution du périmètre. » — un document qui cache la péremption
   (décision bornée à l'ancienne empreinte, validité déclarée « valid »)
   est REFUSÉ.
4. « Une preuve altérée ou incohérente est rejetée. » — blob/sha
   divergents refusés à l'écriture ; octets de preuve altérés même par
   SQL direct DÉTECTÉS par le scan d'intégrité.
5. « Un changement dans un chantier antérieur ne peut pas
   silencieusement casser une capacité ultérieure. » — la relecture de
   la chaîne entière est une porte de la batterie : une régression
   injectée dans une couche antérieure (limitations vidées au 80) fait
   ÉCHOUER la batterie à la porte du 81 — démontré par sabotage
   injecté puis restauration.
6. « Une release ne peut pas être déclarée conforme si une batterie
   obligatoire n'a pas réellement été exécutée. » — l'enregistrement
   d'une attestation RE-EXÉCUTE la batterie et compare codes, verdicts,
   faits et empreintes de chaque porte ; une attestation fabriquée
   (faits mensongers, porte manquante, verdict menteur) est REFUSÉE.

## 4. Les murs propres du 82 (anti-confusion, exécutables et refusants)

| # | Mur | Refus exécutable |
|---|---|---|
| a | **batterie-exécutée** | chaque porte de l'attestation porte mandatory+executed+digest — une porte manquante au set versionné, non exécutée, ou à l'empreinte incohérente avec ses faits déclarés : REFUSÉ |
| b | **verdict-honnête** | verdict « conform » ⇔ toutes les portes ok — un conform avec une porte en échec : REFUSÉ (contrat + porte) |
| c | **contrats-gelés** | le manifeste des contrats est ÉPINGLÉ (FROZEN) dans le moteur et dans l'attestation — tout changement d'octet d'un contrat depuis l'attestation : DÉTECTÉ à la vérification |
| d | **aucune-revendication-production** | le vocabulaire de production/déploiement est interdit et la limite `no-production-claim` est REQUISE — une attestation sans elle : REFUSÉE |
| e | **héritage-quintuple** | limitations = angles morts CBOM + 5 limites assesseur 79 + 6 limites moteur 80 + 7 limites moteur 81 + 5 limites moteur 82, verbatim — un héritage vidé : REFUSÉ |
| f | **ré-exécution** | l'enregistrement RE-EXÉCUTE la batterie réelle et compare — des faits déclarés qui divergent du monde réel : REFUSÉS (le test fondateur 6) |
| g | **portée-déclarée** | l'attestation porte SES limites : point-in-time, bornée à harch-tsf sur les fixtures de laboratoire, CI hébergé NON câblé (déclaré, jamais impliqué) |
| h | **immuabilité/isolation** | export → verify → ré-ingestion dans deux tenants : mêmes octets → même sha → même preuve content-addressed ; rivale aveugle |

## 5. Discipline héritée (les règles des verdicts 77–81, non négociables)

1. Pas de données inventées — chaque porte de la batterie cite ses
   faits recomptés (comptages, empreintes, refus exécutés) ; la chaîne
   rejouée hérite, elle ne ré-observe rien.
2. Pas de couverture exagérée — le 82 déclare SES limites : l'attestation
   prouve la batterie de LABORATOIRE sur le dataset de référence, pas
   une propriété de production ; les suites multi-dépôts (engine,
   cryptomap, sentinel, site) restent des murs séparés du rapport de
   chantier, jamais des revendications de l'attestation.
3. Les réserves fondatrices du 81 voyagent : la détection de dérive ne
   voit que le ENREGISTRÉ, l'ordonnancement n'est pas un calendrier
   opérationnel, la pertinence métier reste à confronter, la fiabilité
   en environnement réel n'est pas démontrée (le tableau de maturité à
   quatre niveaux du verdict 81 est conservé tel quel).
4. La table de maturité du fondateur, verbatim : contrats et
   gouvernance = démontrés sur le dataset de référence ; moteur
   d'orchestration = tests et démonstration exécutés ; fiabilité en
   environnement réel = pas encore démontrée ; pertinence métier = à
   confronter. « Il ne faut surtout pas transformer ces résultats de
   laboratoire en promesses commerciales. »
5. Stratégie après le 82 (consignée, pas un périmètre) : « 82, puis
   validation terrain et parcours produit. Pas une succession
   indéfinie de moteurs internes. » L'arbitrage Direction produit /
   Direction terrain viendra APRÈS le 82 — le présent chantier ne
   préjuge pas l'issue.

## 6. Note sécurité (règle réaffirmée)

Le PAT du fondateur entre uniquement par fichier local jamais imprimé
(`/home/z/my-project/.git-pat`, permissions 600). Commits signés
Vitalcheffe `<amineharchelkorane5@gmail.com>`, `Verified` sur GitHub.

## 7. Critères d'acceptation

| Critère | Seuil |
|---|---|
| Contrat `release-1.0.0` validé + exemple | vert au check-all examples/ |
| Les 7 portes de la batterie présentes et exécutées | vert (contrats bien formés, 16 exemples, manifeste gelé, chaîne rejouée, sondes de régression, provenance, registre) |
| Les six tests fondateurs (§3) exécutés — chacun avec détection/refus démontré | vert |
| Les murs du 82 (§4) exécutés — chacun avec un refus démontré | vert |
| Attestation enregistrée par ré-exécution (fabrication refusée : faits mensongers, porte manquante, verdict menteur) | vert |
| Export → verify → ré-ingestion immuable + isolation tenant | vert |
| Suites existantes (tsf 223, engine 104, cryptomap 44, kb 10, sentinel 77) | toutes vertes |
| Démos 74, 77, 78, 79, 80, 81 | repassées |
| Démo 82 | 8/8 par exécution |
| Registre mis à jour (conversion du placeholder + composants réels) | preuves passantes |
| Site e2e / batterie | vert sur build non modifié |

## 8. Hors périmètre 82

Moteur d'exécution (jamais), API HTTP (83), workspace client, UI /
dashboard générique, exposition site (85), validation client réel (86),
CI HÉBERGÉE (GitHub Actions / PR blocking — la batterie est le point
d'entrée unique CI-READY, le câblage hébergé est une limite déclarée,
pas une revendication). **Le SITE n'est pas touché.** Rien n'est
déployé, rien n'est revendiqué sur la production : l'attestation est
un état de validation de laboratoire, reproductible et traçable — c'est
tout.
