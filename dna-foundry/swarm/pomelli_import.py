#!/usr/bin/env python3
"""Pomelli importer: file/JSON export -> swarm merge candidates.

Pomelli (Google Labs brand-DNA tool) has no API lane here; the owner exports
or copies its Business DNA output and drops it as a JSON file. This module is
the only sanctioned entry point for that data:

  Pomelli export JSON -> Finding(source="pomelli") records
                      -> per-page tuple for pipeline.merge_candidates()

Doctrine (same as pipeline.py, tests not intentions):
  - Pomelli output is INFERRED, never owner-confirmed. Confidence is capped
    below the public threshold so Pomelli-only fields land in the owner
    confirm queue and never reach the public projection unconfirmed.
  - Grounded-or-dropped: every value must literally appear in the export
    text (merge_candidates enforces this; the export JSON is the source
    text). A mapped value that is not in the export is dropped there.
  - Null stays null: absent/empty Pomelli fields produce no candidate,
    never a fabricated placeholder.
  - Conflicts are kept: when Pomelli disagrees with scraped/owner data the
    merge flags a conflict and queues an owner question. Inferred Pomelli
    values never overwrite an existing (owner-confirmed or scraped) value:
    merge order puts existing data first, Pomelli last (see
    merge_with_pomelli).
  - Unknown Pomelli keys are refused (default-deny), never guessed into a
    CARD path. Only KNOWN_FIELD_PATHS mappings below are emitted.

No network, no account access, no credentials. Import is a local file read.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

from pipeline import KNOWN_FIELD_PATHS, merge_candidates

SOURCE = "pomelli"

# Pomelli Business DNA is model-inferred from a website scan. Cap confidence
# strictly below pipeline.MIN_PUBLIC_CONFIDENCE (0.70) so a Pomelli-only
# field is always low-confidence -> owner confirm queue -> excluded from
# public projection until the owner confirms it.
POMELLI_CONFIDENCE = 0.60
MAX_POMELLI_CONFIDENCE = 0.69

# Pomelli export key (lowercased, separators normalized) -> CARD field path.
# Only paths in pipeline.KNOWN_FIELD_PATHS may appear as values; enforced
# at import time below. Brand/visual DNA maps to the private "visual" path:
# palette/typography are design inputs, never public facts.
KEY_MAP: dict[str, str] = {
    "business_name": "identity.name",
    "name": "identity.name",
    "tagline": "identity.tagline",
    "slogan": "identity.tagline",
    "elevator_pitch": "identity.elevator_pitch",
    "description": "identity.elevator_pitch",
    "about": "identity.elevator_pitch",
    "phone": "identity.phone",
    "website": "identity.website",
    "url": "identity.website",
    "location": "identity.location",
    "address": "identity.location",
    "hours": "operations.hours",
    "offerings": "offerings",
    "products": "offerings",
    "services": "offerings",
    "policies": "policies",
    "tone": "voice.tone",
    "tone_of_voice": "voice.tone",
    "personality": "voice.personality",
    "brand_personality": "voice.personality",
    "positioning": "strategy.positioning",
    "target_audience": "customers.personas",
    "personas": "customers.personas",
    "competitors": "competitors",
    "insights": "insights",
    "colors": "visual",
    "color_palette": "visual",
    "palette": "visual",
    "typography": "visual",
    "fonts": "visual",
    "visual_identity": "visual",
    "brand_identity": "visual",
}

# Containers Pomelli-style exports nest brand DNA under. Searched in order;
# top level wins on duplicate keys.
CONTAINER_KEYS = ("business_dna", "brand_dna", "dna", "brand", "business", "profile")


@dataclass
class Finding:
    """One inferred claim entering the conflict-keeping merge."""

    path: str
    value: Any
    source: str = SOURCE
    confidence: float = POMELLI_CONFIDENCE
    inferred: bool = True
    owner_confirmed: bool = False


@dataclass
class PomelliImport:
    findings: list[Finding] = field(default_factory=list)
    refused_keys: list[str] = field(default_factory=list)
    source_text: str = ""
    source_label: str = SOURCE

    def as_per_page(self) -> tuple[str, str, dict[str, Any]]:
        """Shape merge_candidates consumes: (source, source_text, raw).

        Source label is "pomelli" (optionally "pomelli:<export-id>") so
        provenance in field records and conflict candidates names Pomelli,
        never a scraped URL it did not come from.
        """
        fields: dict[str, Any] = {}
        for f in self.findings:
            # First finding per path wins within one export; a second value
            # for the same path in the same export is a self-conflict the
            # owner resolves, so keep it visible via refused_keys instead
            # of silently picking one.
            if f.path in fields:
                self.refused_keys.append(f"duplicate:{f.path}")
                continue
            fields[f.path] = {"value": f.value, "confidence": f.confidence}
        return (self.source_label, self.source_text, {"fields": fields})


def _normalize_key(key: str) -> str:
    return key.strip().lower().replace(" ", "_").replace("-", "_")


def _is_empty(value: Any) -> bool:
    return value is None or value == "" or value == [] or value == {}


def _flatten(export: dict[str, Any]) -> dict[str, Any]:
    flat: dict[str, Any] = {}
    for container in CONTAINER_KEYS:
        inner = export.get(container)
        if isinstance(inner, dict):
            for k, v in inner.items():
                flat.setdefault(_normalize_key(str(k)), v)
    for k, v in export.items():
        if _normalize_key(str(k)) in CONTAINER_KEYS:
            continue
        flat[_normalize_key(str(k))] = v
    return flat


def import_pomelli_export(
    export: dict[str, Any],
    *,
    export_id: str | None = None,
    confidence: float = POMELLI_CONFIDENCE,
) -> PomelliImport:
    """Map a parsed Pomelli export dict to findings. Pure, no I/O."""
    if not isinstance(export, dict):
        raise ValueError("Pomelli export must be a JSON object")
    conf = min(float(confidence), MAX_POMELLI_CONFIDENCE)
    if conf < 0.0:
        raise ValueError("confidence must be >= 0")
    result = PomelliImport(
        source_text=json.dumps(export, sort_keys=True, ensure_ascii=False),
        source_label=f"{SOURCE}:{export_id}" if export_id else SOURCE,
    )
    for key, value in sorted(_flatten(export).items()):
        path = KEY_MAP.get(key)
        if path is None or path not in KNOWN_FIELD_PATHS:
            result.refused_keys.append(key)
            continue
        if _is_empty(value):
            continue  # null stays null: no candidate, no placeholder
        result.findings.append(Finding(path=path, value=value, confidence=conf))
    return result


def import_pomelli_file(path: str | Path, *, export_id: str | None = None) -> PomelliImport:
    """Read a Pomelli export JSON file from disk. Local file only."""
    p = Path(path)
    export = json.loads(p.read_text(encoding="utf-8"))
    return import_pomelli_export(export, export_id=export_id or p.stem)


def merge_with_pomelli(
    existing_per_page: Iterable[tuple[str, str, dict[str, Any]]],
    pomelli: PomelliImport,
    *,
    now: str | None = None,
) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    """Merge scraped/owner candidates with Pomelli findings.

    Existing data goes first, Pomelli last: merge_candidates keeps the
    first value as the field value and flags later disagreement as a
    conflict for the owner queue. That ordering is what guarantees an
    inferred Pomelli value never overwrites owner-confirmed or scraped
    data, while still surfacing the disagreement.
    """
    per_page = list(existing_per_page)
    per_page.append(pomelli.as_per_page())
    return merge_candidates(per_page, now=now)
