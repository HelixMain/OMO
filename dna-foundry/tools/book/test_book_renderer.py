import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import book_renderer as br

CARD = {"identity": {"name": "Test Hotel", "category": "travel/lodging",
                     "description": "A test place.", "website": "https://example.com/"},
        "offerings": [{"name": "Room", "price": None}, {"name": "Tour", "price": "$50"}],
        "doors": {"identity": {"npub": None}}, "version": 1, "hash": "a"*64, "status": "draft"}

def test_null_price_never_invented(monkeypatch):
    monkeypatch.setattr(br.ti, "tenant_npub", lambda s: "npub1test")
    monkeypatch.setattr(br.ti, "tenant_palette_card", lambda s: ["#112233", "#445566"])
    monkeypatch.setattr(br.ti, "caller_url", lambda s, n="": "https://caller.example/")
    monkeypatch.setattr(br.ti, "phone_url", lambda s: "https://phone.example/")
    monkeypatch.setattr(br.ti, "mesh_url", lambda s: "https://mesh.example/")
    out = br.render_book(CARD, "test-hotel")
    assert "Room" in out and "$50" in out and out.count('class="price"') == 1
    assert "Private:" not in out
    priv = br.render_book(CARD, "test-hotel", {"claims": [{"field": "x"}]}, private=True)
    assert "Private: claims provenance" in priv

def test_fail_closed_missing_name():
    try:
        br.render_book({"identity": {}}, "x"); assert False
    except SystemExit: pass
