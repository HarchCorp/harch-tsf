# TSF_STATE

## Status

Chantier 73 complete — contracts v1.0.0 **implemented and locally tested**
(17/17 pytest: schema conformance on real engine-v0.2.3-derived examples,
invalid-document rejection, registry validation, anti-silent-promotion,
frozen-vocabulary preservation). Blueprint, ADRs T001–T003, commercial
model and site IA authored. Registry: 16 components across the 8 layers,
each with verified maturity. The public site gained the /platform manifest
page (honest module labels; cold-reader wall 4/4). Last updated 2026-12-07.

## What this repository is

**Harch TSF (Transformation System Foundation)** — the contract and
governance core of the Harch Quantum-Safe Transformation System (programme
73–84). Single home of: the core data contracts (asset / observation /
provenance / dependency / engagement / component-registry), the validating
loader, the transformation registry, and the program's architectural
decisions (T-series ADRs; the E-series stays engine-scoped in
harch-crypto-docs).

## Non-goals

No persistence, no API server, no UI here. Chantiers 74–81 build their
subsystems on these contracts; TSF stays the place where the vocabulary
and its validation live. Python 3.12, stdlib + jsonschema/referencing
only.
