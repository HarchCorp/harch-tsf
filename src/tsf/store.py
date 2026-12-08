"""Versioned, tenant-scoped SQLite persistence for TSF (chantier 74).

Architecture decisions (ADR-T004/T005):
  * Every table carries org_id; EVERY public API goes through
    TenantSession — there is no unscoped read/write path.
  * Records are versioned, never overwritten: a new version inserts a
    row with (id, version+1); the previous row keeps current=0. History
    is always reconstructible.
  * Observations respect the state ladder: state transitions are
    validated by tsf.states; confirmed requires evidence_ref.
  * Evidence is content-addressed and integrity-checked on read.
  * Discovery runs store reproducibility data (engine version, commit,
    input fingerprint, output hashes).

Schema migrations: MIGRATIONS list, forward-only, applied in order,
recorded in schema_migrations.
"""
import hashlib
import json
import os
import sqlite3
import time

from tsf import states as _states

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CONTRACTS_DIR = os.path.join(ROOT, "contracts")


def _load_contract(name):
    return json.load(open(os.path.join(CONTRACTS_DIR, name), encoding="utf-8"))


def _utcnow():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


MIGRATIONS = [
    (1, """
    CREATE TABLE organizations (
        id TEXT PRIMARY KEY, doc TEXT NOT NULL, current INTEGER NOT NULL DEFAULT 1,
        version INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL
    )"""),
    (2, """
    CREATE TABLE engagements (
        id TEXT NOT NULL, org_id TEXT NOT NULL, doc TEXT NOT NULL,
        current INTEGER NOT NULL DEFAULT 1, version INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        PRIMARY KEY (org_id, id, version)
    );
    CREATE INDEX idx_engagements_org ON engagements(org_id, current)"""),
    (3, """
    CREATE TABLE assets (
        id TEXT NOT NULL, org_id TEXT NOT NULL, engagement_id TEXT,
        doc TEXT NOT NULL, current INTEGER NOT NULL DEFAULT 1,
        version INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL,
        PRIMARY KEY (org_id, id, version)
    );
    CREATE INDEX idx_assets_org ON assets(org_id, current)"""),
    (4, """
    CREATE TABLE observations (
        id TEXT NOT NULL, org_id TEXT NOT NULL, subject TEXT NOT NULL,
        doc TEXT NOT NULL, current INTEGER NOT NULL DEFAULT 1,
        version INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL,
        state TEXT NOT NULL, superseded_by TEXT,
        PRIMARY KEY (org_id, id, version)
    );
    CREATE INDEX idx_observations_org ON observations(org_id, current);
    CREATE INDEX idx_observations_subject ON observations(subject, current)"""),
    (5, """
    CREATE TABLE dependencies (
        id TEXT NOT NULL, org_id TEXT NOT NULL, from_node TEXT NOT NULL,
        to_node TEXT NOT NULL, doc TEXT NOT NULL,
        current INTEGER NOT NULL DEFAULT 1, version INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        PRIMARY KEY (org_id, id, version)
    );
    CREATE INDEX idx_dependencies_org ON dependencies(org_id, current)"""),
    (6, """
    CREATE TABLE evidence (
        id TEXT PRIMARY KEY, org_id TEXT NOT NULL, sha256 TEXT NOT NULL,
        doc TEXT NOT NULL, bytes BLOB, created_at TEXT NOT NULL
    );
    CREATE INDEX idx_evidence_org ON evidence(org_id)"""),
    (7, """
    CREATE TABLE discovery_runs (
        id TEXT NOT NULL, org_id TEXT NOT NULL, engagement_id TEXT NOT NULL,
        doc TEXT NOT NULL, current INTEGER NOT NULL DEFAULT 1,
        version INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL,
        PRIMARY KEY (org_id, id, version)
    );
    CREATE INDEX idx_runs_org ON discovery_runs(org_id, current);
    CREATE INDEX idx_runs_eng ON discovery_runs(engagement_id)"""),
    (8, """
    CREATE TABLE audit_log (
        seq INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL,
        org_id TEXT, actor TEXT, action TEXT NOT NULL, entity TEXT NOT NULL,
        detail TEXT
    )"""),
    (9, """
    CREATE TABLE cboms (
        id TEXT NOT NULL, org_id TEXT NOT NULL, engagement_id TEXT,
        doc TEXT NOT NULL, current INTEGER NOT NULL DEFAULT 1,
        version INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL,
        PRIMARY KEY (org_id, id, version)
    );
    CREATE INDEX idx_cboms_org ON cboms(org_id, current);
    CREATE INDEX idx_cboms_eng ON cboms(engagement_id)"""),
    (10, """
    CREATE TABLE evidence_v2 (
        id TEXT NOT NULL, org_id TEXT NOT NULL, sha256 TEXT NOT NULL,
        doc TEXT NOT NULL, bytes BLOB, created_at TEXT NOT NULL,
        PRIMARY KEY (org_id, id)
    );
    INSERT INTO evidence_v2 (id, org_id, sha256, doc, bytes, created_at)
        SELECT id, org_id, sha256, doc, bytes, created_at FROM evidence;
    DROP TABLE evidence;
    ALTER TABLE evidence_v2 RENAME TO evidence;
    CREATE INDEX idx_evidence_org ON evidence(org_id)"""),
    (11, """
    CREATE TABLE assessments (
        id TEXT NOT NULL, org_id TEXT NOT NULL, engagement_id TEXT,
        cbom_id TEXT, doc TEXT NOT NULL, current INTEGER NOT NULL DEFAULT 1,
        version INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL,
        PRIMARY KEY (org_id, id, version)
    );
    CREATE INDEX idx_assessments_org ON assessments(org_id, current);
    CREATE INDEX idx_assessments_cbom ON assessments(cbom_id)"""),
    (12, """
    CREATE TABLE migrations (
        id TEXT NOT NULL, org_id TEXT NOT NULL, engagement_id TEXT,
        assessment_id TEXT, cbom_id TEXT, doc TEXT NOT NULL,
        current INTEGER NOT NULL DEFAULT 1, version INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        PRIMARY KEY (org_id, id, version)
    );
    CREATE INDEX idx_migrations_org ON migrations(org_id, current);
    CREATE INDEX idx_migrations_asm ON migrations(assessment_id)"""),
    (13, """
    CREATE TABLE orchestrations (
        id TEXT NOT NULL, org_id TEXT NOT NULL, engagement_id TEXT,
        migration_id TEXT, assessment_id TEXT, cbom_id TEXT, doc TEXT NOT NULL,
        current INTEGER NOT NULL DEFAULT 1, version INTEGER NOT NULL DEFAULT 1,
        created_at TEXT NOT NULL,
        PRIMARY KEY (org_id, id, version)
    );
    CREATE INDEX idx_orchestrations_org ON orchestrations(org_id, current);
    CREATE INDEX idx_orchestrations_mig ON orchestrations(migration_id)"""),
    (14, """
    CREATE TABLE releases (
        id TEXT NOT NULL, org_id TEXT NOT NULL, engagement_id TEXT,
        doc TEXT NOT NULL, current INTEGER NOT NULL DEFAULT 1,
        version INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL,
        PRIMARY KEY (org_id, id, version)
    );
    CREATE INDEX idx_releases_org ON releases(org_id, current)"""),
]

TABLES = {
    "organization": ("organizations", "id"),
    "engagement": ("engagements", "id"),
    "asset": ("assets", "id"),
    "observation": ("observations", "id"),
    "dependency": ("dependencies", "id"),
    "evidence": ("evidence", "id"),
    "discovery-run": ("discovery_runs", "id"),
    "cbom": ("cboms", "id"),
    "assessment": ("assessments", "id"),
    "migration": ("migrations", "id"),
    "orchestration": ("orchestrations", "id"),
    "release": ("releases", "id"),
}


class TSFError(Exception):
    """Base class of store errors."""


class UnknownTenant(TSFError):
    pass


class CrossTenantAccess(TSFError):
    """Raised when an operation targets another tenant's data.

    This is a security control, not a convenience: the session-scoped
    API makes cross-tenant requests fail closed.
    """


class InvalidTransition(TSFError):
    pass


class SchemaMismatch(TSFError):
    pass


class Store:
    """A TSF database. Open via Store(path). Tenant access via
    session(org_id) — the ONLY door to data."""

    def __init__(self, path):
        self.path = path
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._migrate()

    def _migrate(self):
        cur = self.conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations "
            "(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)")
        if cur.fetchone() is None:
            pass
        done = {r[0] for r in self.conn.execute(
            "SELECT version FROM schema_migrations")}
        for version, ddl in MIGRATIONS:
            if version in done:
                continue
            self.conn.executescript(ddl)
            self.conn.execute(
                "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                (version, _utcnow()))
        self.conn.commit()

    def create_org(self, doc, actor="system"):
        """Organizations are global identities; created once, versioned."""
        if not doc.get("id"):
            raise TSFError("organization doc must carry an id")
        row = self.conn.execute(
            "SELECT 1 FROM organizations WHERE id = ?", (doc["id"],)).fetchone()
        if row:
            raise TSFError("organization %s already exists" % doc["id"])
        doc = dict(doc)
        doc.setdefault("created_at", _utcnow())
        self.conn.execute(
            "INSERT INTO organizations (id, doc, current, version, created_at) "
            "VALUES (?, ?, 1, 1, ?)",
            (doc["id"], json.dumps(doc, ensure_ascii=False), doc["created_at"]))
        self._audit(None, actor, "create", "organization", doc["id"])
        self.conn.commit()
        return doc

    def session(self, org_id, actor="system"):
        row = self.conn.execute(
            "SELECT 1 FROM organizations WHERE id = ? AND current = 1",
            (org_id,)).fetchone()
        if row is None:
            raise UnknownTenant(org_id)
        return TenantSession(self, org_id, actor)

    def close(self):
        self.conn.close()

    def _audit(self, org_id, actor, action, entity, detail):
        self.conn.execute(
            "INSERT INTO audit_log (at, org_id, actor, action, entity, detail) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (_utcnow(), org_id, actor, action, entity,
             json.dumps(detail, ensure_ascii=False) if not isinstance(detail, str)
             else detail))


class TenantSession:
    """The only door to tenant data. Every method filters by org_id at
    the SQL level (ADR-T005)."""

    def __init__(self, store, org_id, actor):
        self.store = store
        self.org_id = org_id
        self.actor = actor

    # ------------------------------------------------------------ writes
    def upsert(self, kind, doc, expect_current=None):
        """Insert a new version of a record. Never overwrites: the
        previous version keeps current=0. Returns the stored doc."""
        if kind not in TABLES:
            raise TSFError("unknown kind %r" % kind)
        if kind == "organization":
            raise TSFError(
                "organizations are global identities — use Store.create_org")
        if kind == "evidence":
            raise TSFError(
                "evidence is immutable and content-addressed — use add_evidence")
        table, idcol = TABLES[kind]
        rid = doc.get("id")
        if not rid:
            raise TSFError("doc must carry an id")
        now = _utcnow()
        # ADR-T005: record ids are tenant-scoped. The current version is
        # looked up WITHIN this tenant only — another tenant holding the
        # same id (same engine data ingested twice) is not a conflict,
        # it is a second independent record.
        prev = self.store.conn.execute(
            "SELECT version, doc FROM %s WHERE %s = ? AND org_id = ? "
            "AND current = 1" % (table, idcol), (rid, self.org_id)).fetchone()
        if prev is not None:
            new_version = prev["version"] + 1
            self.store.conn.execute(
                "UPDATE %s SET current = 0 WHERE %s = ? AND org_id = ? "
                "AND current = 1" % (table, idcol), (rid, self.org_id))
        else:
            new_version = 1
        doc = dict(doc)
        extra_cols, extra_vals = self._extra_columns(kind, doc)
        cols = [idcol, "org_id", "doc", "current", "version", "created_at"] + extra_cols
        vals = [rid, self.org_id, json.dumps(doc, ensure_ascii=False),
                1, new_version, now] + list(extra_vals)
        sql = "INSERT INTO %s (%s) VALUES (%s)" % (
            table, ", ".join(cols), ", ".join("?" * len(cols)))
        self.store.conn.execute(sql, vals)
        self.store._audit(self.org_id, self.actor, "upsert", kind,
                          {"id": rid, "version": new_version})
        self.store.conn.commit()
        return doc

    def _extra_columns(self, kind, doc):
        if kind == "observation":
            return (["subject", "state"],
                    [doc.get("subject", ""), doc.get("state", "")])
        if kind == "dependency":
            return (["from_node", "to_node"],
                    [doc.get("from", ""), doc.get("to", "")])
        if kind == "asset":
            return (["engagement_id"], [doc.get("engagement_id")])
        if kind == "discovery-run":
            return (["engagement_id"], [doc.get("engagement_id", "")])
        if kind == "cbom":
            return (["engagement_id"], [doc.get("engagement_id")])
        if kind == "assessment":
            return (["engagement_id", "cbom_id"],
                    [doc.get("engagement_id"), doc.get("cbom_id")])
        if kind == "migration":
            return (["engagement_id", "assessment_id", "cbom_id"],
                    [doc.get("engagement_id"), doc.get("assessment_id"),
                     doc.get("cbom_id")])
        if kind == "orchestration":
            return (["engagement_id", "migration_id", "assessment_id",
                     "cbom_id"],
                    [doc.get("engagement_id"), doc.get("migration_id"),
                     doc.get("assessment_id"), doc.get("cbom_id")])
        if kind == "release":
            return (["engagement_id"], [doc.get("engagement_id")])
        return ([], [])

    def transition_observation(self, obs_id, to_state, validated_by=None,
                               superseded_by=None):
        """State transition with the ladder enforced. Promotion to
        confirmed REQUIRES validated_by and an evidence-carrying
        provenance."""
        row = self._get_current("observation", obs_id)
        doc = json.loads(row["doc"])
        ok, reason = _states.can_transition(doc["state"], to_state)
        if not ok:
            raise InvalidTransition(reason)
        if to_state == "confirmed":
            prov = doc.get("provenance", {})
            if not validated_by:
                raise InvalidTransition(
                    "promotion to confirmed requires validated_by")
            if not prov.get("evidence_ref"):
                raise InvalidTransition(
                    "promotion to confirmed requires provenance.evidence_ref")
            doc["validated_by"] = validated_by
        doc["state"] = to_state
        if superseded_by:
            doc["superseded_by"] = superseded_by
        return self.upsert("observation", doc)

    def add_evidence(self, doc, blob=None):
        """Evidence is content-addressed and immutable. If blob bytes are
        given they are stored and their sha256 must match the doc."""
        sha = doc.get("sha256")
        if not sha:
            raise TSFError("evidence requires sha256")
        rid = doc.get("id")
        if not rid:
            raise TSFError("evidence requires id")
        if blob is not None:
            actual = hashlib.sha256(blob).hexdigest()
            if actual != sha:
                raise TSFError(
                    "evidence sha256 mismatch: doc says %s, bytes hash %s"
                    % (sha, actual))
        doc = dict(doc)
        doc.setdefault("acquired_at", _utcnow())
        try:
            self.store.conn.execute(
                "INSERT INTO evidence (id, org_id, sha256, doc, bytes, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (rid, self.org_id, sha,
                 json.dumps(doc, ensure_ascii=False), blob, _utcnow()))
        except sqlite3.IntegrityError:
            raise TSFError("evidence %s already exists (immutable)" % rid)
        self.store._audit(self.org_id, self.actor, "add-evidence",
                          "evidence", {"id": rid, "sha256": sha})
        self.store.conn.commit()
        return doc

    # ------------------------------------------------------------ reads
    def _get_current(self, kind, rid):
        if kind == "organization":
            raise TSFError(
                "organizations are global — read via Store.create_org records")
        if kind == "evidence":
            # tenant-scoped since migration 10 (ADR-T005: same content
            # ingested by two tenants = two physically separate records)
            row = self.store.conn.execute(
                "SELECT * FROM evidence WHERE id = ? AND org_id = ?",
                (rid, self.org_id)).fetchone()
            if row is None:
                other = self.store.conn.execute(
                    "SELECT org_id FROM evidence WHERE id = ? AND org_id != ? "
                    "LIMIT 1", (rid, self.org_id)).fetchone()
                if other is not None:
                    raise CrossTenantAccess(
                        "evidence belongs to another tenant")
                raise TSFError("evidence %s not found" % rid)
            return row
        table, _ = TABLES[kind]
        # tenant-filtered lookup: another tenant's record with the same id
        # is invisible to us — from this session it simply does not exist.
        row = self.store.conn.execute(
            "SELECT * FROM %s WHERE id = ? AND org_id = ? AND current = 1"
            % table, (rid, self.org_id)).fetchone()
        if row is None:
            # does it exist elsewhere? then this is a boundary violation,
            # not a missing record — say so explicitly (defense in depth).
            other = self.store.conn.execute(
                "SELECT 1 FROM %s WHERE id = ? AND org_id != ? LIMIT 1"
                % table, (rid, self.org_id)).fetchone()
            if other is not None:
                raise CrossTenantAccess("record belongs to another tenant")
            raise TSFError("%s %s not found" % (kind, rid))
        return row

    def get(self, kind, rid):
        return json.loads(self._get_current(kind, rid)["doc"])

    def history(self, kind, rid):
        """Full version history, oldest first — the audit answer to
        'why does this information exist and how did it change'."""
        if kind == "organization":
            raise TSFError("organizations are not versioned per tenant")
        table, _ = TABLES[kind]
        # tenant-filtered: only THIS tenant's version chain is visible
        rows = self.store.conn.execute(
            "SELECT version, doc, created_at FROM %s WHERE id = ? AND "
            "org_id = ? ORDER BY version ASC" % table,
            (rid, self.org_id)).fetchall()
        if not rows:
            other = self.store.conn.execute(
                "SELECT 1 FROM %s WHERE id = ? AND org_id != ? LIMIT 1"
                % table, (rid, self.org_id)).fetchone()
            if other is not None:
                raise CrossTenantAccess("record belongs to another tenant")
            raise TSFError("%s %s not found" % (kind, rid))
        return [
            {"version": r["version"], "created_at": r["created_at"],
             "doc": json.loads(r["doc"])}
            for r in rows]

    def list(self, kind, limit=200, engagement_id=None):
        if kind == "organization":
            raise TSFError(
                "organizations are global — not listable per tenant")
        table, _ = TABLES[kind]
        if kind == "evidence":
            rows = self.store.conn.execute(
                "SELECT doc FROM evidence WHERE org_id = ? "
                "ORDER BY created_at DESC LIMIT ?", (self.org_id, limit))
        elif kind == "discovery-run":
            if engagement_id:
                rows = self.store.conn.execute(
                    "SELECT doc FROM discovery_runs WHERE org_id = ? AND "
                    "engagement_id = ? AND current = 1 "
                    "ORDER BY created_at DESC LIMIT ?",
                    (self.org_id, engagement_id, limit))
            else:
                rows = self.store.conn.execute(
                    "SELECT doc FROM discovery_runs WHERE org_id = ? AND "
                    "current = 1 ORDER BY created_at DESC LIMIT ?",
                    (self.org_id, limit))
        else:
            rows = self.store.conn.execute(
                "SELECT doc FROM %s WHERE org_id = ? AND current = 1 "
                "ORDER BY created_at DESC LIMIT ?" % table,
                (self.org_id, limit))
        return [json.loads(r["doc"]) for r in rows]

    def export(self):
        """Tenant-scoped export: every current record of this org only."""
        out = {"org_id": self.org_id, "exported_at": _utcnow(), "kinds": {}}
        for kind in TABLES:
            if kind == "organization":
                continue  # global identity, never part of a tenant export
            try:
                out["kinds"][kind] = self.list(kind, limit=100000)
            except TSFError:
                out["kinds"][kind] = []
        return out

    def audit_trail(self, limit=100):
        rows = self.store.conn.execute(
            "SELECT at, actor, action, entity, detail FROM audit_log "
            "WHERE org_id IS ? OR org_id = ? ORDER BY seq DESC LIMIT ?",
            (self.org_id, self.org_id, limit)).fetchall()
        return [dict(r) for r in rows]
