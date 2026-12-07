# Harch Quantum-Safe Transformation System — Architecture Blueprint

**Chantier 73 — System Architecture & Transformation Blueprint.**
This document governs implementation for chantiers 74–84. It is derived
from a verified audit of the seven existing repositories (executed, not
assumed — see `registry/transformation.json` for the evidence pointers).

Strategic reference: the publicly documented IBM Quantum Safe operating
model (discovery → inventory/CBOM → risk → transformation services →
governance). We reconstruct the *capabilities and operating model*, with
our own architecture, our own IP (the engine, the frozen graph contract,
the register methodology) — never their proprietary code or internal tools.

## 0. Principle: the engagement drives the platform

The platform exists to deliver five real services (see
`commercial-model.md`). Every component must trace to a step of the
engagement lifecycle:

```
engagement → authorization → discovery → evidence → inventory →
assessment → target architecture → migration program → execution →
validation → continuous governance
```

## 1. The eight layers and where they live today

| # | Layer | Target capability | Exists today (verified) | Owner chantier |
|---|---|---|---|---|
| 1 | Discovery Infrastructure | Multi-source discovery: source code, certs, TLS, SSH, PKI, cloud, imports — extensible adapters with explicit scope limits | **Engine** certfile+SSH+TLS collectors (e2e-tested); **site scanner** (deployed, KB drift) | 75 |
| 2 | Evidence & Cryptographic Inventory | Versioned, provenance-carrying inventory; evidence register; state ladder | **Engine** inventory + register (e2e-tested, lab dataset); **TSF contracts v1.0.0** (this chantier) | 74 |
| 3 | Cryptographic Intelligence | CBOM, dependency graph, dependency explainability | **Engine** graph (frozen contract 1.0, 10 chains); **CryptoMap** app (CI-verified, undeployed) | 76 |
| 4 | Assessment & Risk Intelligence | Transparent scoring, readiness, prioritization, business context, CTI enrichment | **Engine** risk (e2e-tested, KB 37); **Sentinel** (CI-verified, 6 sources, 2135 records — not yet connected to crypto risk) | 77 |
| 5 | Migration Architecture | Target-state design, crypto-agility analysis, sequencing, decision records | Designed (this blueprint) | 78 |
| 6 | Migration Orchestration | Work packages, approvals, execution evidence, validation | Designed (this blueprint) | 79 |
| 7 | Continuous Governance | Drift detection, exceptions, policy, risk evolution, evidence freshness | Designed (this blueprint) | 80 |
| 8 | Client Operating Workspace | Engagements, clients, deliverables, approvals, audit history | **Engagement contract v1.0.0** (this chantier); **public site** (deployed) | 81 |

Plus two cross-cutting chantiers: **82** (platform integration &
unification — resolves the KB drift class of defects for good), **83**
(complete website reconstruction), **84** (enterprise validation with a
controlled reference engagement end-to-end).

## 2. Component responsibilities (target)

**harch-crypto-engine** — the analysis core. Keeps: discovery collectors,
inventory, dependency graph (frozen contract), risk scoring, report/CBOM
export. Gains (75): an adapter interface so each collector declares scope
+ limits; (74) TSF contract conformance in its outputs. It stays
Python-stdlib-only (ADR-E002).

**harch-tsf** (this repo) — the contract and governance core: data
contracts, the maturity ladder, the transformation registry, the reference
engagement definition. Chantiers 74-81 build their subsystems HERE first
(contracts + validators + tests), then wire the engine/cryptomap/site to
them. No subsystem ships without a validated contract.

**harch-cryptomap** — the product application: renders inventories, graphs,
risk, and (later) the workspace. Currently a pure front-end over the engine
dataset. Chantiers 76→82 evolve it into the platform console. The Vercel
deployment remains founder-gated until 82.

**harch-sentinel** — external intelligence. Chantier 77 connects it to
cryptographic risk as *enrichment with provenance* — a Sentinel record may
inform an assessment, never silently become a fact about a client asset.

**harch-crypto-lab** — mathematical research, strictly separate
(ADR-E004). Feeds methodology, never runs in the operational path.

**harch-crypto-docs** — ADRs and methodology. The T-series (this repo)
documents platform decisions; E-series stays engine-scoped. Cross-links
are mandatory.

**harch-recovery-vault** — the durability rule: no important work lives
only in the sandbox. Every chantier's output is committed and pushed before
the session ends.

**harch-security** — the public site. Chantier 73 adds the platform
manifest page (truthful, labeled); chantier 83 does the full reconstruction
around the real platform.

## 3. The data spine (contracts, not databases)

Chantier 74 implements persistence; the contracts land first and stay
versioned:

- `asset-1.0.0` — wraps engine inventory kinds; adds environment,
  lifecycle, ownership, business context.
- `observation-1.0.0` — the unit of truth; eight states; supersede chain
  (history preserved, never overwritten).
- `provenance-1.0.0` — mandatory on every observation/dependency;
  `model-generated` is a distinct source type (no silent promotion).
- `dependency-1.0.0` — frozen engine edge vocabulary + TSF extensions.
- `engagement-1.0.0` — authorization is first-class; no discovery outside
  a granted scope, ever.
- `component-registry-1.0.0` — the maturity ladder and evidence pointers.

Versioning rule: additive changes bump the minor (1.1.0); breaking changes
require a new $id and a migration note; frozen engine contracts
(`harch-crypto-dependency-graph/1.0`) are never edited — only wrapped.

## 4. Sequence justification (74–84)

The dependency chain verified by the audit:

1. **74 (Data Foundation)** — everything reads/writes the contracts; must
   land before producers multiply. Resolves the KB-drift defect class by
   giving vendored copies a machine-checkable sync point.
2. **75 (Discovery)** — extends layer 1 with the adapter interface; needs
   74's provenance model to declare each source's scope and limits.
3. **76 (Intelligence/CBOM)** — consumes discovery outputs through 74's
   contracts; the graph contract is already frozen and tested.
4. **77 (Assessment)** — needs 76's enriched assets; connects Sentinel
   (already CI-verified, waiting for this integration).
5. **78 (Migration Architecture)** — needs assessed, prioritized assets.
6. **79 (Orchestration)** — needs 78's plans to execute.
7. **80 (Governance)** — needs 79's execution records to monitor.
8. **81 (Client Workspace)** — needs all layers to have something to
   operate; the engagement contract already exists from 73.
9. **82 (Integration)** — unifies everything, resolves duplication; the
   KB-drift fix is its first deliverable.
10. **83 (Website)** — reconstructs the site around the REAL platform,
    with the registry as the truthfulness oracle.
11. **84 (Enterprise Validation)** — runs the reference engagement
    (`eng_labref001`) end-to-end and validates every maturity claim.

## 5. Agent policy (applies to every chantier)

Agents implement, test and document; they never: promote `inferred` to
`confirmed`, authorize their own production changes, send client data to
model providers, or mark a chantier complete without the evidence trail in
the registry. Where a decision has security/financial/legal/production
consequences, the approval boundary is the founder.

## 6. Current honest status (chantier 74 close)

The data foundation is operational: 9 active contracts (v1.1 additive),
a versioned tenant-scoped store, engine ingestion with zero-loss
round-trip (machine-verified), the CryptoMap export with semantic
equivalence, the canonical KB sync with drift wall, and an executable
registry (21 components, all proofs passing — ADR-T007). The founder's
8-step reference demonstration passes 8/8 by execution
(qa/chantier74/demo-reference.json). Layer mapping updated: layer 2 is
now implemented+tested end-to-end on the reference estate; layers 5–8
remain designed (their chantiers); the public site carries the honest
manifest. Verified maturities live in `registry/transformation.json` —
designed means designed, deployed means deployed.
