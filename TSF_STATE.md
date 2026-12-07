# TSF_STATE

## Status

Chantier 77 (Discovery Infrastructure) complete — the TSF-side
multi-source discovery layer is OPERATIONAL, not just contractual.
**78/78 pytest** (49 foundation + 29 discovery), **8/8 founder
demonstration steps executed** (qa/chantier77/demo-discovery.py:
perimeter gate, four real adapters on real fixtures, no-coverage
refusal, out-of-scope refusal, honest states + confidence,
reproducibility, tenant isolation, readable coverage limits).
**Registry: 26/26 components with executable proofs passing**
(registry/verify.py — 21 + 5 new; `discovery-source-code` promoted from
"designed" to "locally-tested").

Delivered (see ADR-T008 and qa/chantier77/RAPPORT.md): contracts
discovery-adapter-1.0.0 (an adapter without a declared limit is
INVALID), coverage-statement-1.0.0 (per-run honesty statement with
per-file sha256 manifest), discovery-run-1.1.0 (additive; adapter runs
REQUIRE coverage), asset-1.1.0 (root-cause fix of the measured 74 enum
gap — 8/19 lab assets were failing validation silently); four real
adapters (source-code contextual analysis — NOT grep: comment/string/
code classification, import tracking, key-size extraction,
per-context confidence; tls-config; ssh-config; lockfiles) each with
declared sees/does_not_see and real fixtures; the pipeline
(tsf/discovery.py) with the three executable gates: perimeter
(out-of-scope refused BEFORE reading bytes), coverage (no coverage, no
run), validation (every asset/observation contract-checked before
storage); reproducible per-source runs (fingerprint + version + commit,
content-addressed idempotent evidence); states honest per source
(source-code inferred + confidence; configs/lockfiles declared —
never confirmed).

The 74 baseline is preserved and still green: demo-reference 8/8, all
suites (engine 104/104, cryptomap 44/44, KB sync 10/10) pass.
**Numbering note (founder redirections, 2026-12-08)**: the site took
chantier 76 (session 24's live mandate); the Discovery Infrastructure
prepared as "76" therefore executed as **77**; the tail shifts again:
78 Intelligence/CBOM, 79 Assessment, 80 Migration Architecture,
81 Orchestration, 82 Governance, 83 Workspace, 84 Integration,
85 Website, 86 Enterprise Validation.

Limits carried honestly in the registry (ADR-T008 §conséquences): no
HTTP API (83), no scheduling (82), the coverage statements do not yet
flow to the public site (85). Python 3.12, stdlib +
jsonschema/referencing.

## What this repository is

**Harch TSF (Transformation System Foundation)** — the contract AND
data core of the Harch Quantum-Safe Transformation System (programme
73–86): 13 active JSON Schema contracts (ADR-T001 wraps the frozen
engine contracts; the 77 set adds the discovery-adapter /
coverage-statement / discovery-run-1.1 / asset-1.1 additive
extensions), the 8-state observation ladder with anti-silent-promotion
enforced by schema and store (ADR-T002), a versioned tenant-scoped
SQLite store (ADR-T004/T005), engine ingestion with version gates and
unsupported-field reporting, adapter ingestion with the three gates
(ADR-T008), the canonical KB sync (ADR-T006), and the operational
transformation registry (ADR-T007).

## Non-goals (still true)

No HTTP API (chantier 83), no UI (cryptomap stays the console), no
assessment/migration/governance logic (chantiers 79–82 build on this
foundation). Python 3.12, stdlib + jsonschema/referencing.
