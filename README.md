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
| `contracts/` | JSON Schema (draft 2020-12) — one file per core entity |
| `validator/` | `tsf.py` — validating loader used by every consumer |
| `tests/` | pytest suite: schema conformance + real-data validation |
| `examples/` | Contract-valid documents derived from engine v0.2.3 dataset |
| `registry/` | `transformation.json` — the program's machine-readable record |
| `docs/` | Blueprint, ADRs (T-series), commercial model, site IA |

## Status (chantier 73)

Designed + implemented + locally tested (see `tests/`). This repository is
a foundation: the deep capabilities it describes are delivered by chantiers
74–84, each with its own evidence.
