"""Build internal demo config and a static page from a CARD draft.

Null stays null. Nothing is published and no link opens a mail or phone app.
"""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path

ROOT = Path("/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo")
SOURCES = {
    "conga": ROOT / "prospect-conga-boutique-hotel-card-draft.json",
    "sarinbuana": ROOT / "prospect-sarinbuana-eco-lodge-card-draft.json",
    "villa-castriota": ROOT / "prospect-villa-castriota-card-draft.json",
}
DEFAULT_OUT = ROOT / "internal-demos" / "2026-12-27"


def load_card(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if "prospect_card" not in data:
        raise ValueError(f"{path} has no prospect_card")
    return data


def demo_config(slug: str, source: Path, data: dict) -> dict:
    raw = source.read_bytes()
    card = data["prospect_card"]
    return {
        "demo": {
            "slug": slug,
            "kind": "internal-prospect-demo",
            "status": "INTERNAL_DRAFT",
            "trust_status": "UNTRUSTED_DRAFT",
            "publication": "not_published",
            "outreach": False,
            "source_file": source.name,
            "source_sha256": hashlib.sha256(raw).hexdigest(),
            "built": "2026-12-27",
            "qr_door": None,
            "endpoint": None,
        },
        "prospect_card": card,
    }


def _rows(card: dict) -> list[tuple[str, object]]:
    identity = card.get("identity") or {}
    contact = identity.get("contact") or {}
    social = identity.get("social_handles") or {}
    return [
        ("status", card.get("status")),
        ("trust_status", card.get("trust_status")),
        ("publication_status", card.get("publication_status")),
        ("legal_business_name", identity.get("legal_business_name")),
        ("brand_name", identity.get("brand_name")),
        ("business_category", identity.get("business_category")),
        ("website", identity.get("website")),
        ("social", social.get("instagram_or_other")),
        ("email", contact.get("email")),
        ("phone", contact.get("phone")),
        ("null_fields", card.get("null_fields")),
        ("blockers", card.get("blockers")),
        ("owner_questions", card.get("owner_questions")),
    ]


def render_page(config: dict) -> str:
    card = config["prospect_card"]
    name = card.get("name") or config["demo"]["slug"]
    lines = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        f"<title>{html.escape(str(name))} internal demo</title>",
        "<style>",
        "body{font-family:Georgia,serif;margin:2rem;background:#f6f1e7;color:#1c1915}",
        "main{max-width:42rem} table{border-collapse:collapse;width:100%}",
        "td,th{border-bottom:1px solid #d9d0c3;text-align:left;padding:0.35rem;vertical-align:top}",
        ".banner{background:#3f2e22;color:#f6f1e7;padding:0.6rem 0.8rem}",
        "</style>",
        "</head>",
        "<body><main>",
        '<p class="banner">INTERNAL DRAFT. Not published. Not for outreach. Null stays null.</p>',
        f"<h1>{html.escape(str(name))}</h1>",
        "<p>QR door: null. Endpoint: null. This page is a file, not a live site.</p>",
        "<table>",
        "<tr><th>Field</th><th>Value</th></tr>",
    ]
    for label, value in _rows(card):
        shown = "null" if value is None else json.dumps(value, ensure_ascii=False)
        lines.append(
            f"<tr><td>{html.escape(label)}</td><td>{html.escape(shown)}</td></tr>"
        )
    lines.append("</table>")
    lines.append(
        f"<p>Source sha256 {html.escape(config['demo']['source_sha256'])}.</p>"
    )
    lines.append("</main></body></html>\n")
    return "\n".join(lines)


def build(out_dir: Path, sources: dict[str, Path] | None = None) -> list[Path]:
    chosen = sources or SOURCES
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    index = ["# Internal prospect demos", "", "Not published. No outreach.", ""]
    for slug, source in chosen.items():
        data = load_card(source)
        config = demo_config(slug, source, data)
        config_path = out_dir / f"{slug}.json"
        page_path = out_dir / f"{slug}.html"
        config_path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        page_path.write_text(render_page(config), encoding="utf-8")
        written.extend([config_path, page_path])
        brand = config["prospect_card"].get("name")
        index.append(f"- {brand}: `{slug}.json`, `{slug}.html`")
    (out_dir / "README.md").write_text("\n".join(index) + "\n", encoding="utf-8")
    written.append(out_dir / "README.md")
    return written


if __name__ == "__main__":
    paths = build(DEFAULT_OUT)
    for path in paths:
        print(path)
