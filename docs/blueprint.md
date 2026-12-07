# Harch Quantum-Safe Transformation System — Architecture Blueprint

**Chantier 73 — System Architecture & Transformation Blueprint.**
This document governs implementation for chantiers 74–85. It is derived
from a verified audit of the seven existing repositories (executed, not
assumed — see `registry/transformation.json` for the evidence pointers).

> **Renumbering (founder decision, 2026-12-08).** Chantier 75 was
> redirected by the founder to the SITE (live VLM QA of harchsecurity.tech,
> clôturé : `/platform` label duplication fixed, wall C 7/7 at 4/4,
> production verified — evidence in HarchCorp/harch-security
> `qa/chantier75/`). Discovery Infrastructure therefore takes chantier 76
> and the tail shifts by one: 77 Intelligence/CBOM, 78 Assessment, 79
> Migration Architecture, 80 Orchestration, 81 Governance, 82 Workspace,
> 83 Integration, 84 Website, 85 Enterprise Validation. The transition
> brief lives at `qa/chantier75/BRIEF-76.md`.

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
| 1 | Discovery Infrastructure | Multi-source discovery: source code, certs, TLS, SSH, PKI, cloud, imports — extensible adapters with explicit scope limits | **Engine** certfile+SSH+TLS collectors (e2e-tested); **site scanner** (deployed on the generated KB since 75) | 76 |
| 2 | Evidence & Cryptographic Inventory | Versioned, provenance-carrying inventory; evidence register; state ladder | **Engine** inventory + register (e2e-tested, lab dataset); **TSF contracts v1.0.0** (chantier 74) | 74 |
| 3 | Cryptographic Intelligence | CBOM, dependency graph, dependency explainability | **Engine** graph (frozen contract 1.0, 10 chains); **CryptoMap** app (CI-verified, undeployed) | 77 |
| 4 | Assessment & Risk Intelligence | Transparent scoring, readiness, prioritization, business context, CTI enrichment | **Engine** risk (e2e-tested, KB 37); **Sentinel** (CI-verified, 6 sources, 2135 records — not yet connected to crypto risk) | 78 |
| 5 | Migration Architecture | Target-state design, crypto-agility analysis, sequencing, decision records | Designed (this blueprint) | 79 |
| 6 | Migration Orchestration | Work packages, approvals, execution evidence, validation | Designed (this blueprint) | 80 |
| 7 | Continuous Governance | Drift detection, exceptions, policy, risk evolution, evidence freshness | Designed (this blueprint) | 81 |
| 8 | Client Operating Workspace | Engagements, clients, deliverables, approvals, audit history | **Engagement contract v1.0.0** (chantier 73); **public site** (deployed) | 82 |

Plus two cross-cutting chantiers: **83** (platform integration &
unification — resolves the KB drift class of defects for good), **84**
(complete website reconstruction), **85** (enterprise validation with a
controlled reference engagement end-to-end).

## 2. Component responsibilities (target)

**harch-crypto-engine** — the analysis core. Keeps: discovery collectors,
inventory, dependency graph (frozen contract), risk scoring, report/CBOM
export. Gains (76): an adapter interface so each collector declares scope
+ limits; (74) TSF contract conformance in its outputs. It stays
Python-stdlib-only (ADR-E002).

**harch-tsf** (this repo) — the contract and governance core: data
contracts, the maturity ladder, the transformation registry, the reference
engagement definition. Chantiers 74–82 build their subsystems HERE first
(contracts + validators + tests), then wire the engine/cryptomap/site to
them. No subsystem ships without a validated contract.

**harch-cryptomap** — the product application: renders inventories, graphs,
risk, and (later) the workspace. Currently a pure front-end over the engine
dataset. Chantiers 77→83 evolve it into the platform console. The Vercel
deployment remains founder-gated until 83.

**harch-sentinel** — external intelligence. Chantier 78 connects it to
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

**harch-security** — the public site. Chantier 73 added the platform
manifest page (truthful, labeled); chantier 75 closed the production VLM QA
sweep on it; chantier 84 does the full reconstruction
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

## 4. Sequence justification (74–85)

The dependency chain verified by the audit (numbering post-founder
redirection of 2026-12-08):

1. **74 (Data Foundation)** — everything reads/writes the contracts; must
   land before producers multiply. Resolves the KB-drift defect class by
   giving vendored copies a machine-checkable sync point.
2. **75 (Site QA in production)** — the founder's live mandate: VLM sweep
   of harchsecurity.tech, the `/platform` label duplication fixed,
   production verified on the generated KB (commits `6496e1a`, `a6f5311`).
3. **76 (Discovery Infrastructure)** — extends layer 1 with the adapter
   interface; needs 74's provenance model to declare each source's scope
   and limits. Brief: `qa/chantier75/BRIEF-76.md`.
4. **77 (Intelligence/CBOM)** — consumes discovery outputs through 74's
   contracts; the graph contract is already frozen and tested.
5. **78 (Assessment)** — needs 77's enriched assets; connects Sentinel
   (already CI-verified, waiting for this integration).
6. **79 (Migration Architecture)** — needs assessed, prioritized assets.
7. **80 (Orchestration)** — needs 79's plans to execute.
8. **81 (Governance)** — needs 80's execution records to monitor.
9. **82 (Client Workspace)** — needs all layers to have something to
   operate; the engagement contract already exists from 73.
10. **83 (Integration)** — unifies everything, resolves duplication; the
    KB-drift fix is its first deliverable.
11. **84 (Website)** — reconstructs the site around the REAL platform,
    with the registry as the truthfulness oracle.
12. **85 (Enterprise Validation)** — runs the reference engagement
    (`eng_labref001`) end-to-end and validates every maturity claim.

## 5. Agent policy (applies to every chantier)

Agents implement, test and document; they never: promote `inferred` to
`confirmed`, authorize their own production changes, send client data to
model providers, or mark a chantier complete without the evidence trail in
the registry. Where a decision has security/financial/legal/production
consequences, the approval boundary is the founder.

## 6. Current honest status (chantier 75 close — 2026-12-08)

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

Since the 74 close: the production scanner runs on the GENERATED KB
(live-verified by chantier 75: `api/scan` reports
`engine-v0.2.3+tls-ext`) — the old "production still on the old KB"
limit is closed; the site itself passed the founder-mandated production
VLM sweep (75). Next: chantier 76 executes the Discovery Infrastructure
on this repository per `qa/chantier75/BRIEF-76.md`.
