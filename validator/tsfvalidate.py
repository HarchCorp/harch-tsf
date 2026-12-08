#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""harch-tsf — validating loader for the Transformation System Foundation
contracts (chantier 73).

Every consumer of TSF data (engine adapters, cryptomap dataset API, the
public site's truthfulness audit, future orchestration) loads documents
through this module. It validates against the JSON Schemas in contracts/
with NO network access (schemas are $ref-resolved locally) and refuses
silent promotion: documents violating a MUST are rejected, not warned.

Usage:
    python3 validator/tsfvalidate.py check <doc.json> <schema-name>
    python3 validator/tsfvalidate.py check-all examples/

Schemas: asset (v1.0/v1.1), observation, dependency, provenance (v1.0/v1.1),
         engagement, organization, evidence, discovery-run (v1.0/v1.1),
         discovery-adapter, coverage-statement, cbom, component-registry.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CONTRACTS = os.path.join(os.path.dirname(HERE), "contracts")

SCHEMAS = {
    "asset": "asset.schema.json",
    "asset-1.1": "asset-1.1.0.schema.json",
    "asset-1.2": "asset-1.2.0.schema.json",
    "observation": "observation.schema.json",
    "dependency": "dependency.schema.json",
    "dependency-1.1": "dependency-1.1.0.schema.json",
    "provenance": "provenance.schema.json",
    "engagement": "engagement.schema.json",
    "engagement-1.0": "engagement-1.0.0.schema.json",
    "organization": "organization.schema.json",
    "evidence": "evidence.schema.json",
    "discovery-run": "discovery-run.schema.json",
    "discovery-run-1.1": "discovery-run-1.1.0.schema.json",
    "discovery-adapter": "discovery-adapter-1.0.0.schema.json",
    "coverage-statement": "coverage-statement-1.0.0.schema.json",
    "provenance-1.1": "provenance-1.1.0.schema.json",
    "cbom": "cbom-1.0.0.schema.json",
    "assessment": "assessment-1.0.0.schema.json",
    "migration": "migration-1.0.0.schema.json",
    "orchestration": "orchestration-1.0.0.schema.json",
    "release": "release-1.0.0.schema.json",
    "component-registry": "component-registry.schema.json",
}

# Remote $id prefix → local file (offline resolution, no network fetch ever)
REMOTE_MAP = {
    "https://harchsecurity.tech/schemas/tsf/provenance-1.0.0.json":
        "provenance.schema.json",
    "https://harchsecurity.tech/schemas/tsf/observation-1.0.0.json":
        "observation.schema.json",
    "https://harchsecurity.tech/schemas/tsf/asset-1.0.0.json":
        "asset.schema.json",
    "https://harchsecurity.tech/schemas/tsf/dependency-1.0.0.json":
        "dependency.schema.json",
    "https://harchsecurity.tech/schemas/tsf/engagement-1.0.0.json":
        "engagement.schema.json",
    "https://harchsecurity.tech/schemas/tsf/component-registry-1.0.0.json":
        "component-registry.schema.json",
    "https://harchsecurity.tech/schemas/tsf/engagement-1.1.0.json":
        "engagement.schema.json",
    "https://harchsecurity.tech/schemas/tsf/engagement-1.0.0.json":
        "engagement-1.0.0.schema.json",
    "https://harchsecurity.tech/schemas/tsf/organization-1.0.0.json":
        "organization.schema.json",
    "https://harchsecurity.tech/schemas/tsf/evidence-1.0.0.json":
        "evidence.schema.json",
    "https://harchsecurity.tech/schemas/tsf/discovery-run-1.0.0.json":
        "discovery-run.schema.json",
    "https://harchsecurity.tech/schemas/tsf/asset-1.1.0.json":
        "asset-1.1.0.schema.json",
    "https://harchsecurity.tech/schemas/tsf/asset-1.2.0.json":
        "asset-1.2.0.schema.json",
    "https://harchsecurity.tech/schemas/tsf/discovery-run-1.1.0.json":
        "discovery-run-1.1.0.schema.json",
    "https://harchsecurity.tech/schemas/tsf/discovery-adapter-1.0.0.json":
        "discovery-adapter-1.0.0.schema.json",
    "https://harchsecurity.tech/schemas/tsf/coverage-statement-1.0.0.json":
        "coverage-statement-1.0.0.schema.json",
    "https://harchsecurity.tech/schemas/tsf/provenance-1.1.0.json":
        "provenance-1.1.0.schema.json",
    "https://harchsecurity.tech/schemas/tsf/dependency-1.1.0.json":
        "dependency-1.1.0.schema.json",
    "https://harchsecurity.tech/schemas/tsf/cbom-1.0.0.json":
        "cbom-1.0.0.schema.json",
    "https://harchsecurity.tech/schemas/tsf/assessment-1.0.0.json":
        "assessment-1.0.0.schema.json",
    "https://harchsecurity.tech/schemas/tsf/migration-1.0.0.json":
        "migration-1.0.0.schema.json",
    "https://harchsecurity.tech/schemas/tsf/orchestration-1.0.0.json":
        "orchestration-1.0.0.schema.json",
    "https://harchsecurity.tech/schemas/tsf/release-1.0.0.json":
        "release-1.0.0.schema.json",
}


def _load_schema(name):
    if name not in SCHEMAS:
        raise KeyError("unknown schema '%s' (have: %s)" % (name, ", ".join(SCHEMAS)))
    path = os.path.join(CONTRACTS, SCHEMAS[name])
    return json.load(open(path, encoding="utf-8"))


def _resolver():
    """jsonschema Registry resolving TSF $ids offline."""
    try:
        from referencing import Registry, Resource
    except ImportError:  # pragma: no cover
        return None
    entries = {}
    for remote, local in REMOTE_MAP.items():
        entries[remote] = Resource.from_contents(
            json.load(open(os.path.join(CONTRACTS, local), encoding="utf-8")))
    return Registry().with_resources(entries.items())


def validate(doc, schema_name):
    """Validate one document. Returns (ok, errors_list)."""
    import jsonschema
    schema = _load_schema(schema_name)
    kwargs = {}
    reg = _resolver()
    if reg is not None:
        kwargs["registry"] = reg
    validator = jsonschema.Draft202012Validator(schema, **kwargs)
    errors = sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path))
    msgs = []
    for e in errors:
        path = "/".join(str(p) for p in e.absolute_path) or "<root>"
        msgs.append("%s: %s" % (path, e.message[:200]))
    return (not msgs, msgs)


def check_file(path, schema_name):
    doc = json.load(open(path, encoding="utf-8"))
    return validate(doc, schema_name)


def main():
    if len(sys.argv) >= 4 and sys.argv[1] == "check":
        ok, errs = check_file(sys.argv[2], sys.argv[3])
        if ok:
            print("VALID  %s  [%s]" % (sys.argv[2], sys.argv[3]))
            return 0
        print("INVALID %s [%s]" % (sys.argv[2], sys.argv[3]))
        for m in errs:
            print("   ", m)
        return 1
    if len(sys.argv) >= 3 and sys.argv[1] == "check-all":
        d = sys.argv[2]
        rc = 0
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".json"):
                continue
            # convention: <schema>__<name>.json
            schema = fn.split("__")[0]
            if schema not in SCHEMAS:
                print("SKIP   %s (no schema in name)" % fn)
                continue
            ok, errs = check_file(os.path.join(d, fn), schema)
            print("%s %s [%s]" % ("VALID  " if ok else "INVALID", fn, schema))
            for m in errs:
                print("   ", m)
                rc = 1
            if not ok:
                rc = 1
        return rc
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
