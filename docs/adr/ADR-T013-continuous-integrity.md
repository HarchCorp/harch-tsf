# ADR-T013 — Continuous Integrity (batterie obligatoire, attestations de release)

**Statut** : accepté (2026-12-08, chantier 82)
**Contexte** : clôture des chantiers 77→81 — Discovery, CBOM,
Assessment, Migration Foundations, Orchestration. Chaque couche porte
des murs anti-confusion exécutables et refusants, mais ils n'étaient
vérifiés que par les suites pytest du moment : une régression
introduite par un changement ultérieur (contrat, moteur, registre)
n'était détectée que si quelqu'un re-remettait la main sur le bon
test. Le verdict fondateur du 81 a posé le mandat : « rendre les
garanties des chantiers 77 à 81 systématiquement vérifiables et
empêcher leur régression », avec la limite « ce chantier ne doit pas
devenir une nouvelle couche abstraite de gouvernance » et
l'avertissement « le 82 ne doit pas simplement ajouter 50 tests. Il
doit démontrer que les garanties accumulées deviennent des propriétés
permanentes du cycle de développement. »

## Décision

1. **La batterie obligatoire** (`src/tsf/integrity.py`,
   `integrity-battery-1.0.0`) : SEPT portes MANDATOIRES exécutées pour
   de vrai à chaque invocation — aucun profil partiel, aucun
   résultat mis en cache :
   - `g-contracts-wellformed` — chaque fichier de contrat est
     bien formé (draft 2020-12, $id, title) ;
   - `g-examples-valid` — chaque document d'exemple (les témoins de
     compatibilité) valide contre son contrat ;
   - `g-contract-manifest` — les fichiers de contrat sont GELÉS par
     leur manifeste sha256, épinglé dans le moteur : tout changement
     d'octet est détecté ;
   - `g-chain-replay` — la chaîne stratifiée 77→78→79→80→81 est
     REJOUÉE de bout en bout sur les fixtures réelles et le dataset de
     laboratoire, chaque couche ENREGISTRÉE avec ses portes passantes —
     une régression de couche antérieure échoue ici (et la panne
     voyage dans la porte, jamais cachée) ;
   - `g-regression-probes` — huit sondes attaquent les murs de
     74/78/79/80/81 par les API publiques (promotion inférée au store,
     dérivation promue, impact promu, chaîne promue, approbation
     automatique, vocabulaire d'exécution, péremption cachée,
     mensonge de sha) : chaque sonde DOIT être refusée — une sonde
     qui passe est une régression et la batterie échoue ;
   - `g-provenance-integrity` — chaque preuve enregistrée est
     re-hachée depuis ses octets, chaque document de couche
     revalidé contre son contrat ;
   - `g-registry-integrity` — le registre opérationnel valide contre
     son contrat, chaque preuve est bien formée, et le fichier est
     épinglé par son propre sha256 : une montée de maturité silencieuse
     est détectée.

2. **L'attestation de release** (contrat `release-1.0.0`) : l'état de
   validation reproductible et traçable d'une exécution de la
   batterie. Verdict `conform` ⇔ toutes les portes ok (conditionnel
   contractuel + murs). Chaque porte porte mandatory+executed+un
   digest sha256 sur ses faits stables {code, ok, facts} — les
   valeurs variables (durées, horodatages, identifiants du run)
   n'entrent JAMAIS dans le digest, ce qui rend la batterie
   déterministe et comparable.

3. **L'enregistrement par ré-exécution** (`record_release`) : la
   fondation du test fondateur 6 (« une release ne peut pas être
   déclarée conforme si une batterie obligatoire n'a pas réellement
   été exécutée ») — l'enregistrement RE-EXÉCUTE la batterie et
   compare portes par portes (codes, verdicts, faits, empreintes) :
   une attestation fabriquée — même parfaitement cohérente en interne
   — est REFUSÉE parce que ses faits divergent du monde réel.

4. **Les murs propres du 82** : battery-set-exact (le set versionné
   exact), battery-executed-consistent (digests recalculés depuis les
   faits déclarés), verdict-honest, contracts-frozen (le manifeste de
   l'attestation == l'épingle du moteur == le monde courant),
   no-production-claim (vocabulaire interdit + la limite déclarée
   REQUISE), limits-quintuple-inherited (angles morts CBOM + 5 + 6 +
   7 + 5 limites verbatim — une panne de rejeu déclarée est le seul
   cas où zéro angle mort est légal), counts-consistent. Plus
   l'immuabilité classique : export → verify → ré-ingestion en deux
   tenants, même preuve content-addressed.

5. **Store migration 14** (additive) : table `releases` (org_id, id,
   version, engagement_id indexé) — les attestations vivent dans le
   store versionné tenant-scopé comme les documents des couches.

## Conséquences

- Les garanties 77→81 deviennent des propriétés permanentes : chaque
  enregistrement d'attestation, chaque exécution de batterie rejoue
  la chaîne entière et ré-attaque les murs — une régression doit
  survivre à une re-exécution réelle pour passer inaperçue, et elle
  ne le peut pas.
- Les contrats et le registre sont gelés par épingle : tout changement
  (même bénin) est un échec de batterie jusqu'à ce que la version de
  batterie soit consciemment re-épinglée — le gel est un choix
  politique, la re-épingle un acte délibéré.
- L'attestation est bornée : batterie de LABORATOIRE sur le dataset de
  référence (limite déclarée no-production-claim), point-in-time,
  bornée à harch-tsf (les suites multi-dépôts restent des murs
  séparés des rapports de chantier), CI hébergée NON câblée (limite
  déclarée — la batterie est le point d'entrée unique CI-ready).
- La ré-exécution coûte une batterie par enregistrement (~2s sur le
  laboratoire) — le prix de l'honnêteté, payé volontairement.
- Les réserves fondatrices du 81 voyagent intégralement (la détection
  de dérive ne voit que le enregistré ; l'ordonnancement n'est pas un
  calendrier ; fiabilité et pertinence métier à confronter) : le 82
  ne prouve RIEN de plus que la solidité technique des garanties
  déjà posées — exactement son mandat.
