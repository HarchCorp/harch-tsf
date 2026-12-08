# TSF_STATE

## Status

Chantier 81 (Orchestration — gouvernance de transformation) complete —
the governed work program layer over the 80 migration is OPERATIONAL:
the founder's verdict made executable (« transformer des packages de
migration proposés en programmes de travail gouvernés, approuvables,
ordonnés et vérifiables », with the rule « je ne voudrais pas que le 81
devienne un moteur d'exécution de migrations »). **223/223 pytest**
(177 + 46 new test_orchestration), **9/9 founder demonstration steps
executed** (qa/chantier81/demo-orchestration.py: the governed program
built over the consumed migration, dependency-aware ordering with
coordination groups DETECTED and declared, readiness recomputed with
cited blockers, the human approval passage — the engine never settles
its own, **the founder's own test case EXECUTED** — an approved
package whose dependency changes afterwards: new relation → new CBOM →
new assessment → new migration → re-evaluation → drift detected, the
approval stale-marked with old and new cited, readiness back to
blocked, re-approval as a fresh human passage — plus the hidden-
staleness doc refused from its bytes alone), independent verifications,
export→re-ingest immutability in two tenants, rival blind).
**Registry: 38 components, 38/38 executable proofs passing** (the
placeholder migration-orchestration was CONVERTED into the real
orchestration engine + orchestration-contract + orchestration-
governance).

Delivered (see ADR-T012 and qa/chantier81/RAPPORT-81.md): contract
orchestration-1.0.0 (governed packages with scope VERBATIM from the 80
+ priority inherited VERBATIM from the 79 via the 80 + the scope
fingerprint the approvals are bounded to; decision_log entries carrying
author/date/motive/scope_ref — rule 5 contractually; settled statuses
require their log entry; ready requires approved+valid; blocked
requires its blocking_reasons); the engine tsf/orchestration.py
(consumes the RECORDED migration by id — 77→78→79→80→81 stratified, it
never re-observes; dependency-aware scheduling: hard edges derived from
the consumed blast radius with their states, coordination edges from
shared confirmed scope oriented by the inherited priority — added only
when they create no cycle, contradicted preferences dropped, counted and
declared; strongly-connected groups = coordination groups detected,
counted, declared with their inner edges, never silently broken;
deterministic positions — dependencies first, priority orders the rest);
execution readiness recomputed from preconditions (valid approval,
certain scope, pending standardization, unknown internals,
not-assessable dependents, settled upstream) — each blocker with its
cited basis, a blocked package never presented as ready; the human
passages request→settle (author, date, motive, scope reference — the
engine cannot settle its own, and the approval is bounded to the
recorded scope fingerprint); the drift detector revalidate_program
(compares the recorded scopes to a NEWER recorded migration, updates
them, cites old→new in the log, stale-marks every settled decision
whose scope moved — never silently revalidated); the five independent
verifications (scope fidelity, schedule-respects-edges, readiness
recomputed, decisions complete, fingerprints consistent — recomputed
vs declared, a divergence is a refusal); the EIGHT anti-confusion
walls executable and REFUSING by execution; the quadruple verbatim
limit inheritance (CBOM blind spots + 79 assessor limits + 80 engine
limits + 81's own, including the REQUIRED declared no-execution-
authority limit); store migration 13 (orchestrations table,
tenant-scoped, migration-indexed).

Numbering tail: **82 Governance/CI, 83 API, 84 Integration, 85
Website, 86 Enterprise Validation.**

Limits carried honestly in the registry (ADR-T012 §conséquences): no
execution engine ever (ordering ≠ calendar, readiness ≠ authorization,
approval ≠ delivery), the drift detector sees only RECORDED changes
(no live estate), results bounded to fixtures + the laboratory
dataset, no real enterprise governance workflow proven. Python 3.12,
stdlib + jsonschema/referencing.

## What this repository is

**Harch TSF (Transformation System Foundation)** — the contract AND
data core of the Harch Quantum-Safe Transformation System (programme
73–86): 19 active JSON Schema contracts (ADR-T001 wraps the frozen
engine contracts; 77 added the discovery set; 78 added the
cbom-1.0.0/provenance-1.1.0/dependency-1.1.0/asset-1.2.0 set; 79 added
assessment-1.0.0; 80 added migration-1.0.0; 81 adds
orchestration-1.0.0, additive), the 8-state observation ladder with
anti-silent-promotion enforced by schema and store (ADR-T002), a
versioned tenant-scoped SQLite store (ADR-T004/T005; migrations 1–13),
engine ingestion with version gates and unsupported-field reporting,
adapter ingestion with the three gates (ADR-T008), the CBOM
intelligence layer with its quality gates (ADR-T009), the assessment
layer with its five anti-confusion walls and the human passage
(ADR-T010), the migration intelligence layer with its six walls and
the human decision passage (ADR-T011), the orchestration layer with
its eight walls, the approval passages and the drift detector
(ADR-T012), the canonical KB sync (ADR-T006), and the operational
transformation registry (ADR-T007).

## Non-goals (still true)

No migration execution (never), no HTTP API (83), no UI (cryptomap
stays the console), no site changes. Python 3.12, stdlib +
jsonschema/referencing.
