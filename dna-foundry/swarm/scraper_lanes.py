"""Additional open-source scraper lanes for DNA Foundry swarm.

Installed/proven 2027-01-01 per extraction-pipeline-gap-map ranked list.
Each lane is fail-closed: missing package or empty result raises
FetcherUnavailable/ParserUnavailable, never synthesizes content.
Null stays null; lanes return raw text only, grounding happens in pipeline.

Lanes:
  fetchers: scrapy (static, robots-aware), playwright (JS render)
  parsers:  trafilatura (main-text), tesseract (OCR fallback)
  brand:    openbrand-pattern palette/logo heuristics (MIT pattern, own code)

Blocked by owner doctrine / no-signup rule (not here): gosom Maps,
Firecrawl hosted, Apify. Botasaurus/Moltskin: neither installed —
Playwright covers JS render; pick later if profile isolation needed.
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Any
from urllib.parse import urljoin, urlparse

from pipeline import FetchedDocument, FetcherUnavailable, ParsedDocument, ParserUnavailable


class ScrapyFetcher:
    """Deterministic static lane. Single-URL fetch via Scrapy downloader
    semantics (robots obeyed when ROBOTSTXT_OBEY); no JS rendering."""
    name = "scrapy"

    def fetch(self, url: str, fixtures: dict[str, str] | None = None) -> FetchedDocument:
        if fixtures is not None and url in fixtures:
            return FetchedDocument(url, fixtures[url], "text/html", self.name)
        import importlib.util
        if importlib.util.find_spec("scrapy") is None:
            raise FetcherUnavailable("scrapy is not installed")
        # Subprocess: Twisted reactor cannot restart in-process.
        import json
        import subprocess
        import sys
        import tempfile
        import os
        spider = (
            "import scrapy, json\n"
            "class S(scrapy.Spider):\n"
            "    name='lane'\n"
            "    custom_settings={'ROBOTSTXT_OBEY':True,'LOG_ENABLED':False,"
            "'USER_AGENT':'NostLink-Extractor/1.0','DOWNLOAD_TIMEOUT':20}\n"
            "    async def start(self):\n"
            f"        yield scrapy.Request({url!r}, callback=self.parse)\n"
            "    def parse(self, response):\n"
            "        yield {'status':response.status,'text':response.text,"
            "'ctype':response.headers.get(b'Content-Type',b'text/html').decode('latin-1')}\n"
        )
        with tempfile.TemporaryDirectory() as td:
            sp, out = os.path.join(td, "s.py"), os.path.join(td, "o.json")
            open(sp, "w").write(spider)
            try:
                subprocess.run([sys.executable, "-m", "scrapy", "runspider", sp,
                                "-o", out], timeout=45, capture_output=True)
                items = json.load(open(out))
            except Exception as exc:
                raise FetcherUnavailable(f"scrapy fetch failed for {url}: {type(exc).__name__}") from exc
        if not items or items[0].get("status", 0) >= 400 or not items[0].get("text"):
            raise FetcherUnavailable(f"scrapy fetch {url}: no usable response (robots/blocked?)")
        ctype = items[0].get("ctype", "text/html").split(";")[0]
        return FetchedDocument(url, items[0]["text"], ctype, self.name)


class PlaywrightFetcher:
    """JS-render lane (headless Chromium). Returns rendered HTML."""
    name = "playwright"

    def fetch(self, url: str, fixtures: dict[str, str] | None = None) -> FetchedDocument:
        if fixtures is not None and url in fixtures:
            return FetchedDocument(url, fixtures[url], "text/html", self.name)
        try:
            from playwright.sync_api import sync_playwright
        except Exception as exc:
            raise FetcherUnavailable("playwright is not installed") from exc
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                try:
                    page = browser.new_page(user_agent="NostLink-Extractor/1.0")
                    page.goto(url, wait_until="networkidle", timeout=30000)
                    html = page.content()
                finally:
                    browser.close()
        except Exception as exc:
            raise FetcherUnavailable(f"playwright fetch failed for {url}: {type(exc).__name__}") from exc
        if not html or len(html) < 50:
            raise FetcherUnavailable(f"playwright returned empty render for {url}")
        return FetchedDocument(url, html, "text/html", self.name)


class TrafilaturaParser:
    """Main-text extraction; better boilerplate removal than html-text."""
    name = "trafilatura"

    def parse(self, doc: FetchedDocument) -> str:
        try:
            import trafilatura
        except Exception as exc:
            raise ParserUnavailable("trafilatura is not installed") from exc
        text = trafilatura.extract(doc.text, url=doc.url, include_links=False,
                                   include_tables=True) or ""
        if not text.strip():
            raise ParserUnavailable("trafilatura returned empty text")
        return text.strip()


class TesseractParser:
    """OCR fallback for images/scans when PaddleOCR unavailable."""
    name = "tesseract"

    def parse(self, doc: FetchedDocument) -> str:
        try:
            import pytesseract
            from PIL import Image
        except Exception as exc:
            raise ParserUnavailable("pytesseract/Pillow not installed") from exc
        import io
        import urllib.request
        try:
            if doc.url.startswith(("http://", "https://")):
                req = urllib.request.Request(doc.url, headers={"User-Agent": "NostLink-Extractor/1.0"})
                raw = urllib.request.urlopen(req, timeout=20).read()
            else:
                raw = open(doc.url, "rb").read()
            text = pytesseract.image_to_string(Image.open(io.BytesIO(raw))) or ""
        except Exception as exc:
            raise ParserUnavailable(f"tesseract failed: {type(exc).__name__}") from exc
        if not text.strip():
            raise ParserUnavailable("tesseract returned empty text")
        return text.strip()


class PaddleOCR3Parser:
    """PaddleOCR 3.x adapter (pipeline.PaddleOCRParser targets 2.x API)."""
    name = "paddleocr"

    def parse(self, doc: FetchedDocument) -> str:
        try:
            from paddleocr import PaddleOCR
        except Exception as exc:
            raise ParserUnavailable("paddleocr is not installed") from exc
        try:
            # enable_mkldnn=False: oneDNN PIR bug on this CPU (2027-01-01)
            ocr = PaddleOCR(lang="en", enable_mkldnn=False)
            result = ocr.predict(doc.url)
            lines: list[str] = []
            for page in result or []:
                texts = []
                if isinstance(page, dict):
                    texts = page.get("rec_texts") or []
                else:
                    texts = getattr(page, "rec_texts", None) or (page.get("rec_texts") if hasattr(page, "get") else []) or []
                lines.extend(str(t) for t in texts)
        except Exception as exc:
            raise ParserUnavailable(f"paddleocr failed: {type(exc).__name__}: {exc}") from exc
        if not lines:
            raise ParserUnavailable("paddleocr returned empty text")
        return "\n".join(lines)


_HEX = re.compile(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
_LOGO = re.compile(r'<(?:img|link)[^>]+(?:src|href)=["\']([^"\']*(?:logo|icon|favicon)[^"\']*)["\']', re.I)


def openbrand_hints(html: str, base_url: str) -> dict[str, Any]:
    """OpenBrand-pattern heuristics (own implementation): dominant CSS hex
    colours + logo/icon candidates. Hints only — draft claims, never
    owner-confirmed facts."""
    colours = Counter(c.lower() for c in _HEX.findall(html or ""))
    palette = [c for c, _ in colours.most_common(8)
               if c not in ("#fff", "#ffffff", "#000", "#000000")]
    logos = [urljoin(base_url, m) for m in _LOGO.findall(html or "")][:5]
    return {"palette_hints": palette, "logo_candidates": logos, "source": "openbrand-pattern"}


LANES: dict[str, Any] = {
    "scrapy": ScrapyFetcher,
    "playwright": PlaywrightFetcher,
    "trafilatura": TrafilaturaParser,
    "tesseract": TesseractParser,
    "paddleocr": PaddleOCR3Parser,
}


def lane_status() -> dict[str, bool]:
    """Which lanes are importable in this environment (proof surface)."""
    import importlib.util
    mods = {"scrapy": "scrapy", "playwright": "playwright",
            "trafilatura": "trafilatura", "tesseract": "pytesseract",
            "crawl4ai": "crawl4ai", "docling": "docling", "paddleocr": "paddleocr"}
    return {k: importlib.util.find_spec(m) is not None for k, m in mods.items()}
