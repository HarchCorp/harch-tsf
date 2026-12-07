# ADR-T007 — Le registre de transformation exécute ses preuves

**Statut** : acceptée (chantier 74, 2026-12-07)
**Contexte** : le fondateur l'a écrit noir sur blanc : « le registre
ne doit jamais devenir un fichier que les agents modifient
manuellement pour faire passer une capacité de "conçue" à "live".
Il doit être alimenté par des preuves techniques vérifiables. »
Le registre du 73 avait des preuves en PROSE (« tests/, qa/… ») —
l'exécution du 74 l'a prouvé : la moitié des preuves étaient
inexécutables telles quelles.

**Décision** :

1. **Format de preuve exécutable** : chaque `evidence[].where` est
   maintenant une commande vérifiable :
   - `cmd:<commande>` + `expect` (regex que la sortie doit matcher) ;
   - `file:<chemin>` (doit exister, non vide) ;
   - `url:<url>` (200 attendu ; SKIP hors ligne, jamais FAIL).
   Le contrat `component-registry` passe en v1.1.0 (additif : champ
   `expect`).

2. **Le vérificateur exécute** : `registry/verify.py` lance chaque
   preuve (timeout 300s), compare à l'attente, et écrit le rapport
   (`qa/chantier74/registry-verification.json`). Une maturité dont
   une preuve échoue est signalée « non crédible ».

3. **Anti-récursion** : le composant `tsf-registry-ops` se prouve par
   `--self`, qui vérifie tous les AUTRES composants (la première
   version bouclait sur elle-même — trouvé par exécution, 600s de
   timeout).

4. **Règle de transition** : monter une maturité exige d'ajouter ou
   mettre à jour la preuve exécutable du nouveau niveau DANS LE MÊME
   changement. Le diff d'un registre qui monte une maturité sans
   preuve passante est un défaut de revue.

**État actuel** : 21/21 composants, toutes preuves passantes
(exécution 2026-12-07). Les preuves réseau sont marquées SKIP quand
le sandbox est hors ligne — jamais comptées comme passantes.

**Conséquences** : le chantier 82 branchera verify.py dans la CI des
repos concernés ; le chantier 83 générera la page publique
/company/evidence depuis ce registre — la transparence devient
automatique, pas rédigée.
