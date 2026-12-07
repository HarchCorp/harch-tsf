# The Harch Commercial Operating Model

**Chantier 73.** Five offerings, one platform, one engagement lifecycle.
The software serves the services; the services determine the software
(see `blueprint.md` §0). Module names below are the **platform vocabulary**
from chantier 73 onward — the site (chantier 83), the workspace (81) and
the contracts use these names.

## Module names (platform vocabulary)

| Module | Layer | What it is |
|---|---|---|
| **Harch Discovery** | 1 | Multi-source cryptographic discovery (adapters: files, TLS, SSH, source code, imports — each declaring scope + limits) |
| **Harch Inventory** | 2 | The versioned, evidence-backed cryptographic inventory + business-context register |
| **Harch CBOM** | 3 | Normalized Cryptographic Bill of Materials + dependency graph (frozen contract 1.0 inside) |
| **Harch Risk Intelligence** | 4 | Transparent NIST IR 8547 scoring, readiness, prioritization; Sentinel enrichment with provenance |
| **Harch Migration Architect** | 5–6 | Target-state design, crypto-agility analysis, migration programs and their orchestration |
| **Harch Governance** | 7 | Continuous posture management: drift, exceptions, risk evolution |
| **Harch Workspace** | 8 | The client and operator environment: engagements, authorizations, deliverables, approvals |

Underlying engines keep their repository names (harch-crypto-engine,
harch-cryptomap, harch-sentinel) — module names are product-level, not
repo renames.

## The five offerings

### 1. PQC Exposure & Discovery
**Problem**: you don't know where RSA/ECC actually lives.
**Uses**: Discovery + Inventory. **Lifecycle**: scoped → authorized →
discovery.
**Deliverables**: discovery report · initial inventory · evidence
register · coverage & limitation statement · initial exposure summary.
**Today (registry-honest)**: engine collectors e2e-tested on lab estate;
public scanner deployed (1 host, external view, KB resync pending). First
real engagements scoped per the assessment offer published on the site.

### 2. PQC Readiness Assessment
**Problem**: you know what exists, not what it means.
**Uses**: CBOM + Risk Intelligence. **Lifecycle**: assessment.
**Deliverables**: validated inventory · risk assessment · dependency
analysis · business-criticality context · readiness assessment ·
prioritized recommendations.
**Today**: risk engine e2e-tested (KB 37, TS parity), dependency graph 10
chains on lab dataset — the published `/pqc-assessment` offer maps here.

### 3. PQC Migration Architecture
**Problem**: knowing the risk is not a plan.
**Uses**: Migration Architect (design half). **Lifecycle**: planning.
**Deliverables**: target architecture · migration strategy ·
dependency-aware roadmap · compatibility assessment · technical decision
records · testing & validation plan.
**Today**: designed (chantier 78 builds it).

### 4. PQC Migration Program
**Problem**: plans fail without controlled execution.
**Uses**: Migration Architect (orchestration half). **Lifecycle**:
execution → validation.
**Deliverables**: work packages · milestones · implementation records ·
testing evidence · approval records · migration validation · program
reporting.
**Today**: designed (chantier 79). Production changes require explicit
human authorization — architecturally enforced, not procedural.

### 5. Cryptographic Posture Management
**Problem**: a one-time assessment decays immediately.
**Uses**: Governance. **Lifecycle**: governance (continuous).
**Deliverables**: updated inventory · change monitoring · risk evolution ·
governance reporting · exception tracking · continuous assessment.
**Today**: designed (chantier 80).

## Engagement → platform mapping

```
engagement (Workspace) → authorization (Workspace, first-class)
  → discovery runs (Discovery adapters, in-scope only)
  → observations + evidence (Inventory)
  → CBOM + graph (CBOM) → scoring (Risk Intelligence)
  → target + roadmap (Migration Architect) → program (Migration Architect)
  → drift & governance (Governance) → client sees all (Workspace)
```

## Pricing posture (unchanged from site chantier 35/71)

Published fixed fees for the assessment tiers stay the single public
price point until chantier 83 extends the commercial pages. The platform
must never force a pricing change; offerings 3-5 get published pricing
when they become deliverable, not before.

## Truthfulness rule

Every offering page claim maps to a registry entry with sufficient
maturity. Today that means: offering 1-2 claims are anchored in deployed /
e2e-tested components; offerings 3-5 are presented as *development
programs* on the site until their chantiers close. The site manifest page
(chantier 73) states exactly this.
