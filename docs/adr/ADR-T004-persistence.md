# ADR-T004 — Persistance : SQLite maintenant, PostgreSQL documenté

**Statut** : acceptée (chantier 74, 2026-12-07)
**Contexte** : la fondation de données (mandat 74 §4) exige une
persistance réelle : stockage, historique, intégrité référentielle,
auditabilité. Le sandbox n'a **ni PostgreSQL ni broker** — SQLite 3.54
est disponible. Le moteur et CryptoMap fonctionnent sur fichiers JSON.

**Décision** : SQLite en première cible de déploiement, avec une
discipline de code qui rend la migration PostgreSQL mécanique :

1. **Tout accès passe par `tsf.store`** — aucun SQL ailleurs. La
   couche SQL est un module unique, testée indépendamment.
2. **Le schéma est généré par MIGRATIONS** (forward-only, versions
   enregistrées dans `schema_migrations`) — jamais de DDL ad hoc.
3. **Types portables** : TEXT (ids ISO/JSON), INTEGER (versions),
   BLOB (evidence). Pas de types ni pragmas exotiques SQLite.
   `PRAGMA foreign_keys` seul, appliqué partout.
4. **Semantique versionnée en SQL standard** : PK `(org_id, id,
   version)`, `current` flag — patterns qui se traduisent tels quels
   en PostgreSQL.
5. **Chemin de migration documenté** : quand un déploiement multi-
   process sera réel (API du chantier 81), PostgreSQL s'impose :
   la DDL de migration sera dérivée de MIGRATIONS ; le row-level
   security de PostgreSQL remplacera le filtrage applicatif
   (aujourd'hui chaque requête porte `org_id = ?` — voir ADR-T005).

**Ce que SQLite donne MAINTENANT** : transactions ACID, un fichier
sauvegardable (règle du recovery-vault : le store de référence est
committé), contraintes d'intégrité, et la version testée 49/49.

**Ce qu'il ne donnera pas** : accès concurrent multi-écrivains,
row-level security native, réplication. Le registre porte ces limites
(`tsf-store.limits`) — elles ne deviendront pas un problème silencieux.

**Alternatives rejetées** : (a) fichiers JSON versionnés — pas
d'intégrité référentielle ni de requêtes ; (b) installer PostgreSQL
dans le sandbox — absent, et la reprise sandbox→prod le casserait ;
(c) un ORM — la couche SQL est intentionnellement mince et testée.
