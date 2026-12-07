# ADR-T005 — Modèle de multi-tenancy : sessions scopées, ids par tenant

**Statut** : acceptée (chantier 74, 2026-12-07)
**Contexte** : plusieurs organisations cohabiteront dans la même base
(mandat 74 §7). L'isolation doit être testée adversarialement, pas
supposée. Le sandbox n'a pas PostgreSQL (pas de row-level security
natif — voir ADR-T004).

**Décision** :

1. **Une seule porte** : `Store.session(org_id)` retourne une
   `TenantSession`. Il n'existe AUCUNE méthode publique d'accès aux
   données qui ne passe pas par une session. Le constructeur vérifie
   l'existence du tenant (`UnknownTenant` sinon).

2. **Ids tenant-scopés** : deux tenants peuvent détenir le même id
   (le même dataset engine ingéré par deux organisations). La clé
   primaire de chaque table versionnée est `(org_id, id, version)`.
   L'ingestion chez B d'un id existant chez A n'est PAS un conflit —
   c'est un enregistrement indépendant.

3. **Filtrage à la requête, pas après** : chaque SELECT porte
   `org_id = ?` dans le SQL. Un enregistrement d'un autre tenant est
   INVISIBLE : `_get_current` le traite comme inexistant, et —
   défense en profondeur — un second probe révèle si l'id existe
   ailleurs pour lever `CrossTenantAccess` (message explicite plutôt
   qu'un 404 ambigu).

4. **Écritures versionnées par tenant** : le lookup de version
   précédente filtre par org_id ; B versionner ne touche jamais la
   chaîne de versions de A.

5. **Export et audit scopés** : `export()` ne contient que les
   enregistrements du tenant ; `audit_trail()` filtre par org_id.
   Les organizations elles-mêmes sont des identités globales :
   jamais listées, jamais exportées par tenant.

**Tests adversariaux** (exécutés, 49/49) : id direct, listing,
écriture du même id, historique, export, ingestion attribuée —
y compris la fuite réelle trouvée par `history()` (corrigée : le
filtre org_id manquait dans la requête d'historique — c'est
exactement le genre de défaut que ces tests existent pour attraper).

**Limite assumée** : l'isolation est applicative (couche store).
La migration PostgreSQL (ADR-T004) ajoutera le row-level security
comme seconde barrière — jamais comme remplacement du test
adversarial.
