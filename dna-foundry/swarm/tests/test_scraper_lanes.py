"""Scraper lane tests: fixture-level, no network."""
import sys
from pathlib import Path

SWARM = Path(__file__).parent.parent
sys.path.insert(0, str(SWARM))

from pipeline import FetchedDocument  # noqa: E402
from scraper_lanes import (  # noqa: E402
    LANES, PlaywrightFetcher, ScrapyFetcher, TrafilaturaParser,
    lane_status, openbrand_hints,
)

HTML = ("<html><head><style>body{color:#123456}</style></head><body>"
        "<nav>junk</nav><article><h1>Conga Resort</h1>"
        "<p>Beachfront resort with pools and dining for families.</p>"
        "</article><img src='/logo.png'></body></html>")


def test_fixture_fetchers():
    for cls in (ScrapyFetcher, PlaywrightFetcher):
        doc = cls().fetch("https://x.test/", {"https://x.test/": HTML})
        assert doc.source == cls.name and "Conga" in doc.text


def test_trafilatura_main_text():
    text = TrafilaturaParser().parse(FetchedDocument("https://x.test/", HTML))
    assert "Conga Resort" in text


def test_openbrand_hints():
    hints = openbrand_hints(HTML, "https://x.test/")
    assert "#123456" in hints["palette_hints"]
    assert hints["logo_candidates"] == ["https://x.test/logo.png"]


def test_lane_registry():
    assert set(LANES) == {"scrapy", "playwright", "trafilatura", "tesseract", "paddleocr"}
    status = lane_status()
    assert status["trafilatura"] and status["scrapy"] and status["playwright"]
