# TSF_STATE

## Status

Chantier 78 (Cryptographic Intelligence & CBOM) complete — the
intelligence layer over the 77 discovery outputs is OPERATIONAL, with
the founder's verdict made executable: a CBOM is NOT a JSON dump of
detected algorithms. **111/111 pytest** (78 prior + 33 new
test_cbom), **8/8 founder demonstration steps executed**
(qa/chantier78/demo-cbom.py: estate built in the authorized perimeter,
versioned normalization, relations with states, contract validation,
inherited blind spots, three dishonest-CBOM refusals, export→re-ingest
immutability, tenant isolation). **Registry: 31/31 components with
executable proofs passing** (registry/verify.py --self; 32 components,
+6 chantier 78).

Delivered (see ADR-T009 and qa/chantier78/RAPPORT.md): contract
cbom-1.0.0 (blind_spots REQUIRED and INHERITED from the consumed runs'
coverage statements — a CBOM claiming no blind spot is INVALID;
inferred relations REQUIRE a basis; confirmed REQUIRE evidence;
functions are projections of real observations, each carrying its basis
observation id); provenance-1.1.0 (source_type 'cbom-derivation' — a
derived relation is a first-class source class, distinct from
model-generated and from every discovery source); the builder
tsf/cbom.py (versioned normalization map — unmapped names verbatim and
COUNTED, never rewritten; engine edges carried VERBATIM (confirmed,
evidence at the back); derived joins (import↔manifest by name,
declared-path by exact equality) carried INFERRED with an explicit
basis and confidence — NEVER presented as confirmed, whatever is
attached; NO migrates-to ever emitted by 78; dangling references
declared, never silent); nine executable quality gates at
build/record/verify (invented identities, promoted derivations,
stripped blind spots, count lies — all REFUSED); export → verify →
re-ingest immutability (same content-addressed evidence id in any
tenant).

Three root defects of the same engine-vocabulary class, MEASURED then
fixed additively during the chantier: dependency-1.1.0 (the 2
'issued_by' edges, the stored 'id' field, and the sys/#/algo endpoint
vocabulary all failed dependency-1.0.0 silently); asset-1.2.0 (21/39
stored graph-node assets failed the v1.1 id pattern; kind 'system' was
outside the enum); store migration 10 (the evidence table's GLOBAL id
key made same-bytes re-ingestion by a second tenant crash — a tenancy
defect caught by the founder's axis #4; now composite (org_id, id)).

The founder's four 77-audit axes are executable walls of 78:
perimeter realpath gate (symlink escapes and in-glob traversals
refused BEFORE any byte is read — axis #1); the tricky FP/FN fixtures
(two measured false negatives fixed in adapter-source-code-1.1.0 —
case-insensitive literals, sha384 references — version bumped per the
reproducibility rule — axis #2); run-identity-distinct-from-content
tests (axis #3); the export/re-ingest round-trip (axis #4).

The 74/77 baselines are preserved and still green: demo-74 8/8,
demo-77 8/8, all suites pass (engine 104/104, cryptomap 44/44, kb
10/10, sentinel 77/77), the site e2e wall re-passed 109/109 against
the UNCHANGED production build served locally (the site was NOT
touched — the founder's separation directive respected).

Numbering tail: **79 Assessment/Sentinel, 80 Migration Architecture,
81 Orchestration, 82 Governance, 83 Workspace, 84 Integration,
85 Website, 86 Enterprise Validation.**

Limits carried honestly in the registry (ADR-T009 §conséquences): no
assessment/risk logic (79), no migration layer (80), no HTTP API (83),
no UI, CBOM quality gates not yet in CI (82), coverage/CBOM not yet
exposed to the public site (85). Python 3.12, stdlib +
jsonschema/referencing.

## What this repository is

**Harch TSF (Transformation System Foundation)** — the contract AND
data core of the Harch Quantum-Safe Transformation System (programme
73–86): 17 active JSON Schema contracts (ADR-T001 wraps the frozen
engine contracts; 77 added the discovery set; 78 adds cbom-1.0.0 +
provenance-1.1.0 + dependency-1.1.0 + asset-1.2.0, all additive), the
8-state observation ladder with anti-silent-promotion enforced by
schema and store (ADR-T002), a versioned tenant-scoped SQLite store
(ADR-T004/T005; migrations 1–10), engine ingestion with version gates
and unsupported-field reporting, adapter ingestion with the three gates
(ADR-T008), the CBOM intelligence layer with its quality gates
(ADR-T009), the canonical KB sync (ADR-T006), and the operational
transformation registry (ADR-T007).

## Non-goals (still true)

No assessment/scoring logic (chantier 79), no migration plans (80),
no HTTP API (83), no UI (cryptomap stays the console), no site
changes. Python 3.12, stdlib + jsonschema/referencing.
