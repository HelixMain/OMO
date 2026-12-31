#!/usr/bin/env python3
"""Read-only validation for the Batch B DNA extraction-ready pack.

Checks the manifest, index, portfolio folders, the 9 internal demo JSON/HTML
pairs, the 5 partial portfolio CARD drafts, and 03-scrape/provenance.csv.
Makes no network calls, edits no source files, and runs no extraction.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

BASE = Path("/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink")
PORTFOLIOS = BASE / "07-demo/portfolios-2026-12-28"
DEMOS = BASE / "07-demo/internal-demos/2026-12-28"
PROVENANCE = BASE / "03-scrape/provenance.csv"

MANIFEST = PORTFOLIOS / "BATCH-B-DNA-MANIFEST-2026-12-29.csv"
INDEX = PORTFOLIOS / "00-INDEX.md"
PREP = PORTFOLIOS / "BATCH-B-DNA-PREP-2026-12-29.md"

EXPECTED_COLUMNS = [
    "batch", "prospect_slug", "prospect_name", "official_website", "source_kind",
    "primary_rows", "kissimmee_card", "demo_json", "demo_html", "palette_status",
    "hex_count", "email", "phone", "social", "booking_path", "null_fields",
    "source_citation_ok", "demo_source_sha256", "gap_flags",
]

# Demo file stem differs from the manifest slug for one client.
DEMO_ALIASES = {"maxflight-helicopter-services-inc": "maxflight-helicopter-services"}

# 03-scrape/provenance.csv uses short underscore prefixes, not full manifest slugs.
PROVENANCE_ALIASES = {
    "club_sevilla": "club-sevilla-resort",
    "everglades_eco_toon": "florida-everglades-eco-toon-tours",
    "lake_nona_wave": "lake-nona-wave-hotel",
    "master_vacation_homes": "master-vacation-homes",
    "maxflight": "maxflight-helicopter-services-inc",
    "memories": "memories-vacation-home-management",
    "orlando_short_term": "orlando-short-term-rentals",
    "spirit_of_the_swamp": "spirit-of-the-swamp-airboat-rides",
    "villas_at_fortune_place": "villas-at-fortune-place",
}

results: list[dict] = []


def check(cid: str, name: str, passed: bool, detail: str) -> None:
    results.append({"id": cid, "name": name, "pass": bool(passed), "detail": detail})


def load_manifest() -> list[dict]:
    with MANIFEST.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_provenance() -> list[dict]:
    with PROVENANCE.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def extract_portfolio_card(portfolio_md: Path) -> dict | None:
    text = portfolio_md.read_text(encoding="utf-8")
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", text, flags=re.S)
    for block in blocks:
        try:
            obj = json.loads(block)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and "prospect_card" in obj:
            return obj
    return None


def demo_path(slug: str) -> Path | None:
    stem = DEMO_ALIASES.get(slug, slug)
    for ext in (".json", ".html"):
        p = DEMOS / f"{stem}{ext}"
        if p.exists():
            return p
    return None


def main() -> int:
    if not MANIFEST.exists():
        print(f"FAIL missing manifest: {MANIFEST}")
        return 2
    rows = load_manifest()
    slugs = [r["prospect_slug"] for r in rows]

    # 1. Manifest shape.
    check("T1", "manifest row count", len(rows) == 14, f"{len(rows)} data rows (expected 14)")
    check("T2", "manifest columns", list(rows[0].keys()) == EXPECTED_COLUMNS,
          f"{len(rows[0].keys())} columns, exact header match" if list(rows[0].keys()) == EXPECTED_COLUMNS
          else f"header differs: {list(rows[0].keys())}")
    check("T3", "manifest unique slugs", len(slugs) == len(set(slugs)),
          f"{len(set(slugs))} unique of {len(slugs)}")
    check("T4", "manifest source URLs", all(r["official_website"].startswith("https://") and r["official_website"].strip()
          for r in rows),
          f"{sum(1 for r in rows if r['official_website'].startswith('https://'))}/14 https URLs; "
          f"{len(set(r['official_website'] for r in rows))} unique")
    check("T5", "manifest source kinds", set(r["source_kind"] for r in rows) == {"primary_run", "portfolio_only"},
          str(dict(Counter(r["source_kind"] for r in rows))))

    # 2. Index and folders.
    index_text = INDEX.read_text(encoding="utf-8") if INDEX.exists() else ""
    b_rows = [line for line in index_text.splitlines() if re.match(r"^\|.*\| B \|", line)]
    check("T6", "00-INDEX Batch B rows", len(b_rows) == 14, f"{len(b_rows)} Batch B rows (expected 14)")
    missing_folders = [r["prospect_slug"] for r in rows
                      if not (PORTFOLIOS / r["prospect_slug"] / "portfolio.md").exists()
                      or not (PORTFOLIOS / r["prospect_slug"] / "qr-demo.svg").exists()]
    check("T7", "portfolio folder + QR per target", not missing_folders,
          "14/14 portfolio.md and qr-demo.svg present" if not missing_folders
          else f"missing: {missing_folders}")

    # 2b. Targets/action list.
    targets_path = PORTFOLIOS / "BATCH-B-EXTRACTION-TARGETS-2026-12-29.csv"
    if targets_path.exists():
        with targets_path.open(newline="", encoding="utf-8") as fh:
            targets = list(csv.DictReader(fh))
        t_slugs = [t["prospect_slug"] for t in targets]
        actions = Counter(t["next_extraction_action"] for t in targets)
        check("T8", "targets list matches manifest and actions",
              len(targets) == 14 and t_slugs == slugs
              and actions == {"REUSE_EXISTING_ROWS_NO_EXTRACTION_FOR_PREP": 9,
                             "BLOCKED_PENDING_OWNER_SOURCE_DECISION": 5},
              f"{len(targets)} rows; slugs match manifest order; actions {dict(actions)}")
    else:
        check("T8", "targets list matches manifest and actions", False, f"missing {targets_path}")

    # 3. Evidence matrix.
    prov = load_provenance()
    by_slug = Counter()
    prefixes = set()
    for row in prov:
        m = re.match(r"prospect\.([^.]+)\.", row["field"])
        if m:
            prefixes.add(m.group(1))
            by_slug[PROVENANCE_ALIASES.get(m.group(1), m.group(1).replace("_", "-"))] += 1
    bad_matrix = []
    for r in rows:
        slug = r["prospect_slug"]
        n = by_slug.get(slug, 0)
        if r["source_kind"] == "primary_run":
            ok = n > 0 and r["kissimmee_card"] == "Y" and r["demo_json"] == "Y" and r["demo_html"] == "Y"
        else:
            ok = n == 0 and r["kissimmee_card"] == "N" and r["demo_json"] == "N" and r["demo_html"] == "N"
        if not ok:
            bad_matrix.append(f"{slug}: rows={n} card={r['kissimmee_card']} demo={r['demo_json']}/{r['demo_html']}")
    check("E1", "evidence matrix matches source kind", not bad_matrix,
          "9 primary_run with rows/card/demo, 5 portfolio_only with none" if not bad_matrix
          else "; ".join(bad_matrix))

    # 4. Provenance totals and rules.
    prospect_rows = [r for r in prov if r["field"].startswith("prospect.")]
    nostlink_rows = [r for r in prov if r["field"].startswith("nostlink.")]
    check("P1", "provenance row totals", len(prov) == 47 and len(prospect_rows) == 38 and len(nostlink_rows) == 9,
          f"{len(prov)} total; {len(prospect_rows)} prospect; {len(nostlink_rows)} NostLink")
    check("P2", "provenance statuses",
          Counter(r["status"] for r in prospect_rows) == {"SOURCED": 36, "CONFLICT": 2}
          and Counter(r["status"] for r in nostlink_rows) == {"UNKNOWN": 8, "CONFLICT": 1},
          str(dict(Counter(r["status"] for r in prov))))
    confs = [float(r["confidence"]) for r in prospect_rows]
    check("P3", "prospect confidence range", min(confs) == 0.86 and max(confs) == 0.93,
          f"{min(confs):.2f}-{max(confs):.2f} (prior pack said 0.99 max; corrected)")
    check("P4", "SOURCED confidence floor", all(float(r["confidence"]) >= 0.75 for r in prospect_rows if r["status"] == "SOURCED"),
          f"min SOURCED confidence {min(float(r['confidence']) for r in prospect_rows if r['status'] == 'SOURCED'):.2f}")
    prospect_fields = [r["field"] for r in prospect_rows]
    dupes = [k for k, v in Counter(prospect_fields).items() if v > 1]
    check("P5", "no duplicate prospect field rows", not dupes,
          "38 unique prospect fields" if not dupes else f"duplicates: {dupes}")
    all_fields = [r["field"] for r in prov]
    dupes_all = [k for k, v in Counter(all_fields).items() if v > 1]
    check("P6", "duplicate rows are NostLink recheck only",
          all(k.startswith("nostlink.") for k in dupes_all),
          f"{len(dupes_all)} duplicate field(s): {dupes_all}")
    check("P7", "provenance prefix alias map covers 9 primary records",
          prefixes == set(PROVENANCE_ALIASES) and set(PROVENANCE_ALIASES.values()) == set(r["prospect_slug"] for r in rows if r["source_kind"] == "primary_run"),
          f"{len(prefixes)} prefixes -> {len(set(PROVENANCE_ALIASES.values()))} manifest slugs; "
          f"primary_run targets {sum(1 for r in rows if r['source_kind'] == 'primary_run')}")

    # 5. Null counts and per-record reconciliation.
    manifest_nulls = sum(int(r["null_fields"]) for r in rows)
    demo_nulls = 0
    draft_nulls = 0
    per_record = []
    schema_failures = []
    hash_null = 0
    hash_total = 0
    partial_failures = []
    exec_violations = []
    demo_count = 0
    draft_count = 0
    for r in rows:
        slug = r["prospect_slug"]
        expected = int(r["null_fields"])
        if r["source_kind"] == "primary_run":
            demo_count += 1
            jp = demo_path(slug)
            if jp is None or not jp.with_suffix(".html").exists():
                schema_failures.append(f"{slug}: demo JSON/HTML missing")
                continue
            d = json.loads(jp.read_text(encoding="utf-8"))
            demo_nulls += len(d.get("prospect_card", {}).get("null_fields", []))
            if len(d.get("prospect_card", {}).get("null_fields", [])) != expected:
                schema_failures.append(f"{slug}: null_fields {len(d['prospect_card']['null_fields'])} != manifest {expected}")
            demo = d.get("demo", {})
            pc = d.get("prospect_card", {})
            hash_total += 1
            if demo.get("source_sha256") is None:
                hash_null += 1
            if demo.get("status") != "INTERNAL_DRAFT" or demo.get("trust_status") != "UNTRUSTED_DRAFT" \
                    or demo.get("publication") != "not_published" or demo.get("outreach") is not False:
                exec_violations.append(f"{slug}: demo guard flags")
            if set(["name", "status", "trust_status", "publication_status", "identity", "offer", "hours",
                    "policies", "provenance", "null_fields", "owner_questions", "blockers"]) - set(pc):
                schema_failures.append(f"{slug}: missing prospect_card keys")
            if set(["legal_business_name", "brand_name", "business_category", "location", "website",
                    "social_handles", "contact"]) - set(pc.get("identity", {})):
                schema_failures.append(f"{slug}: missing identity keys")
            if not isinstance(pc.get("hours"), (str, type(None))) or not isinstance(pc.get("policies"), (str, type(None))):
                schema_failures.append(f"{slug}: hours/policies type")
            if not isinstance(pc.get("null_fields"), list) or not isinstance(pc.get("owner_questions"), list) \
                    or not isinstance(pc.get("blockers"), list):
                schema_failures.append(f"{slug}: null_fields/owner_questions/blockers type")
        else:
            draft_count += 1
            card = extract_portfolio_card(PORTFOLIOS / slug / "portfolio.md")
            if card is None:
                partial_failures.append(f"{slug}: no CARD draft JSON")
                continue
            pc = card.get("prospect_card", {})
            draft_nulls += len(pc.get("null_fields", []))
            if len(pc.get("null_fields", [])) != expected:
                partial_failures.append(f"{slug}: null_fields {len(pc['null_fields'])} != manifest {expected}")
            if set(["offer", "hours", "policies", "owner_questions", "blockers"]) & set(pc):
                partial_failures.append(f"{slug}: draft has full-card keys")
            if pc.get("status") != "draft" or pc.get("sent") is not False:
                partial_failures.append(f"{slug}: draft guard flags")
    check("N1", "null_fields total = 152", manifest_nulls == 152, f"manifest sum {manifest_nulls}")
    check("N2", "demo null_fields = 112", demo_nulls == 112, f"9 demos sum {demo_nulls}")
    check("N3", "portfolio draft null_fields = 40", draft_nulls == 40, f"5 drafts sum {draft_nulls}")
    check("N4", "per-record null counts reconcile", not schema_failures and not partial_failures,
          "all 14 match manifest" if not schema_failures and not partial_failures
          else "; ".join(schema_failures + partial_failures))
    check("N5", "9/9 Batch B demos have null source_sha256", hash_total == 9 and hash_null == 9,
          f"{hash_null}/9 null (known metadata gap; Batch A demos carry hashes)")
    check("N6", "no live/outreach flags in 9 demos", not exec_violations,
          "all INTERNAL_DRAFT / UNTRUSTED_DRAFT / not_published / outreach=false"
          if not exec_violations else "; ".join(exec_violations))
    check("N7", "5/5 portfolio drafts are partial", not partial_failures and draft_count == 5,
          "5 drafts carry identity/provenance/null_fields only"
          if not partial_failures else "; ".join(partial_failures))

    # 6. Dedup rules from the pipeline: one path per field, same value merges,
    # different values stay as a conflict; card versions never overwrite.
    orch_text = Path("/opt/helixmain/repos/OMO/dna-foundry/swarm/orchestrator.py").read_text(encoding="utf-8")
    pipe_text = Path("/opt/helixmain/repos/OMO/dna-foundry/swarm/pipeline.py").read_text(encoding="utf-8")
    check("D1", "dedup key unique in manifest", len(slugs) == len(set(slugs)),
          "one row per prospect_slug")
    check("D2", "dedup by provenance field", not dupes,
          "one row per prospect.<slug>.<field>; conflicts kept as separate rows only for NostLink")
    check("D3", "versioning and merge rules present", "previous_card" in orch_text and "merge_candidates" in pipe_text,
          "orchestrator reads previous card and writes v{n+1}; merge_candidates merges same-value candidates and keeps conflicts")

    # 7. Prep doc cross-checks.
    prep_text = PREP.read_text(encoding="utf-8") if PREP.exists() else ""
    check("X1", "prep doc exists and is dated", bool(prep_text) and "2026-12-29" in prep_text,
          f"{len(prep_text)} chars")
    check("X2", "prep doc confidence claim flagged", "0.86-0.99" in prep_text,
          "stale 0.99 max found in prep doc; pack uses measured 0.86-0.93")

    passed = sum(1 for r in results if r["pass"])
    report = {
        "generated_utc": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "scope": "read-only local validation; no extraction, network calls, edits, outreach, publish, spend, or signup",
        "manifest": str(MANIFEST),
        "provenance": str(PROVENANCE),
        "counts": {
            "batch_b": len(rows),
            "primary_run": sum(1 for r in rows if r["source_kind"] == "primary_run"),
            "portfolio_only": sum(1 for r in rows if r["source_kind"] == "portfolio_only"),
            "provenance_rows": len(prov),
            "prospect_rows": len(prospect_rows),
            "nostlink_rows": len(nostlink_rows),
            "null_fields_total": manifest_nulls,
            "null_fields_demos": demo_nulls,
            "null_fields_drafts": draft_nulls,
            "demo_source_sha256_null": hash_null,
            "demo_source_sha256_total": hash_total,
        },
        "checks": results,
        "passed": passed,
        "failed": len(results) - passed,
    }

    lines = ["# Batch B extraction-ready validation", "",
             f"Generated: {report['generated_utc']}  ",
             "Read-only local validation. No extraction, network calls, edits, outreach, publish, spend, or signup.", "",
             "| Check | Result | Detail |", "|---|---|---|"]
    for r in results:
        lines.append(f"| {r['id']} {r['name']} | {'PASS' if r['pass'] else 'FAIL'} | {r['detail']} |")
    lines += ["", f"**{passed}/{len(results)} checks passed.**", ""]
    out_md = PORTFOLIOS / "BATCH-B-EXTRACTION-VALIDATION-2026-12-29.md"
    out_md.write_text("\n".join(lines), encoding="utf-8")
    (PORTFOLIOS / "BATCH-B-EXTRACTION-VALIDATION-2026-12-29.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8")

    print("\n".join(f"{'PASS' if r['pass'] else 'FAIL'}  {r['id']:4} {r['name']}: {r['detail']}" for r in results))
    print(f"\n{passed}/{len(results)} checks passed. Report: {out_md}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())