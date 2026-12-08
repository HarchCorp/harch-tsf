# TSF_STATE

## Status

Chantier 80 (Multi-hop Dependency Intelligence & Migration
Foundations) complete — the consequence layer over the 79 assessment
is OPERATIONAL: the founder's verdict made executable (« passer de
l'analyse d'actifs à la compréhension de l'architecture et des
conséquences de sa transformation », with the rule « ne pas
construire prématurément un moteur qui prétend planifier et exécuter
toutes les migrations »). **177/177 pytest** (145 + 32 new
test_migration), **8/8 founder demonstration steps executed**
(qa/chantier80/demo-migration.py: reference estate built in the
authorized perimeter, multi-hop propagation, explicit paths with
proofs and states per hop, the degraded chain kept potential, observed
constraints, foundations with the human passage, export→re-ingest
immutability, tenant isolation). **Registry: 36 components, 36/36
executable proofs passing** (verify.py; the placeholder
migration-architecture was CONVERTED into the real engine component
+ migration-contract + migration-foundations).

Delivered (see ADR-T011 and qa/chantier80/RAPPORT-80.md): contract
migration-1.0.0 (hop conditionals — a confirmed hop carries the
relation's evidence_ref, an inferred hop its derivation basis; path
state = weakest edge, inferred_hops counted; blast-radius state
confirmed ONLY via an entirely-confirmed path; scenario statuses
['drafted'], work-package statuses with the decided_by conditional;
inherited uncertainties REQUIRED per scenario); the engine
tsf/migration.py (consumes the RECORDED assessment by id — 77→78→79→80
stratified, it never re-observes; depth-bounded walk over the CBOM
relations with the bound DECLARED, truncated paths COUNTED; every hop
cites its real CBOM relation; the 79's one-hop impacts preserved —
never contradicted); the six anti-confusion walls executable and
REFUSING by execution (promoted chain with fabricated proof, fabricated
hop, approved-without-passage, migrates-to present, emptied
limitations, scenario-certain-with-uncertain-radius); observed
migration constraints (69 on the reference estate — including the
JOSE/PQC standardization incompatibility); migration foundations
(37 drafted scenarios inheriting the 79 priorities verbatim + 37
proposed work packages, published-class targets only, confirmed scope
SEPARATE from uncertain scope) with the human decision passage
(request → settle; the engine never settles its own); store migration
12 (migrations table, tenant-scoped, assessment-indexed).

Governance note (session 28): the announced-commit checker used the
aggregated endpoint that returns verification: null on this account —
the low-level /git/commits endpoint carries the true Verified (valid)
answer; the instrument was fixed BEFORE execution (measure with an
exact instrument).

Numbering tail: **81 Orchestration, 82 Governance/CI, 83 API, 84
Integration, 85 Website, 86 Enterprise Validation.**

Limits carried honestly in the registry (ADR-T011 §conséquences): no
orchestration/execution/scheduling of migrations (81), no
implementation-level targets (algorithm version/parameters/library —
class-level proposals only), no HTTP API (83), no UI, CBOM/assessment/
migration quality gates not yet in CI (82), not yet exposed to the
public site (85). Python 3.12, stdlib + jsonschema/referencing.

## What this repository is

**Harch TSF (Transformation System Foundation)** — the contract AND
data core of the Harch Quantum-Safe Transformation System (programme
73–86): 18 active JSON Schema contracts (ADR-T001 wraps the frozen
engine contracts; 77 added the discovery set; 78 added the
cbom-1.0.0/provenance-1.1.0/dependency-1.1.0/asset-1.2.0 set, all
additive; 79 added assessment-1.0.0; 80 adds migration-1.0.0,
additive), the 8-state observation ladder with anti-silent-promotion
enforced by schema and store (ADR-T002), a versioned tenant-scoped
SQLite store (ADR-T004/T005; migrations 1–12), engine ingestion with
version gates and unsupported-field reporting, adapter ingestion with
the three gates (ADR-T008), the CBOM intelligence layer with its
quality gates (ADR-T009), the assessment layer with its five
anti-confusion walls and the human passage (ADR-T010), the migration
intelligence layer with its six walls and the human decision passage
(ADR-T011), the canonical KB sync (ADR-T006), and the operational
transformation registry (ADR-T007).

## Non-goals (still true)

No migration orchestration or execution (chantier 81), no CI wiring
(82), no HTTP API (83), no UI (cryptomap stays the console), no site
changes. Python 3.12, stdlib + jsonschema/referencing.
