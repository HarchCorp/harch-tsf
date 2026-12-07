# Baseline vérifiée — ouverture Chantier 74 (2026-12-07)

| Repo | HEAD | Synchro remote | Tests re-exécutés ce chantier |
|---|---|---|---|
| harch-tsf | 11fc2d9 | ✓ (upstream configuré ce chantier) | 17/17 pytest |
| harch-crypto-engine | af60123 | ✓ | 104/104 pytest |
| harch-cryptomap | 5217d35 | ✓ | 44/44 vitest |
| harch-crypto-lab | 99f2e45 | ✓ | — (pas de code produit) |
| harch-crypto-docs | 8b5a3eb | ✓ | — |
| harch-sentinel | 85238d0 | ✓ | 77/77 pytest |
| harch-recovery-vault | 91ccdbb | ✓ | — |
| harch-security | 70fce62 | ✓ | — (re-passés à la fin du 74) |

Artefacts QA du moteur régénérés par le selftest du 73 (chemins/horodatages
seulement) restaurés à l'état remote — aucune modification structurelle.

Dérive KB re-confirmée : site 32 entrées (v0.2.0) vs moteur 37 (v0.2.3),
13 clés manquantes côté site (5 entrées chantier 53 + normalisations de
noms). À corriger en P7 avec test de régression.

Capacités sandbox : SQLite 3.54 disponible ; PostgreSQL et brokers ABSENTS
→ ADR-T004 à écrire sur cette réalité (voir docs/adr/ADR-T004-persistence.md).
