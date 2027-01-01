#!/usr/bin/env python3
"""Enhancement claim lanes past the original atomizer (owner 2027-01-01).

Three lanes feed the SAME claims evidence layer beneath CARD fields:
  reviews  — per-source rating/count claims + scorecard + drift, from
             existing on-box scorecard data only. No Google Maps API key,
             no Maps scraping, no new signups/spending. Null stays null:
             checked-but-unrated sources emit a null claim, never a rating.
  social   — public signals only: social profile links the business itself
             publishes on its own site. No cookie auth, no login walls.
             Agent-Reach evaluated separately (see lane_agents profile):
             MIT/$0 but social channels need cookie auth (ToS risk) and
             its installer pulls system deps + a browser; registered
             blocked with that exact reason, never spawned.
  pomelli  — owner-supplied export file -> inferred claims (conf<=0.69,
             always confirm/private) via pomelli_import findings.

All claims source-tagged, confidence-gated (<0.70 or inferred =
confirm/private, never public), fail-closed: missing input contributes
nothing and reports why. Claims never merge into schema fields and never
overwrite owner-confirmed values.
"""
from __future__ import annotations

import json
import math
import os
import re
import statistics
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

VERSION = "enhancement-claims/1.0"
COMPANIES_ROOT = Path(os.environ.get("HELIX_COMPANIES_ROOT", "/opt/helixmain/companies"))
SOCIAL_HOSTS = {
    "facebook.com": "facebook", "instagram.com": "instagram",
    "x.com": "x", "twitter.com": "x", "youtube.com": "youtube",
    "tiktok.com": "tiktok", "linkedin.com": "linkedin",
    "threads.net": "threads", "pinterest.com": "pinterest",
}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _claim(lane, field, value, source_url, evidence, confidence,
           status="draft", source_kind="visible", source_rank=30):
    c = {"field": field, "value": value, "source_url": source_url or "",
         "fetched_at": _now(), "extractor": lane,
         "extractor_version": VERSION, "evidence": evidence[:300],
         "confidence": confidence, "status": status,
         "source_kind": source_kind, "source_rank": source_rank,
         "sources": [source_url] if source_url else [], "lane": lane}
    c["visibility"] = ("confirm" if confidence < 0.70 or status == "inferred"
                       else "public-eligible")
    return c


def _host(url: str) -> str:
    h = (urlparse(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def resolve_company(url: str, slug: str = "") -> Path | None:
    """Map seed URL -> existing company dir by CARD website host match."""
    if slug:
        p = COMPANIES_ROOT / slug
        return p if (p / "scorecard.json").exists() else None
    host = _host(url)
    if not host or not COMPANIES_ROOT.exists():
        return None
    for card in sorted(COMPANIES_ROOT.glob("*/card.json")):
        try:
            d = json.loads(card.read_text())
        except Exception:
            continue
        site = ((d.get("identity") or {}).get("website") or "")
        if site and _host(site) == host:
            return card.parent
    return None


def _grade(avg: float | None) -> str | None:
    if avg is None:
        return None
    for cut, g in ((4.5, "A"), (4.0, "B"), (3.5, "C"), (3.0, "D")):
        if avg >= cut:
            return g
    return "F"


def run_reviews(url: str, slug: str = "", scorecard_path: str = "") -> dict:
    """Reviews lane: existing scorecard data -> per-source claims."""
    if scorecard_path:
        path = Path(scorecard_path)
        company_dir = path.parent
    else:
        company_dir = resolve_company(url, slug)
        if company_dir is None:
            raise RuntimeError(
                "no existing scorecard for this company (no Maps/API lane; "
                "reviews data must exist on-box or be owner-supplied)")
        path = company_dir / "scorecard.json"
    data = json.loads(path.read_text())
    sources = data.get("sources") or []
    claims: list[dict] = []
    rated = []
    for s in sources:
        name = str(s.get("source") or "unknown")
        rating, count = s.get("rating"), s.get("count")
        surl = s.get("url") or ""
        note = str(s.get("note") or "")
        if rating is None:
            # Null stays null: checked, no sourced rating. Never invent.
            claims.append(_claim(
                "reviews", "reviews.source_checked_null",
                {"source": name, "rating": None, "count": count,
                 "signal": s.get("signal")},
                surl, f"{name}: checked {data.get('fetched_at')}, no sourced rating",
                0.75, source_kind="visible", source_rank=20))
            continue
        owner_reported = "owner-site reported" in note or "aggregator" in note
        mirror = bool(s.get("mirror"))
        conf = 0.60 if mirror else 0.65 if owner_reported else 0.80
        claims.append(_claim(
            "reviews", "reviews.source_rating",
            {"source": name, "rating": rating, "count": count,
             "note": note or None, "mirror": mirror,
             "in_average": s.get("in_average", True)},
            surl, f"{name} {rating} ({count} reviews) {note}".strip(),
            conf, source_kind="visible", source_rank=25))
        if s.get("in_average", True) and not mirror:
            rated.append((name, float(rating), count))
    # Scorecard recomputed from claims input; stored values cross-checked.
    if rated:
        weights = [min(c, 2000) if isinstance(c, (int, float)) else 25
                   for _, _, c in rated]
        wavg = round(sum(r * w for (_, r, _), w in zip(rated, weights))
                     / sum(weights), 2)
        savg = round(statistics.mean(r for _, r, _ in rated), 2)
        ratings = [r for _, r, _ in rated]
        spread = round(max(ratings) - min(ratings), 2)
        stdev = round(statistics.pstdev(ratings), 2) if len(ratings) > 1 else 0.0
        hi = max(rated, key=lambda t: t[1]); lo = min(rated, key=lambda t: t[1])
    else:
        wavg = savg = spread = stdev = None
        hi = lo = None
    scorecard = {
        "company": data.get("company"), "slug": data.get("slug"),
        "fetched_at": data.get("fetched_at"),
        "sources_checked": len(sources),
        "sources_rated": sum(1 for s in sources if s.get("rating") is not None),
        "sources_in_average": len(rated),
        "coverage": f"{sum(1 for s in sources if s.get('rating') is not None)}/{len(sources)}",
        "weighted_average": wavg, "simple_average": savg,
        "overall_grade": _grade(wavg),
        "drift": {"spread": spread, "stdev": stdev,
                  "highest": hi[0] if hi else None,
                  "highest_rating": hi[1] if hi else None,
                  "lowest": lo[0] if lo else None,
                  "lowest_rating": lo[1] if lo else None},
        "stored_matches_recomputed": (
            data.get("weighted_average") == wavg
            and data.get("simple_average") == savg),
        "provenance": data.get("provenance"),
    }
    for field, value in (
            ("reviews.weighted_average", wavg),
            ("reviews.simple_average", savg),
            ("reviews.overall_grade", scorecard["overall_grade"]),
            ("reviews.coverage", scorecard["coverage"]),
            ("reviews.drift_spread", spread)):
        if value is not None:
            claims.append(_claim(
                "reviews", field, value, url,
                f"scorecard {scorecard['slug']} fetched {scorecard['fetched_at']}",
                0.80, source_kind="visible", source_rank=25))
    for kind in ("positive", "negative"):
        for theme in data.get(f"themes_{kind}") or []:
            claims.append(_claim(
                "reviews", f"reviews.theme_{kind}", theme, url,
                "review themes summary (inferred)", 0.60,
                status="inferred", source_kind="inferred", source_rank=5))
    # Drift vs CARD: compare scorecard average to any CARD aggregate rating.
    drift_vs_card = {"card_rating": None, "signal": "no CARD aggregate rating on file"}
    card_path = company_dir / "card.json"
    if card_path.exists() and wavg is not None:
        try:
            card = json.loads(card_path.read_text())
            proof = card.get("proof") or {}
            agg = proof.get("aggregate_rating") or card.get("aggregate_rating")
            val = agg.get("value") if isinstance(agg, dict) else agg
            if isinstance(val, (int, float)):
                drift_vs_card = {"card_rating": val,
                                 "scorecard_weighted_average": wavg,
                                 "delta": round(abs(float(val) - wavg), 2),
                                 "signal": "drift" if abs(float(val) - wavg) >= 0.3
                                 else "consistent"}
        except Exception:
            pass
    claims.append(_claim(
        "reviews", "reviews.drift_vs_card", drift_vs_card, url,
        "scorecard vs CARD aggregate rating", 0.75,
        source_kind="visible", source_rank=20))
    return {"lane": "reviews", "ok": True, "url": url, "claims": claims,
            "scorecard": scorecard, "drift_vs_card": drift_vs_card}


def run_social(url: str, html: str = "") -> dict:
    """Social lane: public profile links the business publishes itself."""
    claims, seen = [], set()
    for href in re.findall(r'href=["\']([^"\']+)["\']', html or ""):
        host = _host(href)
        platform = next((v for k, v in SOCIAL_HOSTS.items()
                         if host == k or host.endswith("." + k)), None)
        if not platform or href in seen:
            continue
        seen.add(href)
        claims.append(_claim(
            "social", "social.profile", {"platform": platform, "url": href},
            url, f"own-site link to {platform}", 0.85,
            source_kind="visible", source_rank=30))
    if not claims:
        raise RuntimeError("no public social profile links on own site")
    return {"lane": "social", "ok": True, "url": url, "claims": claims,
            "platforms": sorted({c["value"]["platform"] for c in claims})}


def run_pomelli(url: str, export_file: str) -> dict:
    """Pomelli lane: owner export -> inferred claims, always confirm."""
    from pomelli_import import import_pomelli_file
    imp = import_pomelli_file(export_file)
    claims = [_claim("pomelli", f"pomelli.{f.path}", f.value, url,
                     f"Pomelli export {imp.source_label} (inferred)",
                     min(f.confidence, 0.69), status="inferred",
                     source_kind="inferred", source_rank=5)
              for f in imp.findings]
    if not claims:
        raise RuntimeError("Pomelli export produced no mapped findings")
    return {"lane": "pomelli", "ok": True, "url": url, "claims": claims,
            "refused_keys": imp.refused_keys,
            "source_label": imp.source_label}
