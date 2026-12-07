# Brief de transition — Chantier 75 : Discovery Infrastructure

**Mandat** (programme 73-84) : construire le véritable système de
découverte multi-sources. La fondation de données (74) est livrée et
opérationnelle — le 75 bâtit dessus.

## Ce qui existe (baseline vérifiée, preuves exécutables)

- **TSF opérationnel** (HarchCorp/harch-tsf) : 9 contrats v1.1, store
  versionné tenant-scopé (SQLite, ADR-T004/T005), ingestion engine
  sans perte (49/49 tests), export CryptoMap équivalent (44/44 vitest
  sur l'export), registre 21/21 preuves exécutables.
- **Collecteurs engine existants** (v0.2.3, 104 tests) : certfile
  (PEM certs/clés/publiques, SPKI), ssh (clés d'hôte, empreintes
  wire), jose (JWK/tokens), source (références code), tls (handshake
  live). Chaque sortie a un format gelé.
- **KB canonique** : sync_kb.py — le scanner public est généré depuis
  le moteur (ADR-T006), mur 10/10.
- **Démo de référence 8/8** : le parcours fondateur passe (à rejouer
  après chaque changement du 75).

## Livrables attendus du 75

1. **Interface d'adaptateur de découverte** : contrat `discovery-
   adapter` (extensions du discovery-run) — chaque source déclare
   son kind, sa version, son SCOPE et ses LIMITES explicites (règle
   du mandat : « un scan TLS n'est pas un inventaire complet »).
2. **Adaptateurs réels** (au-delà des collecteurs engine) :
   source-code (analyse de code avec contexte/confiance — PAS du
   grep), TLS configuré, SSH configs, dépendances d'applications
   (lockfiles), inventaires importés (formats déclarés).
3. **Pipeline reproductible** : chaque adaptateur → discovery_run
   avec fingerprint d'entrées, version, commit — la reproductibilité
   du 74 s'étend à chaque source.
4. **Couverture et limites** : chaque run produit un énoncé de
   couverture (ce que la source voit / ne voit pas) — contrat TSF
   `coverage-statement`.
5. **Tests** : chaque adaptateur a ses fixtures réelles (pas de
   données inventées), ses tests, et la démo de référence repasse
   8/8 avec les nouvelles sources.

## Critères d'acceptation

| Critère | Seuil |
|---|---|
| Contrat adaptateur validé + exemples | vert |
| ≥ 3 nouveaux adaptateurs implémentés et testés sur fixtures réelles | vert |
| Énoncés de couverture générés par chaque run | vert |
| Suites existantes (tsf 49, engine 104, cryptomap 44, kb 10) | toutes vertes |
| Démo de référence 8/8 avec les nouvelles sources | vert |
| Registre mis à jour (maturités + preuves exécutables) | 21+ composants, preuves passantes |

## Hors périmètre 75

CBOM/chaînes (76), assessment/Sentinel (77), UI, déploiement Vercel
(founder-gated). Le site n'est pas touché sauf preuve à ajouter.
