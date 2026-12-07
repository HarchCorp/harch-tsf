# Harch TSF — Transformation System Foundation

**The data-contract and governance core of the Harch Quantum-Safe
Transformation System** (programme chantiers 73–84).

TSF is the single place where the platform's shared vocabulary lives:
the core data contracts (asset, observation, evidence, provenance,
dependency, engagement), their JSON Schemas, a validating loader, and the
machine-readable transformation registry that tracks every component of the
program across repositories.

## Design rules

1. **Wrap, never break** — the frozen engine contracts
   (`harch-crypto-dependency-graph/1.0`, engine inventory/report/CBOM
   formats) keep their exact shape. TSF contracts reference them; they do
   not replace them.
2. **Provenance is not optional** — every observation carries its source,
   method, timestamp and validation state. Nothing becomes a fact without
   evidence.
3. **Eight states, one vocabulary** — confirmed / declared / inferred /
   unknown / invalidated / requires-human-validation / simulated /
   illustrative. One ladder, used by every layer and the public site.
4. **No silent promotion** — agents and modules may produce `inferred`
   observations; only a human or an explicit validation rule promotes them
   to `confirmed`.

## Layout

| Path | Role |
|---|---|
| `contracts/` | JSON Schema (draft 2020-12) — 9 active contracts + v1.0 archives |
| `validator/` | `tsfvalidate.py` — validating loader (offline $ref resolution) |
| `src/tsf/` | The operational package: `states` (8-state ladder + transitions), `ids` (deterministic), `store` (versioned SQLite, tenant-scoped), `ingest` (engine → TSF), `roundtrip` (semantic-equivalence checks) |
| `tests/` | 49 pytest cases: contracts, state machine, persistence, adversarial tenancy, real-data round-trip, reproducibility |
| `examples/` | Contract-valid documents derived from engine v0.2.3 dataset |
| `registry/` | `transformation.json` (21 components) + `verify.py` — EXECUTES every proof |
| `scripts/` | `sync_kb.py` (canonical KB → public scanner, ADR-T006), `build_reference.py`, `export_cryptomap.py` |
| `qa/chantier74/` | Reference store, exports, the 8-step founder demonstration, registry verification |
| `docs/` | Blueprint, ADRs T001–T007, commercial model, site IA, security, integration model |

## Status (chantier 74 — data foundation delivered)

Implemented + locally tested, with the full downstream path proven by
execution: engine v0.2.3 outputs → TSF ingestion (zero semantic loss,
machine-verified) → versioned tenant-scoped persistence → export in the
frozen engine formats → harch-cryptomap passes 44/44 vitest on the TSF
export. The public scanner KB is regenerated from the canonical engine
KB (drift impossible to reintroduce silently). The transformation
registry carries executable proofs — 21/21 pass. Deep capabilities
(assessment, migration, governance, workspace) are chantiers 77–81.
