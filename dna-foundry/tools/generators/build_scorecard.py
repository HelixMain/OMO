#!/usr/bin/env python3
"""Review scorecard v2: ALL niche sources, weighted average, drift, book section.

Data: reviews.json — per company, every applicable niche source checked,
provenance URL per row, honest null = checked, no sourced data found.
Ratings/counts/themes/links only; no review text reproduced.
Weighted average: weight = min(review count, 2000) so one huge aggregator
cannot swamp the score; rating with unknown count weights 25.
BBB letter/complaints and Reddit presence are drift signals, never averaged.
Jev: deterministic mock (live unfunded); confidence falls with spread.
Layers (2026-12-30 correction):
- PUBLIC book.html: full customer-facing DNA book, unchanged except the
  scorecard section is ONE page: overall grade + each rated source's grade.
  No drift, themes, nulls, or explanatory wording.
- PRIVATE client book: out/<slug>/private/client-book.html — full book copy
  with the in-depth scorecard (drift, signals, themes, every source checked,
  counts, provenance, method). Never deploy it into the public web root;
  it ships to /opt/helixmain/companies/<slug>/ only, with scorecard.json.
- Public card.json carries no proof.reviews; the private CARD cache does.
"""
import json, os, html, re, statistics, urllib.parse
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path.home()/'workspace/nostlink-templates'))
from tenant_identity import tenant_npub, caller_url, phone_url, mesh_url, agent as tenant_agent, demo_agents, palette_vars, palette_css_vars
ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(ROOT, "reviews.json")))
CAP = 2000

def grade(r):
    return "A" if r >= 4.5 else "B" if r >= 4.0 else "C" if r >= 3.5 else "D" if r >= 3.0 else "F"

def weight(s):
    c = s.get("count")
    return min(c, CAP) if c else 25

def jev_mock(rated, spread):
    if len(rated) < 2:
        return {"model": "decision-model mock (live unfunded)", "confidence": None, "verdict": "insufficient sources"}
    conf = round(max(0.3, 1 - spread / 2), 2)
    return {"model": "decision-model mock (live unfunded)", "confidence": conf,
            "verdict": "consistent" if spread < 0.5 else "drift — owner question" if conf < 0.7 else "moderate drift"}

def esc(x): return html.escape("" if x is None else str(x))

_ROSTER = demo_agents()  # registry roster, excl. platform tenant
for _s in DATA:
    if _s not in _ROSTER: print("skip (reviews for non-registry slug):", _s)
for _s in _ROSTER:
    if _s not in DATA: print("skip (no reviews data yet):", _s)
for slug, entry in DATA.items():
    if slug not in _ROSTER: continue
    card = json.load(open(f"{ROOT}/out/{slug}/card.json"))
    name = card["identity"]["name"]
    srcs = entry["sources"]
    rated_all = [s for s in srcs if s.get("rating") is not None]
    rated = [s for s in rated_all if s.get("in_average") is not False]
    checked = len(srcs)
    wavg = None
    if rated:
        tw = sum(weight(s) for s in rated)
        wavg = round(sum(s["rating"] * weight(s) for s in rated) / tw, 2)
    simple = round(statistics.mean([s["rating"] for s in rated]), 2) if rated else None
    drift = None
    if len(rated) >= 2:
        hi = max(rated, key=lambda s: s["rating"]); lo = min(rated, key=lambda s: s["rating"])
        spread = round(hi["rating"] - lo["rating"], 2)
        drift = {"spread": spread, "highest": hi["source"], "highest_rating": hi["rating"],
                 "lowest": lo["source"], "lowest_rating": lo["rating"],
                 "stdev": round(statistics.pstdev([s["rating"] for s in rated]), 2),
                 "focus": lo["source"] if spread >= 0.5 else None}
    signals = [s for s in srcs if s.get("rating") is None and (s.get("signal") or s.get("count"))]
    score = {"company": name, "slug": slug, "fetched_at": entry["fetched_at"],
             "niche": entry.get("niche"), "sources_checked": checked,
             "sources_rated": len(rated_all), "sources_in_average": len(rated), "coverage": f"{len(rated_all)}/{checked}",
             "sources": srcs, "weighted_average": wavg, "simple_average": simple,
             "weight_formula": f"weight=min(count,{CAP}); unknown count=25; BBB/Reddit excluded",
             "overall_grade": grade(wavg) if wavg else None, "drift": drift,
             "drift_signals": signals,
             "themes_positive": entry.get("themes_positive", []),
             "themes_negative": entry.get("themes_negative", []),
             "jev": jev_mock(rated, drift["spread"] if drift else 0),
             "provenance": "public web search 2026-12-30; ratings/counts/themes/links only; null=checked, no sourced data"}
    priv = f"{ROOT}/out/{slug}/private"
    os.makedirs(priv, exist_ok=True)
    json.dump(score, open(f"{priv}/scorecard.json", "w"), indent=1)
    for stale in (f"{ROOT}/out/{slug}/scorecard.json", f"{ROOT}/out/{slug}/scorecard.html"):
        if os.path.exists(stale):
            os.remove(stale)
    private_card = json.loads(json.dumps(card))
    private_card.setdefault("proof", {})["reviews"] = score
    json.dump(private_card, open(f"{priv}/card.json", "w"), indent=1)
    if isinstance(card.get("proof"), dict):
        card["proof"].pop("reviews", None)
        if not card["proof"]:
            card.pop("proof", None)
    json.dump(card, open(f"{ROOT}/out/{slug}/card.json", "w"), indent=1)

    def row(s):
        r = s.get("rating")
        g = grade(r) if r is not None else "—"
        label = s["source"] + (f" — {s['signal']}" if s.get("signal") else "")
        link = (f'<a href="{esc(s["url"])}" target=_blank rel=noopener>source</a>' if s.get("url") else "—")
        return (f"<tr><td>{esc(label)}</td><td class=g>{g}</td>"
                f"<td>{r if r is not None else 'no sourced data'}</td>"
                f"<td>{s.get('count') if s.get('count') is not None else '—'}</td><td>{link}</td></tr>")
    rows = "".join(row(s) for s in srcs)
    drift_html = (f"<p>Drift: {drift['spread']}★ spread — {esc(drift['highest'])} {drift['highest_rating']} "
                  f"vs {esc(drift['lowest'])} {drift['lowest_rating']} (σ {drift['stdev']})."
                  + (f" <b>Focus: {esc(drift['focus'])}.</b>" if drift["focus"] else " Consistent across sources.")
                  + "</p>") if drift else "<p>Not enough rated sources for drift.</p>"
    page = f"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=robots content=noindex>
<meta name=viewport content="width=device-width,initial-scale=1"><title>{esc(name)} — Review Scorecard · NostLink</title>
<style>:root{{{palette_css_vars(slug)}}}body{{margin:0;font-family:Inter,system-ui;background:var(--ink);color:var(--paper)}}main{{max-width:920px;margin:auto;padding:24px 18px 48px}}
table{{width:100%;border-collapse:collapse}}td,th{{padding:9px;border-bottom:1px solid color-mix(in srgb,var(--paper) 16%,transparent);text-align:left}}.g{{font-size:20px;color:var(--amber);font-weight:800}}
a{{color:var(--amber)}}.card{{background:color-mix(in srgb,var(--paper) 7%,transparent);border-radius:16px;padding:16px;margin:14px 0}}nav a{{margin-right:14px;color:var(--paper)}}
.mut{{opacity:.75;font-size:14px}}</style></head><body><main>
<nav><a href="../">Overview</a><a href="../book.html">Public DNA Book</a><a href="client-book.html">Client Book</a><a href="../tour.html">Walkthrough</a><a href="https://caller.nostlink.duckdns.org/?npub={tenant_npub(slug)}&company={slug}&name={urllib.parse.quote(name)}&auto=1">Ask a question</a><a href="https://directory.nostlink.duckdns.org/">Directory</a></nav>
<h1>{esc(name)} — Review Scorecard</h1>
<p>Private owner view{' · palette pending — neutral presentation' if palette_vars(slug)['pending'] else ''} · fetched {entry['fetched_at']} · {checked} niche sources checked, {len(rated_all)} with sourced ratings ({len(rated)} in average; mirrors/aggregator pools shown but excluded).
Ratings, counts, themes and links only — no review text copied. Missing = checked, no sourced data found.</p>
<div class=card><b>Overall: {score['overall_grade'] or '—'}{' (provisional — single averaged source)' if len(rated)<2 else ''} ({wavg or '—'}/5 weighted · {simple or '—'} simple average)</b>
{drift_html}
<p class=mut>Weight = review count capped at {CAP} per source, so one large aggregator can't swamp the score.
BBB grade/complaints and Reddit are drift signals, never averaged into stars.</p>
<p>Consistency check: {score['jev']['verdict']}{f" · confidence {score['jev']['confidence']}" if score['jev']['confidence'] else ''}</p></div>
<table><tr><th>Source</th><th>Grade</th><th>Rating /5</th><th>Reviews</th><th>Provenance</th></tr>{rows}</table>
<div class=card><h3>Praised</h3><ul>{''.join(f'<li>{esc(t)}</li>' for t in score['themes_positive']) or '<li>—</li>'}</ul>
<h3>Watch</h3><ul>{''.join(f'<li>{esc(t)}</li>' for t in score['themes_negative']) or '<li>—</li>'}</ul></div>
</main></body></html>"""
    open(f"{priv}/scorecard.html", "w").write(page)

    # ---- PUBLIC book: ONE scorecard page. Overall + source grades only. ----
    book_path = f"{ROOT}/out/{slug}/book.html"
    book = open(book_path).read()
    book = re.sub(r'<section data-name="Review scorecard[^"]*">.*?</section>\s*', '', book, flags=re.S)
    book = re.sub(r'<section data-name="Client scorecard[^"]*">.*?</section>\s*', '', book, flags=re.S)
    book = re.sub(r'<section data-name="Colour palette">.*?</section>\s*', '', book, flags=re.S)
    rated_sorted = sorted(rated_all, key=lambda s: (-(s.get("rating") or 0), s["source"]))
    def pub_row(s):
        label = esc(s["source"])
        if s.get("url"):
            label = f'<a class="interactive" href="{esc(s["url"])}" target="_blank" rel="noopener">{label}</a>'
        return (f'<div style="display:flex;justify-content:space-between;align-items:baseline;gap:calc(var(--u)*1.6);'
                f'border-bottom:1px solid rgba(20,18,16,.14);padding:calc(var(--u)*1.05) 0">'
                f'<span style="font-size:calc(var(--u)*1.38);color:color-mix(in srgb,var(--ink) 85%,var(--paper))">{label}</span>'
                f'<b style="font-family:Fraunces,serif;font-size:calc(var(--u)*1.7);color:var(--coral);white-space:nowrap">'
                f'{grade(s["rating"])} · {s["rating"]}</b></div>')
    pub = (f'<section data-name="Review scorecard"><div class="pg">'
           f'<div class="runhead"><span>{esc(name)} DNA</span><span>Brand Portfolio</span></div>'
           f'<div class="sec"><span class="no">SC</span><span class="lb">Review scorecard</span></div>'
           f'<div style="text-align:center;margin-top:calc(var(--u)*3)">'
           f'<div style="font-family:Fraunces,serif;font-size:calc(var(--u)*7);line-height:1;color:var(--ink)">{score["overall_grade"] or "—"}</div>'
           f'<div style="font-size:calc(var(--u)*1.5);color:color-mix(in srgb,var(--ink) 58%,var(--paper));margin-top:calc(var(--u)*.8)">{wavg or "—"} / 5</div></div>'
           f'<div style="margin-top:calc(var(--u)*3.2);display:grid;grid-template-columns:1fr 1fr;column-gap:calc(var(--u)*3.4)">'
           + "".join(pub_row(s) for s in rated_sorted) + '</div>'
           f'<p class="nullnote">{entry["fetched_at"]}</p>'
           f'</div></section>')
    # Palette page beside the scorecard: shows the tenant CARD palette
    # (or honest pending note) AND keeps the book page count even —
    # an odd count breaks the flipbook leaf pairing.
    pv = palette_vars(slug)
    if pv["palette"]:
        sw = "".join(
            f'<div class="sw2"><div class="chip" style="background:{c}"></div><p>{c}</p></div>'
            for c in pv["palette"])
        pal_body = f'<div class="swgrid">{sw}</div><p class="nullnote">Brand colours from the {esc(name)} CARD.</p>'
    else:
        pal_body = ('<p class="lede" style="margin-top:calc(var(--u)*1.6)">Palette pending — '
                    'brand colours not yet extracted; neutral presentation.</p>')
    pal_page = (f'<section data-name="Colour palette"><div class="pg">'
                f'<div class="runhead"><span>{esc(name)} DNA</span><span>Brand Portfolio</span></div>'
                f'<div class="sec"><span class="no">CP</span><span class="lb">Colour palette</span></div>'
                + pal_body + '</div></section>')
    anchor = '<section data-name="Visit">' if '<section data-name="Visit">' in book else '<section data-name="Back"'
    book = book.replace(anchor, pal_page + "\n" + pub + "\n" + anchor, 1)
    open(book_path, "w").write(book)

    # ---- PRIVATE client book: full book, in-depth scorecard pages. ----
    unrated = [s for s in srcs if s.get("rating") is None]
    def brow(s):
        r = s.get("rating")
        label = s["source"] + (f" — {s['signal']}" if s.get("signal") else "")
        if s.get("url"):
            label = f'<a class="interactive" href="{esc(s["url"])}" target="_blank" rel="noopener">{esc(label)}</a>'
        else:
            label = esc(label)
        val = f"{grade(r)} · {r}/5" + (f" · {s['count']:,} reviews" if s.get("count") else "") if r is not None else "no sourced data"
        return f'<div class="row"><span class="n">{esc(s["source"][:2].upper())}</span><p>{label}<br><b>{esc(val)}</b></p></div>'
    drift_line = (f"Drift {drift['spread']}★: {drift['highest']} {drift['highest_rating']} vs "
                  f"{drift['lowest']} {drift['lowest_rating']} (σ {drift['stdev']})."
                  + (f" Focus: {drift['focus']}." if drift["focus"] else " Consistent across sources.")) if drift else "Not enough rated sources for drift yet."
    sig_line = "; ".join(f"{s['source']}: {s['signal']}" for s in signals if s.get("signal"))
    themes = ""
    if score["themes_positive"]:
        themes += "<p><b>Praised:</b> " + esc("; ".join(score["themes_positive"])) + "</p>"
    if score["themes_negative"]:
        themes += "<p><b>Watch:</b> " + esc("; ".join(score["themes_negative"])) + "</p>"
    half = (len(rated_sorted) + 1) // 2
    first, rest = rated_sorted[:half], rated_sorted[half:]
    sec1 = (f'<section data-name="Client scorecard"><div class="pg">'
            f'<div class="runhead"><span>{esc(name)} DNA</span><span>Client Book — Private</span></div>'
            f'<div class="sec"><span class="no">SC</span><span class="lb">Review scorecard — in depth</span></div>'
            f'<p class="lede" style="margin-top:calc(var(--u)*1.6)">Overall {score["overall_grade"] or "—"}{" (provisional)" if len(rated)<2 else ""} — '
            f'{wavg or "—"}/5 weighted · {simple or "—"} simple, across {len(rated)} averaged of {checked} niche sources checked.</p>'
            f'<p style="margin-top:calc(var(--u)*1.2)">{esc(drift_line)}</p>'
            + (f'<p style="margin-top:calc(var(--u)*1)"><b>Drift signals:</b> {esc(sig_line)}</p>' if sig_line else "")
            + themes
            + f'<div class="rows">{"".join(brow(s) for s in first)}</div>'
            f'<p class="nullnote">Weighted by review count (capped per source). Fetched {entry["fetched_at"]}.</p>'
            f'</div></section>')
    tail = rest + unrated
    sec_rest = ""
    for i in range(0, len(tail), 8):
        chunk = tail[i:i+8]
        sec_rest += (f'<section data-name="Client scorecard {i//8+2}"><div class="pg">'
            f'<div class="runhead"><span>{esc(name)} DNA</span><span>Client Book — Private</span></div>'
            f'<div class="sec"><span class="no">SC</span><span class="lb">Scorecard — drift &amp; sources</span></div>'
            f'<div class="rows">{"".join(brow(s) for s in chunk)}</div>'
            + (f'<p class="nullnote">Ratings, counts, themes and source links only. '
               f'No sourced data = checked, nothing found — never invented. '
               f'Consistency check: {esc(score["jev"]["verdict"])}.</p>' if i + 8 >= len(tail) else '')
            + '</div></section>')
    client = book.replace(pub, sec1 + "\n" + sec_rest, 1)
    client = client.replace("<title>", "<title>Client Book (Private) — ", 1) if "<title>" in client else client
    if 'name="robots"' not in client and "</head>" in client:
        client = client.replace("</head>", '<meta name="robots" content="noindex,nofollow"></head>', 1)
    open(f"{priv}/client-book.html", "w").write(client)
    if palette_vars(slug)["pending"]:
        print("FLAG palette pending (null in CARD, neutral grayscale):", slug)
    print(slug, wavg, score["overall_grade"], f"public-rated={len(rated_sorted)}", f"{len(rated_all)}/{checked}", drift)
