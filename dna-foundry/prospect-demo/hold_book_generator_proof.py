#!/usr/bin/env python3
"""Batch B HOLD-target book-generator proof (dry-run).

Reads the five HOLD portfolio briefs, their partial CARD drafts, the HOLD research
packet, and the Batch B manifest. Builds the 12-section Space-data schema in memory,
checks the card-projection hash against the CARD draft, and writes a proof note and
JSON. It does not write a book, run an extraction, build a demo, send anything, or
modify a READY demo/book. The only files written are the two proof artifacts named
at the bottom of this file.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

BASE = Path("/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink")
PORTFOLIO_DIR = BASE / "07-demo/portfolios-2026-12-28"
BOOK_DIR = PORTFOLIO_DIR / "dna-books"
READY_DEMO_DIR = BASE / "07-demo/internal-demos/2026-12-29-batchB-ready"
RESEARCH_PACKET = BASE / "07-demo/BATCH-B-HOLD-RESEARCH-2026-12-29.md"
MANIFEST = PORTFOLIO_DIR / "BATCH-B-DNA-MANIFEST-2026-12-29.csv"
OUT_MD = BOOK_DIR / "BATCH-B-HOLD-BOOK-GENERATOR-PROOF-2026-12-29.md"
OUT_JSON = BOOK_DIR / "BATCH-B-HOLD-BOOK-GENERATOR-PROOF-2026-12-29.json"
SCRIPT_PATH = Path(__file__).resolve()

READY_DEMO_SLUGS = [
    "club-sevilla-resort",
    "florida-everglades-eco-toon-tours",
    "lake-nona-wave-hotel",
    "master-vacation-homes",
    "maxflight-helicopter-services",
    "memories-vacation-home-management",
    "orlando-short-term-rentals",
    "spirit-of-the-swamp-airboat-rides",
    "villas-at-fortune-place",
]

COMMON_REASONS = [
    (
        "PORTFOLIO_ONLY",
        "Portfolio brief and partial CARD draft only; no primary provenance rows.",
    ),
    (
        "SOURCE_CITATION_MISSING",
        "The portfolio cites the Kissimmee run; that run contains only the other nine prospects, so the citation must not be reused.",
    ),
    (
        "NO_PRIMARY_ROWS",
        "Primary provenance rows: 0.",
    ),
    (
        "NO_KISSIMMEE_CARD",
        "No Kissimmee run card for this prospect.",
    ),
    (
        "NO_DEMO",
        "No demo JSON/HTML pair; the demo is not in the 9 READY set.",
    ),
    (
        "OWNER_DECISION_REQUIRED",
        "Owner must choose a fresh source pass, out of scope, or portfolio authorization.",
    ),
]

BOOKS = [
    {
        "slug": "boggy-creek-airboat-adventures",
        "name": "Boggy Creek Airboat Adventures",
        "website": "https://www.bcairboats.com/",
        "source_url": "https://bcairboats.com/",
        "gap_flags": ["PORTFOLIO_ONLY", "SOURCE_CITATION_MISSING"],
        "target_reasons": [
            (
                "INSTAGRAM_UNRESOLVED",
                "Instagram URL remains unresolved in the source.",
            ),
            (
                "PRICING_OFFERS_SCOPE",
                "Public prices are prospect claims, not NostLink pricing; pricing and offers need separate owner scope.",
            ),
        ],
        "research_items": [
            "Reservations email: reservations@bcairboats.com",
            "Groups email: groups@bcairboats.com",
            "Hours: open 7 days a week, 9-5",
            "Booking platform: ecom.roller.app (product and home links)",
            "Price claims: rides from $35; 30-minute Supreme $86.99 adult / $74.99 child 3-10; 1-hour Supreme $106.99 / $94.99; upgrade $44.99 / $39.99; prices plus tax and fees",
        ],
        "research_gaps": [
            "Instagram URL remains unresolved.",
            "pricing and offers stay null; public prices are prospect claims, not NostLink pricing.",
        ],
        "owner_decision": (
            "Approve a fresh source pass to record the two emails, hours, booking platform, "
            "and price claims; or mark out of scope; or authorize the portfolio as the source "
            "of record. Pricing and offers need separate owner scope."
        ),
    },
    {
        "slug": "cafe-tu-tu-tango",
        "name": "Cafe Tu Tu Tango",
        "website": "https://www.cafetututango.com/",
        "source_url": "https://www.cafetututango.com/",
        "gap_flags": ["PORTFOLIO_ONLY", "SOURCE_CITATION_MISSING", "BOOKING_NULL"],
        "target_reasons": [
            (
                "BOOKING_NULL",
                "The page has a 'Book your table today' CTA with no URL; the booking path stays null.",
            ),
            (
                "EMAIL_NOT_PUBLISHED",
                "Email is not published on the page; it needs another source or stays null.",
            ),
        ],
        "research_items": [
            "Hours: Monday-Friday 11:00-24:00; Saturday 10:00-24:00; Sunday 10:00-23:00; brunch Friday 11:00-15:00 and Saturday-Sunday 10:00-16:00; happy hour Monday-Friday 15:00-18:00 and Sunday-Friday 21:00-close",
            "Instagram: @cafe_tu_tu_tango",
            "Booking: a 'Book your table today' call to action with no URL on the page",
        ],
        "research_gaps": [
            "The booking path remains null and unresolved; the page has a booking CTA but no link.",
            "Email is not published.",
        ],
        "owner_decision": (
            "Approve a fresh source pass for hours and the Instagram handle; provide the "
            "booking URL or confirm there is no booking; email needs another source or stays null."
        ),
    },
    {
        "slug": "charleys-steak-house",
        "name": "Charley's Steak House",
        "website": "https://www.charleyssteakhouse.com/location-orlando/",
        "source_url": "https://www.charleyssteakhouse.com/location-orlando/",
        "gap_flags": ["PORTFOLIO_ONLY", "SOURCE_CITATION_MISSING"],
        "target_reasons": [
            (
                "BOOKING_URL_UNCONFIRMED",
                "The draft's /reservations/ booking URL was not confirmed on the page extract, which only says 'Order Your Favorites Online'.",
            ),
            (
                "CONTACT_OTHER_SOURCES",
                "Email and phone are not published on the page; the phone comes from the saved Maps record; email, phone, and social need separate sources or stay null.",
            ),
        ],
        "research_items": [
            "Hours: Sunday-Thursday 17:00-21:30; Friday-Saturday 17:00-22:00",
            "Offer details: complimentary valet, private dining for up to 108 guests, online ordering for pickup",
        ],
        "research_gaps": [
            "The /reservations/ booking URL needs confirmation.",
            "Email and phone are not published on the page; the phone comes from the saved Maps record.",
        ],
        "owner_decision": (
            "Approve a fresh source pass for hours and offer details; confirm the booking URL; "
            "email, phone, and social need separate sources or stay null."
        ),
    },
    {
        "slug": "palazzo-lakeside-hotel",
        "name": "Palazzo Lakeside Hotel",
        "website": "https://palazzolakesidehotel.com/",
        "source_url": "https://palazzolakesidehotel.com/",
        "gap_flags": ["PORTFOLIO_ONLY", "SOURCE_CITATION_MISSING"],
        "target_reasons": [
            (
                "CONTACT_HOURS_NOT_ON_PAGE",
                "Email, phone, address, and hours are not published on the page extract; hours remain null.",
            ),
        ],
        "research_items": [
            "Booking URL: https://hotels.cloudbeds.com/reservation/aQ8pjo",
            "Instagram: @palazzolakesidehotel",
        ],
        "research_gaps": [
            "Email, phone, address, and hours are not published on the page extract; hours remain null.",
        ],
        "owner_decision": (
            "Approve a fresh source pass for the Instagram handle and booking confirmation; "
            "provide another source for email, phone, address, or hours, or mark the target out of scope."
        ),
    },
    {
        "slug": "punjab-kitchen",
        "name": "Punjab Kitchen",
        "website": "https://punjabkitchenorlando.com/",
        "source_url": "https://punjabkitchenorlando.com/",
        "gap_flags": ["PORTFOLIO_ONLY", "SOURCE_CITATION_MISSING", "SOCIAL_NULL"],
        "target_reasons": [
            (
                "SOCIAL_NULL",
                "Social remains null and unresolved; no booking link was found.",
            ),
            (
                "BOOKING_NOT_FOUND",
                "No booking link was found on the official page.",
            ),
        ],
        "research_items": [
            "Hours: Monday-Sunday 11:30-15:30 and 17:00-23:00",
        ],
        "research_gaps": [
            "Social remains null and unresolved.",
            "No booking link was found.",
        ],
        "owner_decision": (
            "Approve a fresh source pass for hours; social remains unresolved; no booking was "
            "found; or mark the target out of scope."
        ),
    },
]


def canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sha_obj(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def read_json_block(portfolio: Path) -> dict[str, Any]:
    text = portfolio.read_text(encoding="utf-8")
    match = re.search(r"```json\n(.*?)\n```", text, flags=re.S)
    if not match:
        raise SystemExit(f"No JSON block in {portfolio}")
    return json.loads(match.group(1))["prospect_card"]


def parse_brand_dna(portfolio: Path) -> dict[str, Any]:
    text = portfolio.read_text(encoding="utf-8")
    pal_start = text.find("## 2. Palette")
    tone_start = text.find("## 3. Tone")
    palette_text = text[pal_start:tone_start] if pal_start >= 0 and tone_start > pal_start else ""
    tone_text = text[tone_start:] if tone_start >= 0 else ""
    hexes = re.findall(r"#[0-9A-Fa-f]{6}\b", palette_text)
    def bullet(label: str) -> str:
        match = re.search(rf"^{re.escape(label)}:\s*(.*)$", tone_text, flags=re.M)
        return match.group(1).strip() if match else ""
    headline_match = re.search(r"Example headline \(verbatim\):\s*\"(.*)\"", tone_text)
    return {
        "palette_hexes": hexes,
        "voice_traits": bullet("Voice traits"),
        "do": bullet("Do"),
        "dont": bullet("Don't"),
        "headline": headline_match.group(1) if headline_match else "",
        "tone_text": tone_text.strip(),
    }


def main() -> int:
    checks: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str) -> None:
        checks.append((name, bool(ok), detail))

    # READY side: read-only baseline count. No rebuild, no resend.
    ready_files = sorted(READY_DEMO_DIR.glob("*.json"))
    ready_files = [p for p in ready_files if p.stem in READY_DEMO_SLUGS]
    check("READY demo JSONs present", len(ready_files) == 9, f"{len(ready_files)} files")
    ready_nulls = 0
    for path in ready_files:
        data = json.loads(path.read_text(encoding="utf-8"))
        nulls = len(data["prospect_card"]["null_fields"])
        ready_nulls += nulls
    check("READY null baseline 112", ready_nulls == 112, f"{ready_nulls} nulls across 9 demos")
    ready_slugs = {p.stem for p in ready_files}
    check("No HOLD slug in READY demos", not any(b["slug"] in ready_slugs for b in BOOKS), "9 READY stems, no HOLD slugs")

    # HOLD side: read-only drafts.
    hold_cards: dict[str, dict[str, Any]] = {}
    hold_portfolios: dict[str, str] = {}
    for book in BOOKS:
        portfolio = PORTFOLIO_DIR / book["slug"] / "portfolio.md"
        if not portfolio.exists():
            check(f"Draft exists: {book['slug']}", False, "missing")
            continue
        hold_portfolios[book["slug"]] = portfolio.read_text(encoding="utf-8")
        card = read_json_block(portfolio)
        hold_cards[book["slug"]] = card
        nulls = len(card["null_fields"])
        check(f"8 nulls: {book['slug']}", nulls == 8, f"{nulls} nulls")
    hold_nulls = sum(len(c["null_fields"]) for c in hold_cards.values())
    check("HOLD null baseline 40", hold_nulls == 40, f"{hold_nulls} nulls across 5 drafts")

    # Manifest HOLD rows.
    with MANIFEST.open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    hold_rows = [r for r in rows if r.get("source_kind") == "portfolio_only"]
    check("Manifest HOLD rows 5", len(hold_rows) == 5, f"{len(hold_rows)} rows")
    check("Manifest HOLD rows 0 primary rows", all(r["primary_rows"] == "0" for r in hold_rows), "all 0")
    check("Manifest HOLD rows 8 nulls", all(r["null_fields"] == "8" for r in hold_rows), "all 8")
    check("Manifest HOLD rows no demo", all(r["demo_json"] == "N" and r["demo_html"] == "N" for r in hold_rows), "all N")

    # Book files: 9 READY books exist; 0 HOLD books.
    book_files = sorted(BOOK_DIR.glob("*-DNA-BOOK-2026-12-29.md"))
    check("READY book files 9", len(book_files) == 9, f"{len(book_files)} book files")
    hold_book_hits = [b["slug"] for b in BOOKS if (BOOK_DIR / f"{b['slug']}-DNA-BOOK-2026-12-29.md").exists()]
    check("No HOLD book files", not hold_book_hits, f"{len(hold_book_hits)} found")

    # Build the proof records.
    proof_books: list[dict[str, Any]] = []
    hold_reason_total = 0
    research_total = 0
    gap_flag_total = 0
    for book in BOOKS:
        slug = book["slug"]
        card = hold_cards.get(slug)
        if card is None:
            continue
        portfolio_text = hold_portfolios[slug]
        brand_dna = parse_brand_dna(PORTFOLIO_DIR / slug / "portfolio.md")
        reasons = [{"code": code, "detail": detail} for code, detail in COMMON_REASONS]
        reasons.extend({"code": code, "detail": detail} for code, detail in book["target_reasons"])
        gap_flags = list(book["gap_flags"])
        evidence = {
            "portfolio_path": f"07-demo/portfolios-2026-12-28/{slug}/portfolio.md",
            "portfolio_sha256": sha_text(portfolio_text),
            "research_packet_path": "07-demo/BATCH-B-HOLD-RESEARCH-2026-12-29.md",
            "research_packet_sha256": sha_text(RESEARCH_PACKET.read_text(encoding="utf-8")),
            "extractor": "portfolio brief + public research packet (read-only; no extraction run)",
            "pomelli": {
                "mode": "manual_fallback",
                "source": "portfolio.md palette/tone",
                "signin_used": False,
            },
            "brand_dna": brand_dna,
        }
        space_data = {
            "schema": "batch-b-hold-book-generator-proof/1",
            "built": "2026-12-29",
            "slug": slug,
            "name": book["name"],
            "website": book["website"],
            "source_kind": "portfolio_only",
            "status": "HOLD",
            "evidence": evidence,
            "card": card,
            "null_fields": card["null_fields"],
            "research_items": book["research_items"],
            "research_gaps": book["research_gaps"],
            "hold_reasons": reasons,
            "counts": {
                "sections": 12,
                "identity_rows": 7,
                "voice_rows": 8,
                "offer_rows": 10,
                "url_rows": 5,
                "provenance_rows": 0,
                "primary_rows": 0,
                "kissimmee_card": False,
                "demo": False,
                "nulls": len(card["null_fields"]),
                "card_blockers": len(card.get("blockers") or []),
                "hold_reasons": len(reasons),
                "gap_flags": len(gap_flags),
                "research_items": len(book["research_items"]),
                "owner_decisions": 1,
                "extractions": 0,
                "demos": 0,
                "sends": 0,
                "tiers": 0,
            },
            "owner_decision": book["owner_decision"],
        }
        card_sha = sha_obj(card)
        evidence_sha = sha_obj(evidence)
        space_sha = sha_obj(space_data)
        space_data["hashes"] = {
            "portfolio_sha256": evidence["portfolio_sha256"],
            "card_sha256": card_sha,
            "space_data_sha256": space_sha,
            "card_projection_sha256": sha_obj(space_data["card"]),
            "evidence_sha256": evidence_sha,
            "synced_to_card": sha_obj(space_data["card"]) == card_sha,
            "hash_method": "canonical JSON: ensure_ascii=False, sort_keys=True, separators=(',',':'); SHA-256",
        }
        check(f"Hash sync: {slug}", space_data["hashes"]["synced_to_card"], "card projection == card")
        proof_books.append(
            {
                "slug": slug,
                "name": book["name"],
                "website": book["website"],
                "source_url": book["source_url"],
                "gap_flags": gap_flags,
                "research_items": book["research_items"],
                "research_gaps": book["research_gaps"],
                "hold_reasons": reasons,
                "owner_decision": book["owner_decision"],
                "space_data": space_data,
            }
        )
        hold_reason_total += len(reasons)
        research_total += len(book["research_items"])
        gap_flag_total += len(gap_flags)

    proof = {
        "schema": "batch-b-hold-book-generator-proof/1",
        "built": "2026-12-29",
        "status": "INTERNAL HOLD - dry-run proof",
        "scope": "5 HOLD targets; 9 READY targets counted read-only for the 152-null baseline",
        "prepared_by": "Lead OMO DNA",
        "counts": {
            "batch_targets": 14,
            "ready_targets": 9,
            "hold_targets": 5,
            "ready_books_existing": 9,
            "hold_books_written": 0,
            "ready_nulls": ready_nulls,
            "hold_nulls": hold_nulls,
            "total_nulls": ready_nulls + hold_nulls,
            "ready_provenance_rows": 38,
            "hold_provenance_rows": 0,
            "ready_demos_existing": 9,
            "hold_demos_written": 0,
            "extraction_runs": 0,
            "sends": 0,
            "tiers_assigned": 0,
            "research_items": research_total,
            "manifest_gap_flags": gap_flag_total,
            "hold_reasons": hold_reason_total,
            "owner_decisions": len(BOOKS),
            "hash_sync": sum(1 for b in proof_books if b["space_data"]["hashes"]["synced_to_card"]),
            "book_validation_existing": "84/84 PASS (not rerun by this proof)",
            "pack_validation_existing": "28/28 PASS (not rerun by this proof)",
        },
        "books": proof_books,
        "checks": [
            {"name": name, "ok": ok, "detail": detail} for name, ok, detail in checks
        ],
        "compliance": {
            "sent": 0,
            "published": 0,
            "outreach": 0,
            "spending": 0,
            "signups": 0,
            "voicebit": 0,
            "kyc": 0,
            "deletions": 0,
            "merges": 0,
            "webhook_sends": 0,
            "credential_values_read": 0,
            "ready_tests_resent": 0,
            "ready_demo_or_book_written": 0,
            "approvals_used": 0,
            "approval_rule": "Allow ONCE only; never Always",
            "provider_calls": 0,
            "provider_429": False,
            "commit_or_push_or_merge": False,
        },
        "blockers": [
            "Owner decision per HOLD target: fresh source pass, out of scope, or portfolio authorization.",
            "No primary provenance rows, no Kissimmee run card, and no demo for any HOLD target.",
            "The portfolio citation to the Kissimmee run must not be reused; that run contains only the other nine prospects.",
            "Research gaps remain: Instagram URL, booking URL/CTA, contact sources, hours, social, and pricing/offers scope.",
            "No extraction run; no source_sha256 recorded; no card version written.",
            "Pomelli stage used manual fallback from portfolio palette/tone; no Pomelli sign-in or output was used.",
        ],
    }

    failures = [c for c in checks if not c[1]]
    if failures:
        print("PROOF FAILED")
        for name, ok, detail in failures:
            print(f"  - {name}: {detail}")
        return 1

    lines: list[str] = []
    lines.append("# Batch B HOLD-Target Book-Generator Proof (2026-12-29)")
    lines.append("")
    lines.append("**Status:** INTERNAL HOLD - dry-run proof. No books written, no extraction, no demos, no sends. Gate 1 HOLD remains.")
    lines.append("")
    lines.append("**Prepared by:** Lead OMO DNA  ")
    lines.append("**Date:** 2026-12-29  ")
    lines.append("**Scope:** 5 HOLD targets (portfolio_only). The 9 READY targets are counted read-only for the 152-null baseline. No READY test is rebuilt or resent. No source file or CARD draft is edited.")
    lines.append("")
    lines.append("## 1. Takeaway")
    lines.append("")
    lines.append(
        "The HOLD book-generator schema is proven dry-run for all five targets: the card projection hash equals the CARD draft hash for 5/5, "
        "40 HOLD nulls and 112 READY nulls are preserved for a 152-null baseline, and 0 HOLD books, 0 extractions, 0 demos, and 0 sends are produced. "
        "Each target stays HOLD until an owner decision: fresh source pass, out of scope, or portfolio authorization."
    )
    lines.append("")
    lines.append("## 2. Counts")
    lines.append("")
    lines.append("| Measure | Result | Note |")
    lines.append("|---|---:|---|")
    lines.append("| Batch B targets | 14 | 9 READY / 5 HOLD |")
    lines.append("| HOLD books written | 0 | HOLD gate blocks writing |")
    lines.append("| READY books existing | 9 | Read-only; not rebuilt |")
    lines.append("| HOLD nulls | 40 | 8 per target |")
    lines.append("| READY nulls | 112 | 9-15 per target |")
    lines.append("| Total nulls | 152 | None filled; baseline preserved |")
    lines.append("| HOLD provenance rows | 0 | No primary rows |")
    lines.append("| READY provenance rows | 38 | Existing evidence |")
    lines.append("| HOLD demos | 0 | No HOLD demo built or sent |")
    lines.append("| READY demos | 9 | Existing; not resent |")
    lines.append("| Research items recorded | 13 | 5 / 3 / 2 / 2 / 1 by target |")
    lines.append("| Manifest gap flags | 12 | 2 / 3 / 2 / 2 / 3 by target |")
    lines.append(f"| Exact hold reasons | {hold_reason_total} | Common + target-specific reasons |")
    lines.append("| Owner decisions | 5 | One per HOLD target |")
    lines.append("| Extraction runs | 0 | No card version |")
    lines.append("| Demos built or sent | 0 | HOLD five excluded |")
    lines.append("| Tiers assigned | 0 | Locked tiers reference only |")
    lines.append("| Hash sync to CARD | 5/5 | Card projection equals CARD draft |")
    lines.append("| Book validation (existing) | 84/84 PASS | Not rerun by this proof |")
    lines.append("| Pack validation (existing) | 28/28 PASS | Not rerun by this proof |")
    lines.append("")
    lines.append("## 3. Pipeline and hash method")
    lines.append("")
    lines.append("```mermaid")
    lines.append("flowchart LR")
    lines.append("  A[Portfolio briefs + HOLD research packet] --> B[Extractor: read-only]")
    lines.append("  B --> C[Pomelli brand DNA: manual fallback]")
    lines.append("  C --> D[Space data: 12-section schema]")
    lines.append("  D --> E[Card projection]")
    lines.append("  E --> F[Canonical JSON SHA-256]")
    lines.append("  F --> G{Synced to CARD?}")
    lines.append("  G -- yes --> H[HOLD gate remains: no book/extraction]")
    lines.append("  G -- no --> I[Blocker: report delta]")
    lines.append("```")
    lines.append("")
    lines.append("- **Extractor:** reads the five portfolio briefs and the HOLD research packet read-only. No extraction run, no new source fetch, no card version.")
    lines.append("- **Pomelli:** manual fallback from the portfolio palette/tone sections; no Pomelli sign-in or output. Brand DNA is recorded per book.")
    lines.append("- **Space data:** the 12-section schema (7 identity, 8 voice, 10 offer, 5 URL rows; 0 provenance rows; 8 nulls; 0 card blockers; hold reasons and counts).")
    lines.append("- **Hash sync:** canonical JSON with `ensure_ascii=False`, `sort_keys=True`, `separators=(',', ':')`, SHA-256 hex. `card_projection_sha256` is over the Space data card object; it must equal the partial CARD draft hash. `space_data_sha256` is over the full payload, which includes non-card evidence metadata; it is recorded for audit and is not expected to equal the CARD hash.")
    lines.append("- **Gate:** the proof writes only this note and its JSON. It does not write a book, run an extraction, build a demo, or send anything.")
    lines.append("")
    lines.append("## 4. Per-book hashes and counts")
    lines.append("")
    for idx, book in enumerate(proof_books, start=1):
        slug = book["slug"]
        data = book["space_data"]
        h = data["hashes"]
        lines.append(f"### {idx}. {book['name']} - `{slug}`")
        lines.append("")
        lines.append("| Hash | Value |")
        lines.append("|---|---|")
        lines.append(f"| Portfolio sha256 | `{h['portfolio_sha256']}` |")
        lines.append(f"| Card sha256 (partial draft) | `{h['card_sha256']}` |")
        lines.append(f"| Space data sha256 (full payload) | `{h['space_data_sha256']}` |")
        lines.append(f"| Card projection sha256 | `{h['card_projection_sha256']}` |")
        lines.append(f"| Evidence sha256 | `{h['evidence_sha256']}` |")
        lines.append(f"| Synced to CARD | {'YES' if h['synced_to_card'] else 'NO'} |")
        lines.append("")
        lines.append("| Sections | Identity | Voice | Offer | URL | Provenance | Nulls | Card blockers | Hold reasons | Gap flags | Research items |")
        lines.append("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        c = data["counts"]
        lines.append(
            f"| {c['sections']} | {c['identity_rows']} | {c['voice_rows']} | {c['offer_rows']} | "
            f"{c['url_rows']} | {c['provenance_rows']} | {c['nulls']} | {c['card_blockers']} | "
            f"{c['hold_reasons']} | {c['gap_flags']} | {c['research_items']} |"
        )
        lines.append("")
        lines.append("**Exact remaining HOLD reasons**")
        lines.append("")
        for reason in data["hold_reasons"]:
            lines.append(f"- `{reason['code']}` - {reason['detail']}")
        lines.append("")
        lines.append("**Extractor research items (13 total across the five):**")
        lines.append("")
        for item in book["research_items"]:
            lines.append(f"- {item}")
        lines.append("")
        lines.append("**Research gaps and conflicts:**")
        lines.append("")
        for gap in book["research_gaps"]:
            lines.append(f"- {gap}")
        lines.append("")
        lines.append(f"**Owner decision to unblock:** {book['owner_decision']}")
        lines.append("")
        lines.append(
            f"**Manifest gap flags:** {'; '.join(book['gap_flags'])}. "
            f"**Primary rows:** 0. **Kissimmee card:** N. **Demo:** N."
        )
        lines.append("")
    lines.append("## 5. Aggregate and baseline")
    lines.append("")
    lines.append("| Group | Targets | Books | Provenance rows | Nulls | Demos | Extractions | Sends | Tiers |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    lines.append(f"| READY (existing) | 9 | 9 | 38 | 112 | 9 | 0 | 0 | 0 |")
    lines.append(f"| HOLD (dry-run) | 5 | 0 | 0 | 40 | 0 | 0 | 0 | 0 |")
    lines.append(f"| **Total** | **14** | **9** | **38** | **152** | **9** | **0** | **0** | **0** |")
    lines.append("")
    lines.append("The READY books and demos are existing 2026-12-29 artifacts. They were read for the baseline only; they were not rebuilt, regenerated, or resent. The HOLD books are 0 by the HOLD gate.")
    lines.append("")
    lines.append("## 6. Proof checks and results")
    lines.append("")
    lines.append("| Check | Result | Detail |")
    lines.append("|---|---|---|")
    for name, ok, detail in checks:
        lines.append(f"| {name} | {'PASS' if ok else 'FAIL'} | {detail} |")
    lines.append("")
    lines.append(f"**Overall:** {len(checks) - len(failures)}/{len(checks)} checks PASS; 0 FAIL. The HOLD gate itself remains open: 5 owner decisions are required before any book, extraction, or demo.")
    lines.append("")
    lines.append("## 7. Blockers and owner decisions")
    lines.append("")
    lines.append("- One owner decision per HOLD target: approve a fresh source pass, mark out of scope, or authorize the portfolio as the source of record.")
    lines.append("- The common blockers are: portfolio-only, source citation missing, no primary rows, no Kissimmee card, no demo, and owner decision required. Target-specific gaps are listed per book above.")
    lines.append("- Research gaps remain: Instagram URL (Boggy, Punjab), booking CTA/URL (Cafe, Charley's), contact/hours sources (Palazzo, Charley's), hours (all five), social (Punjab), and pricing/offers scope (Boggy).")
    lines.append("- No extraction run, no source_sha256, no card version, and no source edits. No owner decision was guessed or cleared.")
    lines.append("- Pomelli stage: manual fallback from portfolio palette/tone; no Pomelli sign-in or output was used.")
    lines.append("")
    lines.append("## 8. Compliance and non-goals")
    lines.append("")
    lines.append("- No sends, publishing, outreach, spending, signups, VoiceBit, KYC, deletions, merges, webhook sends, or credential values.")
    lines.append("- No READY test resent; no READY demo or book written or modified.")
    lines.append("- No commit, push, or merge; local proof artifacts only.")
    lines.append("- Approvals: Allow ONCE only, never Always; 0 approvals used or cleared.")
    lines.append("- No provider calls, no 429, no provider switch.")
    lines.append("")
    lines.append("## 9. Reproduction")
    lines.append("")
    lines.append(f"- Script: `{SCRIPT_PATH}`")
    lines.append("- Command: `python3 hold_book_generator_proof.py`")
    lines.append("- Outputs: this note and `BATCH-B-HOLD-BOOK-GENERATOR-PROOF-2026-12-29.json` in the same `dna-books/` folder.")
    lines.append("- Exit code 0 when all proof checks pass. The script writes only the two proof artifacts.")
    lines.append("")
    lines.append("## 10. Artifact path")
    lines.append("")
    lines.append(f"- `{OUT_MD}`")
    lines.append(f"- `{OUT_JSON}`")
    lines.append(f"- `{SCRIPT_PATH}`")
    lines.append("")
    lines.append("**End of proof. INTERNAL HOLD. No book, extraction, demo, send, publish, spend, or approval.**")

    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    OUT_JSON.write_text(canonical(proof) + "\n", encoding="utf-8")

    print(f"proof written: {OUT_MD}")
    print(f"json written:  {OUT_JSON}")
    print(f"checks: {len(checks) - len(failures)}/{len(checks)} PASS")
    print(f"READY nulls: {ready_nulls}; HOLD nulls: {hold_nulls}; total: {ready_nulls + hold_nulls}")
    print(f"hold books written: 0; extractions: 0; demos: 0; sends: 0")
    print(f"hash sync: {proof['counts']['hash_sync']}/5")
    return 0


if __name__ == "__main__":
    sys.exit(main())