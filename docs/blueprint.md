# Harch Quantum-Safe Transformation System — Architecture Blueprint

**Chantier 73 — System Architecture & Transformation Blueprint.**
This document governs implementation for chantiers 74–86. It is derived
from a verified audit of the seven existing repositories (executed, not
assumed — see `registry/transformation.json` for the evidence pointers).

> **Renumbering (founder decisions, 2026-12-08 — two redirections).**
> First: chantier 75 was redirected to the SITE (live VLM QA of
> harchsecurity.tech, closed). Second: the founder redirected the
> follow-up to the site AGAIN (chantier 76 = the measured design-debt
> closure, closed — FAQ, micro-caps, line-rows, root bugs; evidence in
> HarchCorp/harch-security `qa/chantier76/`). Discovery Infrastructure
> therefore took TWO shifts (75 → 76 → 77) and EXECUTED as **chantier
> 77** (ADR-T008, `qa/chantier77/RAPPORT.md`). The tail shifts by one
> more: **78** Intelligence/CBOM, **79** Assessment, **80** Migration
> Architecture, **81** Orchestration, **82** Governance, **83**
> Workspace, **84** Integration, **85** Website, **86** Enterprise
> Validation. The transition brief (prepared as "76") lives at
> `qa/chantier75/BRIEF-76.md`.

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
| 1 | Discovery Infrastructure | Multi-source discovery: source code, certs, TLS, SSH, PKI, cloud, imports — extensible adapters with explicit scope limits | **Chantier 77 EXECUTED**: 4 TSF adapters (source-code/tls-config/ssh-config/lockfiles) with declared limits + coverage gate (ADR-T008); **Engine** certfile+SSH+TLS collectors (e2e-tested); **site scanner** (deployed on the generated KB since 75) | 77 |
| 2 | Evidence & Cryptographic Inventory | Versioned, provenance-carrying inventory; evidence register; state ladder | **Engine** inventory + register (e2e-tested, lab dataset); **TSF contracts v1.0.0** (chantier 74) | 74 |
| 3 | Cryptographic Intelligence | CBOM, dependency graph, dependency explainability | **Chantier 78 EXECUTED**: TSF CBOM builder cbom-1.0.0 with inherited blind spots, state-honest relations and executable quality gates (ADR-T009); **Engine** graph (frozen contract 1.0, 10 chains); **CryptoMap** app (CI-verified, undeployed) | 78 |
| 4 | Assessment & Risk Intelligence | Transparent scoring, readiness, prioritization, business context, CTI enrichment | **Engine** risk (e2e-tested, KB 37); **Sentinel** (CI-verified, 6 sources, 2135 records — not yet connected to crypto risk) | 79 |
| 5 | Migration Architecture | Target-state design, crypto-agility analysis, sequencing, decision records | Designed (this blueprint) | 80 |
| 6 | Migration Orchestration | Work packages, approvals, execution evidence, validation | Designed (this blueprint) | 81 |
| 7 | Continuous Governance | Drift detection, exceptions, policy, risk evolution, evidence freshness | Designed (this blueprint) | 82 |
| 8 | Client Operating Workspace | Engagements, clients, deliverables, approvals, audit history | **Engagement contract v1.0.0** (chantier 73); **public site** (deployed) | 83 |

Plus two cross-cutting chantiers: **84** (platform integration &
unification — resolves the KB drift class of defects for good), **85**
(complete website reconstruction), **86** (enterprise validation with a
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
   **76 (site debt closure)** — the founder's second live mandate: the
   measured design debts of the 75 report closed at the root (commits
   `8b841dd` + `381b648`, Verified — the renumbering cause).
3. **77 (Discovery Infrastructure)** — EXECUTED (2026-12-08): extends
   layer 1 with the adapter interface + the coverage gate on 74's
   provenance model (ADR-T008). Brief (prepared as "76"):
   `qa/chantier75/BRIEF-76.md`; report: `qa/chantier77/RAPPORT.md`.
4. **78 (Intelligence/CBOM)** — EXECUTED (2026-12-08): consumes the
   77 discovery outputs through 74's contracts with the coverage
   statements as the inherited blind-spot contract; the graph contract
   stays frozen — its vocabulary is wrapped additively
   (dependency-1.1.0, asset-1.2.0 — measured fixes of the same defect
   class). Report: `qa/chantier78/RAPPORT.md`; brief:
   `qa/chantier78/BRIEF-78.md`.
5. **79 (Assessment)** — needs 78's enriched assets; connects Sentinel
   (already CI-verified, waiting for this integration).
6. **80 (Migration Architecture)** — needs assessed, prioritized assets.
7. **81 (Orchestration)** — needs 80's plans to execute.
8. **82 (Governance)** — needs 81's execution records to monitor.
9. **83 (Client Workspace)** — needs all layers to have something to
   operate; the engagement contract already exists from 73.
10. **84 (Integration)** — unifies everything, resolves duplication; the
    KB-drift fix is its first deliverable.
11. **85 (Website)** — reconstructs the site around the REAL platform,
    with the registry as the truthfulness oracle.
12. **86 (Enterprise Validation)** — runs the reference engagement
    (`eng_labref001`) end-to-end and validates every maturity claim.

## 5. Agent policy (applies to every chantier)

Agents implement, test and document; they never: promote `inferred` to
`confirmed`, authorize their own production changes, send client data to
model providers, or mark a chantier complete without the evidence trail in
the registry. Where a decision has security/financial/legal/production
consequences, the approval boundary is the founder.

## 6. Current honest status (chantier 78 close — 2026-12-08)

The intelligence layer is operational: 17 active contracts (13 + the
additive 78 set: cbom-1.0.0, provenance-1.1.0, dependency-1.1.0,
asset-1.2.0), the versioned tenant-scoped store (migrations 1–10 — the
evidence table is now tenant-scoped), engine + adapter ingestion with
the executable gates, and the CBOM layer with its nine quality gates
(ADR-T009). Both founder demonstrations of 74/77 still pass 8/8, and
the 78 CBOM demonstration passes 8/8 by execution
(qa/chantier78/demo-cbom.json). Registry: 32 components, 31/31
executable proofs passing (verify.py --self, registry-ops excluded by
construction). Layer mapping: layers 1–2 implemented+tested (77),
layer 3 implemented+tested locally (78 — TSF side; the engine graph
and CryptoMap app were already there); layers 4–8 remain designed
(their chantiers); the public site carries the honest manifest. Next:
chantier 79 (Assessment) consumes the CBOM with its inherited blind
spots and its never-confirmed relations — the assessment will know
which angles are dark BEFORE it scores.

Since the 74 close: the production scanner runs on the GENERATED KB
(live-verified by chantier 75: `api/scan` reports
`engine-v0.2.3+tls-ext`) — the old "production still on the old KB"
limit is closed; the site itself passed the founder-mandated production
VLM sweep (75) and the measured design-debt closure (76, commits
`8b841dd` + `381b648`, Verified). Chantier 78 closed the first
intelligence floor on the 77 discovery outputs — the CBOM with its
inherited blind-spot contract is what chantier 79 (Assessment) will
score against.
