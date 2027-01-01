#!/usr/bin/env python3
"""Scraper-agent swarm: each extraction lane is its own agent unit.

Owner direction 2027-01-01: original rich extraction enhanced by extra
scrapers, EACH scraper its own agent, orchestrator chains them, merge
grounded into CARD. Every lane agent has a profile (name, kind, input
contract, output contract, status) and runs as a sandboxed subprocess
with the venv that actually has its package. Fail-closed: a lane that
errors, times out, or returns empty contributes nothing and is reported
in the lane report; it never synthesizes content. All lane output feeds
the existing grounded merge (merge_candidates): ungrounded dropped,
null stays null, conflicts queued, owner-confirmed never overwritten
(merge only ever produces draft candidates).

Lane output contracts:
  fetcher/parser agents -> {"lane", "ok", "url", "text", "html"?}
  brand agent           -> {"lane", "ok", "url", "findings":[...]}
  finding = {"path", "value", "confidence", "source_text"} source-tagged
  by lane in the orchestrator report.

Blocked/planned lanes are registered stubs with reasons; they are never
spawned. Firecrawl/Apify: signup+spending is an owner decision.
gosom Maps: conflicts no-Google-Maps-scraping doctrine, owner decision.
Agent-Reach/Botasaurus/Moltskin: not installed, planned only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlparse

SWARM = Path(__file__).resolve().parent
sys.path.insert(0, str(SWARM))
os.environ.setdefault("CRAWL4AI_NO_CLOUD_NOTICE", "1")

SWARM_PY = str(SWARM / ".venv" / "bin" / "python")
LANES_PY = "/opt/helixmain/venv/bin/python"

# name -> profile. status: ready | blocked | planned
PROFILES: dict[str, dict] = {
    "crawl4ai":    {"kind": "fetcher", "status": "ready", "python": SWARM_PY,
                    "input": "url", "output": "rendered page text+html"},
    "playwright":  {"kind": "fetcher", "status": "ready", "python": SWARM_PY,
                    "input": "url", "output": "JS-rendered page text+html"},
    "scrapy":      {"kind": "fetcher", "status": "ready", "python": LANES_PY,
                    "input": "url", "output": "static page text+html (robots obeyed)"},
    "trafilatura": {"kind": "parser", "status": "ready", "python": LANES_PY,
                    "input": "html file", "output": "main-content text"},
    "docling":     {"kind": "parser", "status": "ready", "python": LANES_PY,
                    "input": "document url (pdf/doc)", "output": "parsed text"},
    "paddleocr":   {"kind": "parser", "status": "ready", "python": LANES_PY,
                    "input": "image url", "output": "OCR text"},
    "tesseract":   {"kind": "parser", "status": "ready", "python": LANES_PY,
                    "input": "image url", "output": "OCR text (fallback)"},
    "openbrand":   {"kind": "brand", "status": "ready", "python": LANES_PY,
                    "input": "html file", "output": "visual finding (palette hints, inferred)"},
    "rich-claims": {"kind": "claims", "status": "ready", "python": SWARM_PY,
                    "input": "seed url (own-site crawl, page cap 40)",
                    "output": "deterministic claims evidence layer beneath CARD fields; conf<0.70 confirm/private"},
    "pomelli":     {"kind": "importer", "status": "ready-manual", "python": SWARM_PY,
                    "input": "export file (owner-supplied)", "output": "inferred claims, conf<=0.69, confirm/private"},
    "reviews":     {"kind": "claims", "status": "ready", "python": SWARM_PY,
                    "input": "seed url (existing on-box scorecard by host match)",
                    "output": "per-source rating claims + scorecard + drift vs CARD; null stays null"},
    "social":      {"kind": "claims", "status": "ready", "python": SWARM_PY,
                    "input": "homepage html file",
                    "output": "public social profile claims from own-site links only"},
    "firecrawl":   {"kind": "fetcher", "status": "blocked",
                    "reason": "hosted signup+spending is an owner decision"},
    "apify":       {"kind": "fetcher", "status": "blocked",
                    "reason": "signup+spending is an owner decision"},
    "gosom-maps":  {"kind": "fetcher", "status": "blocked",
                    "reason": "conflicts no-Google-Maps-scraping doctrine; owner decision"},
    "agent-reach": {"kind": "fetcher", "status": "blocked",
                    "reason": "evaluated 2027-01-01: MIT/$0, but X/FB/IG/Reddit channels need cookie auth (platform ToS risk) and installer pulls system deps + background browser (disk 87%); default channels do not cover public business social signals. Social lane covers public own-site profile links instead"},
    "botasaurus":  {"kind": "fetcher", "status": "planned",
                    "reason": "not installed; Playwright covers JS render until profile isolation needed"},
    "moltskin":    {"kind": "fetcher", "status": "planned",
                    "reason": "not installed; evaluate vs Botasaurus later"},
}

# SID-ready identity slot per lane agent. SID birth engine is
# documented-unimplemented (readiness packet 2027-01-01): NO sid_id/npub
# is minted here. Slots stay null so SID birth can stamp identity later
# without redesign. Model is pinned per agent in its profile (owner
# rule: each agent model pinned in SID configuration).
def _identity(lane: str) -> dict:
    return {"sid_id": None, "npub": None,
            "model": "kilo-auto/free" if lane == "schema-llm" else None,
            "memory_namespace": f"lane-agent:{lane}",
            "profile": f"scraper-lane:{lane}"}

for _name, _prof in PROFILES.items():
    _prof["identity"] = _identity(_name)

DOC_EXT = (".pdf", ".doc", ".docx", ".pptx", ".xlsx")
IMG_EXT = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tiff")


def _emit(obj: dict) -> int:
    print(json.dumps(obj))
    return 0 if obj.get("ok") else 2


def run_lane(lane: str, url: str, html_file: str = "") -> dict:
    """Execute one lane agent in-process (this process IS the sandbox unit
    when invoked via CLI by the orchestrator)."""
    prof = PROFILES.get(lane)
    if prof is None:
        return {"lane": lane, "ok": False, "error": "unknown lane"}
    if prof["status"] not in ("ready", "ready-manual"):
        return {"lane": lane, "ok": False, "status": prof["status"],
                "error": prof.get("reason", "not ready")}
    try:
        from pipeline import DocumentParsers, FetchedDocument, fetcher_for_tenant, html_to_text
        if lane == "crawl4ai":
            doc = fetcher_for_tenant().fetch(url, None)
            return {"lane": lane, "ok": True, "url": url, "source": doc.source,
                    "text": DocumentParsers().parse(doc).text, "html": doc.text[:200000]}
        if lane in ("scrapy", "playwright"):
            from scraper_lanes import PlaywrightFetcher, ScrapyFetcher
            cls = ScrapyFetcher if lane == "scrapy" else PlaywrightFetcher
            doc = cls().fetch(url, None)
            return {"lane": lane, "ok": True, "url": url, "source": doc.source,
                    "text": html_to_text(doc.text), "html": doc.text[:200000]}
        if lane == "trafilatura":
            from scraper_lanes import TrafilaturaParser
            html = Path(html_file).read_text(errors="replace")
            text = TrafilaturaParser().parse(FetchedDocument(url, html))
            return {"lane": lane, "ok": True, "url": url, "text": text}
        if lane == "openbrand":
            from scraper_lanes import openbrand_hints
            html = Path(html_file).read_text(errors="replace")
            hints = openbrand_hints(html, url)
            findings = []
            if hints["palette_hints"]:
                findings.append({
                    "path": "visual",
                    "value": {"palette_hints": hints["palette_hints"],
                              "logo_candidates": hints["logo_candidates"]},
                    "confidence": 0.5,  # inferred hints, always owner-confirm
                    "source_text": html[:200000],
                })
            return {"lane": lane, "ok": bool(findings), "url": url, "findings": findings}
        if lane == "reviews":
            from enhancement_claims import run_reviews
            return run_reviews(url, slug=os.environ.get("HELIX_COMPANY_SLUG", ""))
        if lane == "social":
            from enhancement_claims import run_social
            html = Path(html_file).read_text(errors="replace") if html_file else ""
            return run_social(url, html)
        if lane == "pomelli":
            from enhancement_claims import run_pomelli
            if not html_file:
                return {"lane": lane, "ok": False, "url": url,
                        "error": "owner-supplied Pomelli export file required"}
            return run_pomelli(url, html_file)
        if lane == "rich-claims":
            from rich_claims import run_rich_claims
            return run_rich_claims(url)
        if lane == "docling":
            from pipeline import DoclingParser
            text = DoclingParser().parse(FetchedDocument(url, ""))
            return {"lane": lane, "ok": True, "url": url, "text": text}
        if lane == "paddleocr":
            from scraper_lanes import PaddleOCR3Parser
            text = PaddleOCR3Parser().parse(FetchedDocument(url, ""))
            return {"lane": lane, "ok": True, "url": url, "text": text}
        if lane == "tesseract":
            from scraper_lanes import TesseractParser
            text = TesseractParser().parse(FetchedDocument(url, ""))
            return {"lane": lane, "ok": True, "url": url, "text": text}
    except Exception as exc:  # fail-closed per lane
        return {"lane": lane, "ok": False, "url": url,
                "error": f"{type(exc).__name__}: {exc}"[:300]}
    return {"lane": lane, "ok": False, "error": "unhandled lane"}


def _spawn(lane: str, url: str, html_file: str = "", timeout: int = 120) -> dict:
    prof = PROFILES[lane]
    cmd = [prof["python"], str(Path(__file__).resolve()), "run",
           "--lane", lane, "--url", url]
    if html_file:
        cmd += ["--html-file", html_file]
    env = {**os.environ, "CRAWL4AI_NO_CLOUD_NOTICE": "1",
           "HELIX_COMPANY_SLUG": os.environ.get("HELIX_COMPANY_SLUG", "")}
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout, env=env)
        lines = [l for l in p.stdout.strip().split("\n") if l.strip()]
        for line in reversed(lines):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                continue
        return {"lane": lane, "ok": False, "url": url,
                "error": f"no JSON from lane agent (exit {p.returncode})"}
    except subprocess.TimeoutExpired:
        return {"lane": lane, "ok": False, "url": url, "error": "lane timeout"}
    except Exception as exc:
        return {"lane": lane, "ok": False, "url": url,
                "error": f"spawn failed: {type(exc).__name__}"}


def _text_key(text: str) -> str:
    norm = " ".join((text or "").lower().split())
    return hashlib.sha256(norm.encode()).hexdigest()[:16]


def run_swarm(start_url: str, targets: list[str], *, workdir: Path,
              max_pages: int = 12, pomelli_file: str = "",
              company_slug: str = "") -> dict:
    """Orchestrator: fan lane agents out in parallel, dedupe pages by
    content, collect findings, report per-lane contribution."""
    report: dict[str, dict] = {
        name: {"status": p["status"], "kind": p["kind"],
               **({"reason": p["reason"]} if "reason" in p else {}),
               "attempted": 0, "ok": 0, "pages": 0, "findings": 0, "errors": []}
        for name, p in PROFILES.items()
    }
    jobs: list[tuple[str, str, str]] = []  # lane, url, html_file
    # Rich-claims lane crawls the whole own site itself (cap 40, claim
    # lane only; schema page cap unchanged) in parallel with fetchers.
    jobs.append(("rich-claims", start_url, ""))
    jobs.append(("reviews", start_url, ""))
    if pomelli_file:
        jobs.append(("pomelli", start_url, pomelli_file))
    for t in targets:
        jobs.append(("crawl4ai", t, ""))
    for t in targets[:4]:
        jobs.append(("scrapy", t, ""))
        jobs.append(("playwright", t, ""))
    for t in targets:
        low = urlparse(t).path.lower()
        if low.endswith(DOC_EXT):
            jobs.append(("docling", t, ""))
        if low.endswith(IMG_EXT):
            jobs.append(("paddleocr", t, ""))
            jobs.append(("tesseract", t, ""))

    results: list[dict] = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futs = {pool.submit(_spawn, lane, url, hf,
                            300 if lane == "rich-claims" else 120): (lane, url)
                for lane, url, hf in jobs}
        for fut in as_completed(futs):
            lane, url = futs[fut]
            report[lane]["attempted"] += 1
            res = fut.result()
            results.append(res)
            if res.get("ok"):
                report[lane]["ok"] += 1
            elif res.get("error"):
                report[lane]["errors"].append(f"{url}: {res['error']}"[:200])

    # Parser/brand agents run on the homepage HTML crawl4ai captured.
    home = next((r for r in results if r.get("lane") == "crawl4ai"
                 and r.get("ok") and r.get("html")), None)
    findings: list[dict] = []
    if home:
        html_path = workdir / "home.html"
        html_path.write_text(home["html"])
        with ThreadPoolExecutor(max_workers=2) as pool:
            futs = {pool.submit(_spawn, lane, start_url, str(html_path)): lane
                    for lane in ("trafilatura", "openbrand", "social")}
            for fut in as_completed(futs):
                lane = futs[fut]
                report[lane]["attempted"] += 1
                res = fut.result()
                results.append(res)
                if res.get("ok"):
                    report[lane]["ok"] += 1
                elif res.get("error"):
                    report[lane]["errors"].append(res["error"][:200])
                for f in res.get("findings") or []:
                    f["lane"] = lane
                    findings.append(f)
                    report[lane]["findings"] += 1

    # Dedupe pages by content; first lane wins, others credited as corroborating.
    pages_by_key: dict[str, dict] = {}
    order = {"crawl4ai": 0, "trafilatura": 1, "playwright": 2, "scrapy": 3,
             "docling": 4, "paddleocr": 5, "tesseract": 6}
    for res in sorted((r for r in results if r.get("ok") and r.get("text")),
                      key=lambda r: order.get(r["lane"], 9)):
        text = res["text"].strip()
        if len(text) < 40:
            continue
        key = _text_key(text)
        if key in pages_by_key:
            pages_by_key[key]["lanes"].append(res["lane"])
            continue
        pages_by_key[key] = {"url": res["url"], "text": text[:12000],
                             "lane": res["lane"], "lanes": [res["lane"]]}
        report[res["lane"]]["pages"] += 1
    pages = list(pages_by_key.values())[:max_pages]
    # Claims evidence layer: beneath CARD fields, never merged into them.
    claims_res = next((r for r in results if r.get("lane") == "rich-claims"
                       and r.get("ok")), None)
    claims = list((claims_res or {}).get("claims") or [])
    # Enhancement lanes append to the same claims evidence layer.
    scorecard = None
    for lane in ("reviews", "social", "pomelli"):
        res = next((r for r in results if r.get("lane") == lane
                    and r.get("ok")), None)
        if res:
            lane_claims = res.get("claims") or []
            claims += lane_claims
            report[lane]["findings"] = len(lane_claims)
            if lane == "reviews":
                scorecard = res.get("scorecard")
    claims_summary = (claims_res or {}).get("summary") or {}
    if claims_res:
        report["rich-claims"]["findings"] = len(claims_res.get("claims") or [])
        report["rich-claims"]["pages"] = (claims_res.get("crawl") or {}).get(
            "pages_crawled", 0)
    for rep in report.values():
        rep["errors"] = rep["errors"][:3]
    return {"pages": pages, "findings": findings, "claims": claims,
            "claims_summary": claims_summary,
            "claims_meta": {k: (claims_res or {}).get(k) for k in
                            ("conflicts", "nulls", "owner_questions",
                             "crawl", "raw_claims", "deduped")},
            "scorecard": scorecard, "lane_report": report}


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--lane", required=True)
    r.add_argument("--url", required=True)
    r.add_argument("--html-file", default="")
    sub.add_parser("profiles")
    args = ap.parse_args()
    if args.cmd == "profiles":
        print(json.dumps(PROFILES, indent=2))
        return 0
    return _emit(run_lane(args.lane, args.url, args.html_file))


if __name__ == "__main__":
    raise SystemExit(main())
