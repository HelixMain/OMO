"""Rich-claims lane tests: deterministic atomizer, visibility gate,
dedupe/merge, book consumption. No network."""
import sys
from pathlib import Path

SWARM = Path(__file__).parent.parent
sys.path.insert(0, str(SWARM))
sys.path.insert(0, str(SWARM.parent / "tools" / "book"))

import rich_claims as rc  # noqa: E402

HTML = ('<html lang="en"><head><title>Conga Hotel</title>'
        '<meta name="description" content="Beach hotel">'
        '<link rel="alternate" hreflang="es" href="/es/">'
        '<script type="application/ld+json">{"@type":"Hotel","name":"Conga",'
        '"telephone":"+506 2750 0681"}</script></head><body>'
        '<h1>Welcome</h1><h2>Rooms</h2>'
        '<img src="/pool.jpg" alt="Pool at sunset">'
        '<p style="color:#aabbcc">Call +506 2750 0681</p></body></html>')


def test_atomizer_emits_rich_claims():
    claims, _ = rc.extract_page("https://x.test/", HTML, rc.now())
    fields = {c.field for c in claims}
    assert {"brand.headings", "visual.image_alt",
            "identity.language_alternates", "identity.schema_type",
            "identity.phone", "visual.palette_candidate",
            "accessibility.signals"} <= fields


def test_visibility_gate_below_070_is_confirm():
    assert rc.claim_visibility({"confidence": 0.65, "status": "draft"}) == "confirm"
    assert rc.claim_visibility({"confidence": 0.9, "status": "inferred"}) == "confirm"
    assert rc.claim_visibility({"confidence": 0.7, "status": "draft"}) == "public-eligible"
    claims, _ = rc.extract_page("https://x.test/", HTML, rc.now())
    headings = [c for c in claims if c.field == "brand.headings"]
    assert headings and all(c.confidence < 0.70 for c in headings)


def test_merge_dedupes_and_keeps_sources():
    a, _ = rc.extract_page("https://x.test/", HTML, rc.now())
    b, _ = rc.extract_page("https://x.test/rooms/", HTML, rc.now())
    merged, deduped = rc.merge_claims(a + b)
    assert deduped > 0 and len(merged) < len(a) + len(b)
    phone = [c for c in merged if c.field == "identity.phone"]
    assert phone and len(phone[0].sources) >= 1


def test_summary_categories():
    claims, _ = rc.extract_page("https://x.test/", HTML, rc.now())
    dicts = [{"field": c.field, "confidence": c.confidence,
              "status": c.status, "source_url": c.source_url} for c in claims]
    s = rc.summarize_claims(dicts)
    assert s["total"] == len(dicts) and s["by_category"]["brand"] >= 2
    assert s["visibility"]["confirm"] >= 2


def test_book_consumes_only_public_claims(monkeypatch):
    import book_renderer as br
    monkeypatch.setattr(br.ti, "tenant_npub", lambda slug: "npub1test")
    monkeypatch.setattr(br.ti, "tenant_palette_card", lambda slug: [])
    monkeypatch.setattr(br.ti, "palette_vars", lambda slug, p: {})
    monkeypatch.setattr(br.ti, "caller_url", lambda slug, name: "https://c.test/")
    monkeypatch.setattr(br.ti, "phone_url", lambda slug: "https://p.test/")
    monkeypatch.setattr(br.ti, "mesh_url", lambda slug: "https://m.test/")
    card = {"identity": {"name": "Conga"}, "version": 1, "status": "draft"}
    claims = {"claims": [
        {"field": "offers.items", "value": {"name": "Surf tour"},
         "confidence": 0.88, "status": "draft", "visibility": "public-eligible"},
        {"field": "brand.headings", "value": {"level": "h1", "text": "SECRETLOWCONF"},
         "confidence": 0.65, "status": "draft", "visibility": "confirm"},
    ]}
    pub = br.render_book(card, "conga", claims, private=False)
    assert "Surf tour" in pub and "SECRETLOWCONF" not in pub
    priv = br.render_book(card, "conga", claims, private=True)
    assert "owner-confirm/private" in priv
