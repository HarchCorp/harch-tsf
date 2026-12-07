# TSF_STATE

## Status

Chantier 74 complete — the data foundation is OPERATIONAL, not just
contractual. **49/49 pytest** (contracts v1.1, state machine,
versioned persistence, adversarial multi-tenancy, real-data
round-trip, reproducibility). **8/8 founder demonstration steps
executed** (qa/chantier74/demo-reference.json): engine output →
zero-loss ingestion → hashed evidence → engagement-bound persistence →
CryptoMap-consumable export (semantic equivalence verified) → rival
tenant blocked → unknown version refused → history explainable.
**Registry: 21/21 components with executable proofs passing**
(registry/verify.py — prose proofs of 73 converted per ADR-T007).
**Scanner KB resynced** from engine v0.2.3 (37 entries + 7 declared
TLS extensions, generated never hand-edited, drift wall 10/10; the
truncation incident during apply was restored and the script hardened
to atomic writes). CryptoMap 44/44 on the TSF export (scratch copy,
repo untouched). Limits carried honestly in the registry: single-
writer SQLite (ADR-T004 PostgreSQL path), store-level tenancy (API
auth = chantier 82). **Limit closed since (chantier 75, 2026-12-08,
live-verified): the production scanner now runs on the GENERATED KB**
(`api/scan` reports `engine-v0.2.3+tls-ext`, sha `9ebf4afacab6`) —
"production still on old KB" is no longer true. Reference state = end
of chantier 75 (site QA clôturée : commits `6496e1a` + `a6f5311` sur
harch-security, production vérifiée). **Chantier 76 (Discovery
Infrastructure) prepared**: transition brief at
`qa/chantier75/BRIEF-76.md`, blueprint renumbered 76–85 (founder
redirection of 2026-12-08 recorded in `docs/blueprint.md`). Last
updated 2026-12-08 (chantier 75 close + 76 preparation).

## What this repository is

**Harch TSF (Transformation System Foundation)** — the contract AND
data core of the Harch Quantum-Safe Transformation System (programme
73–84): 9 active JSON Schema contracts (ADR-T001 wraps the frozen
engine contracts), the 8-state observation ladder with anti-silent-
promotion enforced by schema and store (ADR-T002), a versioned
tenant-scoped SQLite store (ADR-T004/T005), engine ingestion with
version gates and unsupported-field reporting, the canonical KB sync
(ADR-T006), and the operational transformation registry (ADR-T007).

## Non-goals (still true)

No HTTP API (chantier 81), no UI (cryptomap stays the console),
no assessment/migration/governance logic (chantiers 77–80 build on
this foundation). Python 3.12, stdlib + jsonschema/referencing.
