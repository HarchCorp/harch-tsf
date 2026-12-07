#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests TSF — chantier 73. Trois familles :

1. Contrats : chaque schéma charge et valide ses exemples réels (dérivés
   du dataset engine v0.2.3), et REJETTE des documents invalides ciblés
   (états hors échelle, provenance absente, promotion silencieuse).
2. Registre : les 16 composants valident le contrat component-registry ;
   chaque maturité supérieure à 'designed' a au moins une preuve.
3. Anti-promotion : une observation confirmed sans evidence_ref doit
   être REJETÉE (règle ADR-T002 : aucune promotion silencieuse).

Usage : python3 -m pytest tests/ -q (depuis harch-tsf/)
"""
import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "validator"))
from validator.tsfvalidate import validate  # noqa: E402


def _load(path):
    return json.load(open(os.path.join(ROOT, path), encoding="utf-8"))


# ---------------------------------------------------------------- famille 1
SCHEMA_EXAMPLES = [
    ("asset", "examples/asset__portal_cert.json"),
    ("observation", "examples/observation__inferred.json"),
    ("dependency", "examples/dependency__portal_serves.json"),
    ("engagement", "examples/engagement__lab_reference.json"),
    ("provenance", "examples/provenance__standalone.json"),
]


@pytest.mark.parametrize("schema,example", SCHEMA_EXAMPLES)
def test_examples_valid(schema, example):
    ok, errs = validate(_load(example), schema)
    assert ok, "%s devrait être valide : %s" % (example, errs)


@pytest.mark.parametrize("schema,bad,why", [
    ("observation", {"id": "obs_x", "subject": "asset:x", "predicate": "uses-algorithm",
                     "value": "rsa", "state": "hallucinated",
                     "provenance": {"source_type": "engine-scan", "source_ref": "e",
                                    "method": "m", "captured_at": "2026-12-07T00:00:00Z"}},
     "état hors échelle rejeté"),
    ("observation", {"id": "obs_y", "subject": "asset:x", "predicate": "uses-algorithm",
                     "value": "rsa", "state": "confirmed",
                     "provenance": {"source_type": "engine-scan", "source_ref": "e",
                                    "method": "m", "captured_at": "2026-12-07T00:00:00Z"}},
     "confirmed sans evidence_ref rejeté (anti-promotion)"),
    ("dependency", {"from": "asset:x", "to": "algo:rsa-2048", "type": "invented-edge",
                    "state": "confirmed",
                    "provenance": {"source_type": "engine-scan", "source_ref": "e",
                                   "method": "m", "captured_at": "2026-12-07T00:00:00Z"}},
     "arête hors vocabulaire gelé+TSF rejetée"),
    ("engagement", {"id": "eng_test", "client": {"name": "X"},
                    "offering": "invented-offering", "status": "scoped",
                    "authorization": {"scope": ["x"], "granted": True}},
     "offre hors modèle commercial rejetée"),
    ("provenance", {"source_type": "magic", "source_ref": "x", "method": "m",
                    "captured_at": "2026-12-07T00:00:00Z"},
     "source_type hors énumération rejetée"),
    ("asset", {"id": "asset:ok", "kind": "certificate", "environment": "dreamland"},
     "environnement hors énumération rejeté"),
])
def test_invalid_documents_rejected(schema, bad, why):
    ok, _ = validate(bad, schema)
    assert not ok, why


def test_states_ladder_exact():
    """L'échelle d'états est exactement celle de l'ADR-T002 — 8 états."""
    schema = _load("contracts/observation.schema.json")
    states = set(schema["properties"]["state"]["enum"])
    assert states == {"confirmed", "declared", "inferred", "unknown",
                      "invalidated", "requires-human-validation",
                      "simulated", "illustrative"}


# ---------------------------------------------------------------- famille 2
def test_registry_components_valid():
    reg = _load("registry/transformation.json")
    assert len(reg["components"]) >= 16
    for c in reg["components"]:
        ok, errs = validate(c, "component-registry")
        assert ok, "composant %s invalide : %s" % (c.get("id"), errs)


def test_registry_maturity_has_evidence():
    reg = _load("registry/transformation.json")
    for c in reg["components"]:
        if c["maturity"] != "designed":
            assert c["evidence"], (
                "%s porte maturité %s sans preuve" % (c["id"], c["maturity"]))


def test_registry_covers_all_layers():
    reg = _load("registry/transformation.json")
    layers = {c["layer"] for c in reg["components"]}
    assert layers == {1, 2, 3, 4, 5, 6, 7, 8}, "les 8 couches doivent être couvertes"


# ---------------------------------------------------------------- famille 3
def test_engine_edge_vocabulary_preserved():
    """ADR-T001 : le vocabulaire des arêtes du moteur est préservé tel quel."""
    schema = _load("contracts/dependency.schema.json")
    types = set(schema["properties"]["type"]["enum"])
    assert {"uses_algorithm", "serves", "key_match", "chains"} <= types


def test_model_generated_is_distinct_source():
    """Un document dont la source est model-generated reste distinguable —
    le schéma l'exige par énumération, pas par convention."""
    schema = _load("contracts/provenance.schema.json")
    stypes = set(schema["properties"]["source_type"]["enum"])
    assert "model-generated" in stypes
    assert "engine-scan" in stypes
    assert "human-assertion" in stypes
