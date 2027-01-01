"""Lane-agent swarm tests: profiles, SID-ready slots, fail-closed stubs,
orchestrator dedupe/report with stubbed spawns. No network."""
import sys
from pathlib import Path

SWARM = Path(__file__).parent.parent
sys.path.insert(0, str(SWARM))

import lane_agents  # noqa: E402
from lane_agents import PROFILES, run_lane, run_swarm  # noqa: E402


def test_profiles_complete():
    ready = {n for n, p in PROFILES.items() if p["status"] == "ready"}
    assert ready == {"crawl4ai", "playwright", "scrapy", "trafilatura",
                     "docling", "paddleocr", "tesseract", "openbrand",
                     "rich-claims", "reviews", "social"}
    assert len(PROFILES) == 18  # +reviews/social enhancement lanes
    for name in ("firecrawl", "apify", "gosom-maps", "agent-reach"):
        assert PROFILES[name]["status"] == "blocked" and PROFILES[name]["reason"]
    for name in ("botasaurus", "moltskin"):
        assert PROFILES[name]["status"] == "planned" and PROFILES[name]["reason"]


def test_sid_ready_identity_slots_unminted():
    for name, prof in PROFILES.items():
        ident = prof["identity"]
        assert ident["sid_id"] is None and ident["npub"] is None
        assert ident["memory_namespace"] == f"lane-agent:{name}"
        assert "model" in ident and "profile" in ident


def test_blocked_lane_fail_closed():
    res = run_lane("firecrawl", "https://x.test/")
    assert res["ok"] is False and res["status"] == "blocked"
    assert run_lane("nope", "https://x.test/")["ok"] is False


def test_orchestrator_dedupe_and_report(tmp_path, monkeypatch):
    def fake_spawn(lane, url, html_file="", timeout=120):
        if lane == "openbrand":
            return {"lane": lane, "ok": True, "url": url, "findings": [
                {"path": "visual", "value": {"palette_hints": ["#123456"]},
                 "confidence": 0.5, "source_text": "color #123456"}]}
        if lane == "rich-claims":
            return {"lane": lane, "ok": True, "url": url,
                    "claims": [{"field": "brand.headings", "confidence": 0.65,
                                "status": "draft", "source_url": url,
                                "visibility": "confirm"}],
                    "summary": {"total": 1}, "crawl": {"pages_crawled": 3}}
        if lane == "trafilatura":
            return {"lane": lane, "ok": True, "url": url,
                    "text": "Main text only, cleaner than rendered page body here."}
        if lane == "scrapy":
            return {"lane": lane, "ok": False, "url": url, "error": "robots"}
        return {"lane": lane, "ok": True, "url": url,
                "text": "Rendered page body with enough text to pass the floor.",
                "html": "<html>color #123456</html>"}
    monkeypatch.setattr(lane_agents, "_spawn", fake_spawn)
    out = run_swarm("https://x.test/", ["https://x.test/"], workdir=tmp_path)
    lanes = {p["lane"] for p in out["pages"]}
    assert "crawl4ai" in lanes and "trafilatura" in lanes
    # playwright duplicate of crawl4ai text deduped, credited as corroborating
    assert any("playwright" in p["lanes"] for p in out["pages"])
    assert out["findings"][0]["lane"] == "openbrand"
    rep = out["lane_report"]
    assert rep["scrapy"]["errors"] and rep["firecrawl"]["status"] == "blocked"
    assert rep["openbrand"]["findings"] == 1
    assert len(out["claims"]) == 1 and rep["rich-claims"]["findings"] == 1
    assert out["claims"][0]["visibility"] == "confirm"  # never field-merged
