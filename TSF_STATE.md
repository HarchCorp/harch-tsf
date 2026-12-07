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
auth = chantier 81), production Vercel still on old KB until founder
deployment. Last updated 2026-12-07 (chantier 74).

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
