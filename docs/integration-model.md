# TSF Integration Model (chantier 74)

How the ecosystem components exchange cryptographic transformation
data — evaluated against mandate §9 (event and integration
architecture), decided for the current scale.

## Decision: file-based contracts + library calls, no broker

The sandbox and the current operating reality (single operator,
batch-oriented engine runs, static-ish datasets) do not justify a
message broker. The integration model is:

```
                    ┌─────────────────┐
                    │ harch-crypto-   │  CANONICAL PRODUCER
                    │ engine (v0.2.3) │  (inventory/register/graph/report/cbom)
                    └────────┬────────┘
                             │ engine artifacts (frozen contracts)
                             ▼
                   ┌──────────────────┐
                   │ tsf.ingest       │  CONTROLLED INGESTION
                   │ (version gate,   │  (provenance preserved, unsupported
                   │  provenance)     │   fields reported, idempotent ids)
                   └────────┬─────────┘
                            ▼
                ┌───────────────────────┐
                │ TSF STORE (SQLite)    │  SINGLE SOURCE OF OPERATIONAL TRUTH
                │ tenant-scoped,        │  (versioned, audited, evidence
                │ versioned, evidence   │   content-addressed)
                └───────┬───────┬───────┘
                        │       │
        export_cryptomap│       │ (chantier 76+: CBOM API, assessment reads)
                        ▼       ▼
              ┌──────────────┐  ┌──────────────┐
              │ harch-       │  │ future:      │
              │ cryptomap    │  │ assessment,  │
              │ (44/44 on    │  │ migration,   │
              │ TSF export)  │  │ governance   │
              └──────────────┘  └──────────────┘
```

## Sync rules (ADR-T006)

- The scanner KB is GENERATED from the engine (never hand-edited).
- Drift detection runs in CI (`test_kb_sync.py` — 10/10).
- Dataset pinning stays (cryptomap pins an engine version); the TSF
  export adds a provenance document stating the exact run.

## What each integration MUST declare

1. **Ownership** : which component produces which artifact.
2. **Contract** : the schema + version (TSF contracts or frozen
   engine formats).
3. **Sync mechanism** : generated / ingested / pinned — never
   "copied and hope".
4. **Drift detection** : which test fails when they diverge.

## Re-evaluation triggers (when to move to queues/APIs)

- Multiple concurrent operators writing the same engagement →
  PostgreSQL + API (chantier 81).
- Discovery adapters running long/async jobs → job table in the
  store first, broker only if cross-process scheduling demands it.
- Sentinel enrichment (chantier 77) : pull-based at first (records
  are committed snapshots), event-driven only if freshness
  requirements emerge.

Each trigger is a documented re-evaluation, not a silent
infrastructure drift.
