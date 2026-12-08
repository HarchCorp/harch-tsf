# TSF_STATE

## Status

Chantier 82 (Governance, CI & Continuous Integrity) complete — the
Continuous Integrity layer is OPERATIONAL: the founder's verdict made
executable (« rendre les garanties des chantiers 77 à 81
systématiquement vérifiables et empêcher leur régression », with the
limits « ce chantier ne doit pas devenir une nouvelle couche abstraite
de gouvernance » and « le 82 ne doit pas simplement ajouter 50 tests —
les garanties accumulées deviennent des propriétés permanentes du
cycle de développement »). **250/250 pytest** (223 + 27 new
test_integrity), **8/8 founder demonstration steps executed**
(qa/chantier82/demo-integrity.py: the seven mandatory gates executed
for real with deterministic digests, the CBOM contract compat break
DETECTED, the 8/8 regression probes REFUSED, the earlier-layer
sabotage (emptied 80 limitations) making the battery NON-conform with
the failure declared then restored to conform, the SQL-tampered
evidence DETECTED by the provenance scan, the hidden-staleness/
auto-approval/execution-vocabulary refusals, the release attestation
recorded BY RE-EXECUTION with the four forgeries REFUSED — including
the internally-consistent lie only a real re-execution can catch, the
export→re-ingest immutability in two tenants, rival blind, the
quintuple inheritance).

Delivered (see ADR-T013 and qa/chantier82/RAPPORT-82.md): the
MANDATORY BATTERY integrity-battery-1.0.0 (tsf/integrity.py) — seven
gates, every one executed at every run, no cached results, no partial
profiles: contracts-wellformed (22 files, draft 2020-12), examples-
valid (16/16 witnesses), contract-manifest (the 22 contract files
FROZEN by their sha256 manifest pinned in the engine — any byte change
detected), chain-replay (the stratified chain 77→78→79→80→81 replayed
end-to-end on the real fixtures + laboratory dataset, every layer
RECORDED with its gates passing — an earlier-layer regression fails
here with the failure recorded in the gate and declared in the
limitations), regression-probes (8 probes attacking the walls of
74/78/79/80/81 through the public APIs — each MUST be refused: the
store ladder, the CBOM derivation promotion, the assessment impact
promotion, the migration chain promotion, the never-auto-approved
arrival, the execution vocabulary, the hidden staleness, the evidence
sha lie), provenance-integrity (every evidence row re-hashed from its
bytes, every recorded layer document revalidated — direct SQL
tampering DETECTED), registry-integrity (the registry contract-valid,
every evidence well-formed, the file pinned by its own sha256 — a
silent maturity edit detected). The RELEASE ATTESTATION contract
release-1.0.0 (the recorded, reproducible, traceable validation
state: verdict 'conform' ⇔ every mandatory gate ok — contract
conditional + walls; every gate carries mandatory+executed+its digest
over stable facts; the re-execution at record time compares codes,
outcomes, facts and digests gate by gate — a fabricated attestation,
even internally consistent, is REFUSED). The attestation's own walls:
battery-set-exact, battery-executed-consistent, verdict-honest,
contracts-frozen, no-production-claim (production vocabulary REFUSED +
the declared limit REQUIRED), limits-quintuple-inherited (CBOM blind
spots + 5 assessor + 6 migration engine + 7 orchestration engine + 5
integrity engine limits, verbatim), counts-consistent. Store migration
14 (releases table, tenant-scoped). The example
examples/release__reference.json is a REAL attestation whose own file
is one of the 16 witnesses it attests valid.

Numbering tail: **83 API, 84 Integration, 85 Website, 86 Enterprise
Validation.** After 82 the founder's strategic arbitration: Direction
produit (the commercial integrated experience) vs Direction terrain
(confronting the chain to a representative real environment) — « 82,
puis validation terrain et parcours produit. Pas une succession
indéfinie de moteurs internes. »

Limits carried honestly in the registry (ADR-T013 §conséquences): the
attestation proves the LABORATORY battery over the reference dataset —
no production, deployment or customer claim (no-production-claim,
REQUIRED declared); point-in-time — a later regression is caught by
the NEXT battery run; battery bounded to harch-tsf (the multi-repo
suites run as separate chantier-report steps, never attestation
claims); hosted CI (scheduled runs, PR blocking) NOT wired — the
battery is the single CI-ready entry point, declared as a limit; the
contracts and the registry are frozen by pinned sha256 manifests — any
change (even benign) fails the battery until a conscious re-pin.
Python 3.12, stdlib + jsonschema/referencing.

## What this repository is

**Harch TSF (Transformation System Foundation)** — the contract AND
data core of the Harch Quantum-Safe Transformation System (programme
73–86): 20 active JSON Schema contracts (ADR-T001 wraps the frozen
engine contracts; 77 added the discovery set; 78 added the
cbom-1.0.0/provenance-1.1.0/dependency-1.1.0/asset-1.2.0 set; 79 added
assessment-1.0.0; 80 added migration-1.0.0; 81 added
orchestration-1.0.0; 82 adds release-1.0.0, additive), the 8-state
observation ladder with anti-silent-promotion enforced by schema and
store (ADR-T002), a versioned tenant-scoped SQLite store
(ADR-T004/T005; migrations 1–14), engine ingestion with version gates
and unsupported-field reporting, adapter ingestion with the three
gates (ADR-T008), the CBOM intelligence layer with its quality gates
(ADR-T009), the assessment layer with its five anti-confusion walls
and the human passage (ADR-T010), the migration intelligence layer
with its six walls and the human decision passage (ADR-T011), the
orchestration layer with its eight walls, the approval passages and
the drift detector (ADR-T012), the continuous integrity battery with
its seven mandatory gates and the release attestations recorded by
re-execution (ADR-T013), the canonical KB sync (ADR-T006), and the
operational transformation registry (ADR-T007).

## Non-goals (still true)

No migration execution (never), no HTTP API (83), no UI (cryptomap
stays the console), no site changes, no hosted CI wiring (declared
limit — the battery is the CI-ready entry point). Python 3.12,
stdlib + jsonschema/referencing.
