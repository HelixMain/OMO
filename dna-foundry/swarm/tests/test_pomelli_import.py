"""Pomelli importer tests: inferred-only, grounded, conflict-keeping."""
from __future__ import annotations

import json
import sys
from pathlib import Path

SWARM = Path(__file__).parent.parent
sys.path.insert(0, str(SWARM))

from pipeline import build_confirm_queue, project_public  # noqa: E402
from pomelli_import import (  # noqa: E402
    MAX_POMELLI_CONFIDENCE,
    import_pomelli_export,
    import_pomelli_file,
    merge_with_pomelli,
)

FIXTURE = SWARM / "fixtures" / "pomelli" / "acme-cafe-export.json"


def load_fixture():
    return json.loads(FIXTURE.read_text())


def test_fixture_maps_known_keys_and_refuses_unknown():
    imp = import_pomelli_file(FIXTURE)
    paths = {f.path for f in imp.findings}
    assert "identity.name" in paths
    assert "identity.tagline" in paths
    assert "voice.tone" in paths
    assert "visual" in paths  # palette -> private visual
    assert all(f.source == "pomelli" and f.inferred and not f.owner_confirmed
               for f in imp.findings)
    assert "secret_sauce" in imp.refused_keys


def test_null_stays_null_no_candidate():
    imp = import_pomelli_export({"business_name": "Acme", "phone": None, "hours": ""})
    assert [f.path for f in imp.findings] == ["identity.name"]


def test_confidence_capped_below_public_threshold():
    imp = import_pomelli_export({"business_name": "Acme"}, confidence=0.99)
    assert imp.findings[0].confidence == MAX_POMELLI_CONFIDENCE < 0.70


def test_pomelli_only_field_queued_and_not_public():
    imp = import_pomelli_export({"business_name": "Acme Cafe",
                                 "tagline": "Coffee and toast"})
    fields, ungrounded = merge_with_pomelli([], imp, now="t")
    assert ungrounded == []
    queue = build_confirm_queue(fields)
    assert {q["path"] for q in queue} == {"identity.name", "identity.tagline"}
    assert all("low_confidence" in q["reasons"] for q in queue)
    assert project_public(fields) == {}
    # Owner confirmation is the only way in.
    view = project_public(fields, confirmed_paths=["identity.name"])
    assert view == {}  # still below min confidence: confirm alone insufficient


def test_conflict_kept_owner_value_not_overwritten():
    existing = [("https://acme.example/", "Acme Cafe owner phone 555-0100",
                 {"fields": {"identity.phone": {"value": "555-0100", "confidence": 0.95}}})]
    imp = import_pomelli_export({"phone": "555-0199"})
    fields, _ = merge_with_pomelli(existing, imp, now="t")
    rec = fields["identity.phone"]
    assert rec["value"] == "555-0100"  # inferred never overwrites
    assert rec["conflict"] is True
    sources = {c["source"] for c in rec["conflict_values"]}
    assert "pomelli" in sources
    queue = build_confirm_queue(fields)
    assert any(q["path"] == "identity.phone" and "conflict" in q["reasons"]
               for q in queue)
    assert "identity" not in project_public(fields, confirmed_paths=["identity.phone"])


def test_agreement_adds_provenance_without_conflict():
    existing = [("https://acme.example/", "Acme Cafe",
                 {"fields": {"identity.name": {"value": "Acme Cafe", "confidence": 0.9}}})]
    imp = import_pomelli_export({"business_name": "Acme Cafe"})
    fields, _ = merge_with_pomelli(existing, imp, now="t")
    rec = fields["identity.name"]
    assert rec["conflict"] is False
    assert "pomelli" in rec["sources"]


def test_ungrounded_value_dropped_by_merge():
    # Value mapped from export is by construction in the export text; prove
    # the grounding gate still applies if a finding is tampered with.
    imp = import_pomelli_export({"business_name": "Acme Cafe"})
    imp.findings[0].value = "Invented Bistro"
    fields, ungrounded = merge_with_pomelli([], imp, now="t")
    assert fields == {}
    assert ungrounded and ungrounded[0]["source"] == "pomelli"


def test_nested_business_dna_container():
    imp = import_pomelli_export({"business_dna": {"name": "Acme", "tone": "warm"}})
    assert {f.path for f in imp.findings} == {"identity.name", "voice.tone"}


def test_non_object_export_refused():
    try:
        import_pomelli_export(["not", "a", "dict"])  # type: ignore[arg-type]
    except ValueError:
        return
    raise AssertionError("expected ValueError")
