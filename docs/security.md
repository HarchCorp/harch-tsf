# TSF Security & Privacy Documentation (chantier 74)

Mandate §12 requires accurate documentation of what is stored, where,
for how long and under which controls. This document states the facts
of the implemented foundation — no unsupported claims.

## What is stored

| Data | Where | Sensitivity | Retention |
|---|---|---|---|
| Organizations (name, kind, contacts) | `organizations` table | Client identity — confidential | Engagement lifetime + legal retention |
| Engagements (scope, approvals, deliverable refs) | `engagements` (versioned) | Contractual — confidential | Engagement lifetime |
| Assets & observations (locations, algorithms, key sizes, SPKI hashes) | `assets`, `observations` (versioned) | Client security posture — confidential | Engagement lifetime |
| Dependencies (graph edges + provenance) | `dependencies` (versioned) | Client architecture — confidential | Engagement lifetime |
| Evidence (raw engine outputs, certs material as scanned) | `evidence` (immutable, content-addressed, bytes in BLOB) | Highest — may embed certificates/keys material | `retention_class` per artifact; deletion only via policy |
| Discovery runs (fingerprints, configs, result hashes) | `discovery_runs` (versioned) | Operational metadata | Standard |
| Audit trail (actor, action, entity, timestamp) | `audit_log` | Tamper-evidence for operations | Long-term |

**Private key material is never stored** : the engine detects and
fingerprints keys (SPKI sha256), it does not copy private key bytes.
Evidence blobs contain engine OUTPUT (JSON), not raw keystores.

## Access controls (implemented)

- Single access path: `Store.session(org_id)` — no unscoped API
  exists (ADR-T005). Cross-tenant access fails closed with
  `CrossTenantAccess`, tested adversarially.
- Evidence is immutable and content-addressed (sha256 verified on
  write and on read via `check_derived_artifact`).
- Every write lands in `audit_log` with actor and timestamp.
- Observations cannot be promoted to `confirmed` without
  `validated_by` + `provenance.evidence_ref` (enforced by schema AND
  store, ADR-T002).

## What is NOT implemented yet (honest boundaries)

- **No authentication layer** : the store is a library; the workspace
  API (chantier 81) will carry authentication. Until then, access
  control = process-level (who can run the code).
- **No encryption at rest** beyond filesystem-level : SQLite file is
  plaintext. Reference DB contains LAB data only. Client deployments
  must encrypt the volume; the PostgreSQL migration will revisit
  (ADR-T004).
- **No network service** : no attack surface today; the API chantier
  (81) will require its own threat model.
- **No data deletion workflow** : retention classes are declared but
  the deletion procedure (right-to-erasure handling for evidence
  under contractual constraints) is a chantier 81 deliverable.

## Model provider boundary

No client data transits to any model provider. Agents (future
chantiers) MUST use the Harch Model Gateway and MUST NOT receive
evidence blobs or client identifiers — classification happens on
metadata, with provenance `source_type: model-generated` kept
distinct (ADR-T002).

## Secrets

The store holds no credentials. Run configurations record PARAMETERS
(discovery scope, collector list), never secrets. Scanner endpoints
are authorized by the engagement scope, not by stored passwords.
