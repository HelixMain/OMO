"""Build internal Batch B demo pairs for the 9 READY targets.

Read-only inputs: the 2026-12-28 demo JSON/HTML pairs and the Batch B books.
Writes a dated 2026-12-29 output set with a locked NostLink tier reference.

No extraction, no outreach, no publish, no spend, no signups, no KYC, no VoiceBit.
"""

from __future__ import annotations

import json
from pathlib import Path

BASE = Path("/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink")
SRC = BASE / "07-demo/internal-demos/2026-12-28"
OUT = BASE / "07-demo/internal-demos/2026-12-29-batchB-ready"

READY_SLUGS = [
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

HOLD_SLUGS = {
    "boggy-creek-airboat-adventures",
    "cafe-tu-tu-tango",
    "charleys-steak-house",
    "palazzo-lakeside-hotel",
    "punjab-kitchen",
}

TIERS = [
    {
        "id": "lean",
        "monthly_usd": 299,
        "setup_usd": 750,
        "voice_minutes": 500,
        "public_price": True,
    },
    {
        "id": "assistant",
        "monthly_usd": 500,
        "setup_usd": 1000,
        "voice_minutes": 1000,
        "public_price": True,
    },
    {
        "id": "full",
        "monthly_usd": 1500,
        "setup_usd": 1500,
        "voice_minutes": 2000,
        "public_price": True,
    },
    {
        "id": "elite",
        "monthly_usd": None,
        "setup_usd": None,
        "voice_minutes": None,
        "public_price": False,
        "note": "Custom, contact-us only, no public price",
    },
]


def tier_reference() -> dict:
    return {
        "status": "locked_reference",
        "prospect_tier": None,
        "currency": "USD",
        "source": "Owner instruction 2026-12-29",
        "note": "Reference only. No prospect tier is assigned and this is not a quote.",
        "tiers": TIERS,
    }


def tier_section() -> str:
    rows = []
    for tier in TIERS:
        if tier["id"] == "elite":
            value = "Custom, contact-us only, no public price"
        else:
            value = f"${tier['monthly_usd']:,}/mo + ${tier['setup_usd']:,} setup / {tier['voice_minutes']:,} min"
        rows.append(
            f"<tr><td>{tier['id'].title()}</td><td>{value}</td>"
            f"<td>{'Public' if tier['public_price'] else 'Contact-us only'}</td></tr>"
        )
    table = "\n".join(rows)
    return f"""
<h2 class="tier">Locked NostLink tier reference (internal)</h2>
<table class="tier">
<tr><th>Tier</th><th>Price and setup</th><th>Public price</th></tr>
{table}
</table>
<p>No prospect tier is assigned. This reference is not a quote. Elite is custom and contact-us only.</p>
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    failures: list[str] = []
    for slug in READY_SLUGS:
        src_json = SRC / f"{slug}.json"
        src_html = SRC / f"{slug}.html"
        if not src_json.exists() or not src_html.exists():
            failures.append(f"missing source pair for {slug}")
            continue
        original = json.loads(src_json.read_text(encoding="utf-8"))
        built = json.loads(json.dumps(original))
        built["nostlink_tier_reference"] = tier_reference()
        built["demo"]["rebuilt"] = "2026-12-29"
        (OUT / f"{slug}.json").write_text(
            json.dumps(built, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        page = src_html.read_text(encoding="utf-8")
        if "</main>" not in page:
            failures.append(f"no main close in {slug}.html")
            continue
        page = page.replace("</main>", tier_section() + "</main>", 1)
        (OUT / f"{slug}.html").write_text(page, encoding="utf-8")

    for slug in HOLD_SLUGS:
        if (OUT / f"{slug}.json").exists() or (OUT / f"{slug}.html").exists():
            failures.append(f"HOLD target present in output: {slug}")

    report = [
        "# Batch B ready demo build, QA report (2026-12-29)",
        "",
        "Status: internal draft, prep only. No extraction, outreach, publishing, signups, spend, KYC, or VoiceBit.",
        "",
        f"Built pairs: {len(READY_SLUGS)} JSON and {len(READY_SLUGS)} HTML.",
        f"HOLD targets excluded: {len(HOLD_SLUGS)}.",
        "",
        "| Check | Result | Detail |",
        "| --- | --- | --- |",
        f"| B1 9 JSON pairs exist | {'PASS' if all((OUT / f'{s}.json').exists() for s in READY_SLUGS) else 'FAIL'} | 9 of 9 |",
        f"| B2 9 HTML pairs exist | {'PASS' if all((OUT / f'{s}.html').exists() for s in READY_SLUGS) else 'FAIL'} | 9 of 9 |",
        f"| B3 no HOLD target present | {'PASS' if not failures else 'FAIL'} | {len(HOLD_SLUGS)} excluded |",
        f"| B4 tier reference in every JSON | {'PASS' if all('nostlink_tier_reference' in json.loads((OUT / f'{s}.json').read_text()) for s in READY_SLUGS) else 'FAIL'} | 4 tiers each |",
        f"| B5 prospect tier null in every JSON | {'PASS' if all(json.loads((OUT / f'{s}.json').read_text())['nostlink_tier_reference']['prospect_tier'] is None for s in READY_SLUGS) else 'FAIL'} | 9 of 9 |",
        f"| B6 no contact or send links | {'PASS' if all('mailto:' not in (OUT / f'{s}.html').read_text() and 'tel:' not in (OUT / f'{s}.html').read_text() for s in READY_SLUGS) else 'FAIL'} | 9 of 9 |",
        f"| B7 publication and outreach flags | {'PASS' if all(json.loads((OUT / f'{s}.json').read_text())['demo']['publication'] == 'not_published' and json.loads((OUT / f'{s}.json').read_text())['demo']['outreach'] is False for s in READY_SLUGS) else 'FAIL'} | 9 of 9 |",
        f"| B8 qr_door and endpoint null | {'PASS' if all(json.loads((OUT / f'{s}.json').read_text())['demo']['qr_door'] is None and json.loads((OUT / f'{s}.json').read_text())['demo']['endpoint'] is None for s in READY_SLUGS) else 'FAIL'} | 9 of 9 |",
        "",
        f"Failures: {len(failures)}",
    ]
    (OUT / "QA-REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())