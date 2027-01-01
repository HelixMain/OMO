#!/usr/bin/env python3
"""Deep extraction CLI for the dashboard /extract route. Staging only.

Modes:
  full   URL -> ExtractionPipeline (registry LLM) -> staging JSON.
  fetch  URL -> discover+fetch(Crawl4AI rendered)+parse -> pages JSON.
         The API runs schema extraction via its aiGateway (working LLM
         route), then calls merge. Registry LLM key may be invalid; the
         grounded merge below is identical either way.
  merge  pages+extractions JSON -> grounded-or-dropped merge, confirm
         queue, public projection -> staging JSON. Null stays null.

Never lists/publishes/approves. Prints one JSON summary line.
Exit 0 = grounded identity.name; 2 = no grounded name; 1 = error.
"""
from __future__ import annotations
import argparse, json, os, sys, uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("CRAWL4AI_NO_CLOUD_NOTICE", "1")
from pipeline import (  # noqa: E402
    DocumentParsers, ExtractionPipeline, build_confirm_queue,
    discover_targets, fetcher_for_tenant, merge_candidates,
    project_public, utcnow, _set_path, EXTRACTOR_AGENT,
)

def _summary(result, path):
    card = result.get("card") or {}
    lanes = []
    for st in result.get("stages", []):
        lanes += st.get("lanes", [])
    name = ((card.get("identity") or {}).get("name") or "").strip()
    return {"ok": bool(name), "path": str(path), "card_id": card.get("id"),
            "name": name or None, "lanes": sorted(set(lanes)),
            "fields": len(result.get("fields") or {}),
            "ungrounded_dropped": len(result.get("ungrounded") or []),
            "confirm_queue": len(result.get("owner_confirm_queue") or []),
            "claims": len(result.get("claims") or []),
            "claims_summary": result.get("claims_summary") or {},
            "errors": (result.get("errors") or [])[:5]}

def _write(result, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    cid = (result.get("card") or {}).get("id") or "dna_unknown"
    path = out / (str(cid) + "_deep.json")
    path.write_text(json.dumps(result, indent=2, default=str))
    return path

def mode_fetch(args):
    # Scraper-agent swarm: discover targets, then each lane agent runs as
    # its own subprocess in parallel (lane_agents.run_swarm). Findings from
    # brand/parser agents ride along into the grounded merge.
    from lane_agents import run_swarm
    fetcher = fetcher_for_tenant(tenant=args.tenant)
    targets, derr = discover_targets(args.url, fetcher, None)
    errors = list(derr)
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    swarm = run_swarm(args.url, targets, workdir=out,
                      pomelli_file=args.pomelli_file,
                      company_slug=args.slug) if targets else {
        "pages": [], "findings": [], "claims": [], "claims_summary": {},
        "claims_meta": {}, "scorecard": None, "lane_report": {}}
    pages = swarm["pages"]
    path = out / "pages.json"
    path.write_text(json.dumps({"source_url": args.url, "pages": pages,
                                "findings": swarm["findings"],
                                "claims": swarm.get("claims", []),
                                "claims_summary": swarm.get("claims_summary", {}),
                                "claims_meta": swarm.get("claims_meta", {}),
                                "scorecard": swarm.get("scorecard"),
                                "lane_report": swarm["lane_report"],
                                "errors": errors}, indent=2))
    print(json.dumps({"ok": bool(pages), "path": str(path),
                      "pages": len(pages),
                      "claims": len(swarm.get("claims", [])),
                      "claims_summary": swarm.get("claims_summary", {}),
                      "lanes": sorted({p["lane"] for p in pages}),
                      "lane_report": swarm["lane_report"],
                      "errors": errors[:5]}))
    return 0 if pages else 2

def mode_merge(args):
    data = json.loads(Path(args.input).read_text())
    now = utcnow()
    raw = [(p["url"], p["text"], p["extraction"])
           for p in data.get("pages", []) if isinstance(p.get("extraction"), dict)]
    # Lane-agent findings (e.g. openbrand visual): source-tagged, grounded
    # against their own source_text by the same merge; inferred low
    # confidence lands in the owner-confirm queue, never public.
    for f in data.get("findings", []):
        if isinstance(f, dict) and f.get("path"):
            raw.append((f"{data.get('source_url','')}#{f.get('lane','lane')}",
                        f.get("source_text", ""),
                        {"fields": {f["path"]: {"value": f.get("value"),
                                                 "confidence": f.get("confidence", 0.5)}}}))
    fields, ungrounded = merge_candidates(raw, now=now)
    queue = build_confirm_queue(fields)
    card = {"id": "dna_" + uuid.uuid4().hex[:8], "organization_id": args.org,
            "version": 1, "status": "draft", "created_at": now,
            "field_provenance": {}}
    for path in sorted(fields):
        rec = fields[path]
        _set_path(card, path, rec["value"])
        card["field_provenance"][path] = {
            "sources": rec["sources"], "source": rec["source"],
            "confidence": rec["confidence"], "extracted_at": rec["extracted_at"],
            "last_verified": rec["last_verified"],
            "extractor_agent": EXTRACTOR_AGENT,
            "classification": rec["classification"],
            "grounded": rec["grounded"], "conflict": rec["conflict"]}
    claims = [c for c in data.get("claims", []) if isinstance(c, dict)]
    from collections import Counter as _Counter
    _by_lane = dict(_Counter(c.get("lane", "rich-claims") for c in claims))
    result = {"card": card, "fields": fields, "ungrounded": ungrounded,
              # Evidence layer beneath CARD fields: deterministic claims,
              # conf<0.70 confirm/private, never public, never field-merged.
              "claims": claims,
              "claims_summary": {**data.get("claims_summary", {}),
                                 "total": len(claims), "by_lane": _by_lane},
              "claims_meta": data.get("claims_meta", {}),
              "scorecard": data.get("scorecard"),
              "claims_confirm": [c for c in claims
                                 if float(c.get("confidence", 0)) < 0.70
                                 or c.get("status") == "inferred"],
              "owner_confirm_queue": queue,
              "public_view": project_public(fields),
              "stages": [{"stage": "fetch", "lanes": sorted({p.get("lane","?") for p in data.get("pages",[])})},
                         {"stage": "schema-extract", "pages": len(raw)},
                         {"stage": "classify", "fields": len(fields),
                          "ungrounded_dropped": len(ungrounded)},
                         {"stage": "rich-claims", "claims": len(claims)}],
              "errors": data.get("errors", []),
              "lane_report": data.get("lane_report", {}),
              "source_url": data.get("source_url")}
    path = _write(result, args.out)
    s = _summary(result, path); print(json.dumps(s))
    return 0 if s["ok"] else 2

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["full", "fetch", "merge"], default="full")
    ap.add_argument("--url", default="")
    ap.add_argument("--org", default="org_demo0001")
    ap.add_argument("--tenant", default=None)
    ap.add_argument("--pomelli-file", default="")
    ap.add_argument("--slug", default="")
    ap.add_argument("--input", default="")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    if args.mode == "fetch":
        return mode_fetch(args)
    if args.mode == "merge":
        return mode_merge(args)
    result = ExtractionPipeline(tenant=args.tenant).run(args.url, org_id=args.org)
    path = _write(result, args.out)
    s = _summary(result, path); print(json.dumps(s))
    return 0 if s["ok"] else 2

if __name__ == "__main__":
    raise SystemExit(main())
