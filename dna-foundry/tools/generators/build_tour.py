#!/usr/bin/env python3
"""Google 3D walkthrough per company, CARD-grounded, key-ready.
No key in repo/pages: browser key injected at deploy via env MAPS_BROWSER_KEY
(referrer-restricted). Without it: honest fallback (hero imagery, chapters,
directions link, reviews pending Place ID). Place ID/coords/reviews cached in
tour.json, filled server-side at claim (Places/Geocoding server key, never browser).
Billing caps: see TOUR-README.md. Null stays null; no invented ratings/coords.
"""
import json, os, html, glob, urllib.parse, re
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path.home()/'workspace/nostlink-templates'))
from tenant_identity import tenant_npub, caller_url, phone_url, mesh_url, agent as tenant_agent, demo_agents, palette_vars, palette_css_vars

ROOT = os.path.dirname(os.path.abspath(__file__))
KEY = os.environ.get("MAPS_BROWSER_KEY", "")  # deploy-time only, never commit

TEMPLATE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>__NAME__ — Walkthrough · NostLink</title>
<style>
:root{__PALETTE_VARS__} /* tenant CARD palette; null = neutral grayscale */
*{box-sizing:border-box}body{margin:0;font-family:Inter,system-ui,sans-serif;background:var(--ink);color:var(--paper)}
header{display:flex;justify-content:space-between;align-items:center;padding:14px 18px;gap:12px;flex-wrap:wrap}
header b{font-size:18px}nav a{color:var(--paper);margin-left:14px;text-decoration:none;opacity:.9}
#stage{position:relative;height:62dvh;min-height:340px;background:var(--desk)}
#stage img.hero{width:100%;height:100%;object-fit:cover;display:block}
gmp-map-3d{width:100%;height:100%;display:block}
.badge{position:absolute;left:14px;bottom:14px;background:color-mix(in srgb,var(--ink) 88%,transparent);padding:8px 12px;border-radius:999px;font-size:13px}
main{max-width:920px;margin:auto;padding:20px 18px 48px}
.chapters{display:grid;gap:12px}.chapter{background:color-mix(in srgb,var(--paper) 7%,transparent);border:1px solid color-mix(in srgb,var(--paper) 16%,transparent);border-radius:16px;padding:16px;text-align:left;color:inherit;width:100%;cursor:pointer}
.chapter[aria-current=true]{border-color:var(--amber)}
a.btn{display:inline-block;background:var(--coral);color:#fff;padding:11px 18px;border-radius:999px;text-decoration:none;font-weight:700;margin:6px 8px 6px 0}
a.ghost{background:transparent;border:1px solid var(--paper);color:var(--paper)}
.muted{opacity:.75}.stars{color:var(--amber);letter-spacing:2px}
@media(max-width:640px){#stage{height:52dvh}}
</style></head><body>
<header><b>__NAME__</b><nav>
<a href="./">Overview</a><a href="book.html">DNA Book</a><a href="__CALLER__">Ask a question</a>
<a href="__PHONE__">Call</a><a href="__MESH__">Message</a><a href="https://directory.nostlink.duckdns.org/">Directory</a>
</nav></header>
<section id="stage" aria-label="3D walkthrough">
__STAGE__
<div class="badge" id="modeBadge">__MODE__</div></section>
<main>
<p class="muted">__CATEGORY__ · __ADDRESS__</p>
<p>__DESCRIPTION__</p>
<div>
<a class="btn" href="__DIRECTIONS__" target="_blank" rel="noopener">Directions</a>
<a class="btn ghost" href="__CALLER__">Talk to the agent</a>
__PHONE_BTN__
</div>
<h2>Walkthrough chapters</h2>
<div class="chapters" id="chapters"></div>
<h2>Reviews</h2>
<div id="reviews">__REVIEWS__</div>
<p class="muted">Demo / unclaimed — not owner-confirmed. Map data © Google when loaded.__PALETTE_NOTE__</p>
</main>
<script>
const TOUR=__TOUR_JSON__;
const chaptersEl=document.getElementById('chapters');
TOUR.chapters.forEach((c,i)=>{
  const b=document.createElement('button');b.className='chapter';
  const t=document.createElement('b');t.textContent=(i+1)+'. '+c.title;
  const d=document.createElement('span');d.className='muted';d.textContent=c.text;
  b.append(t,document.createElement('br'),d);
  b.onclick=()=>{document.querySelectorAll('.chapter').forEach(x=>x.removeAttribute('aria-current'));
    b.setAttribute('aria-current','true');flyTo(c);speak(c.title+'. '+c.text);};
  chaptersEl.appendChild(b);
});
function speak(t){try{const u=new SpeechSynthesisUtterance(t);u.lang='en-US';speechSynthesis.cancel();speechSynthesis.speak(u);}catch(e){}}
let map3d=null;
function flyTo(c){
  if(!map3d||!TOUR.coords)return;
  try{map3d.flyCameraTo({endCamera:{center:{lat:TOUR.coords.lat,lng:TOUR.coords.lng,altitude:60},
    range:c.range||420,tilt:52,heading:c.heading||0},durationMillis:2600});}catch(e){}
}
async function init3d(){
  if(!TOUR.mapsKey||!TOUR.coords)return; // fallback already rendered
  const s=document.createElement('script');
  s.src='https://maps.googleapis.com/maps/api/js?key='+encodeURIComponent(TOUR.mapsKey)+'&v=beta&libraries=maps3d,marker&loading=async';
  s.onerror=()=>{document.getElementById('modeBadge').textContent='Map unavailable — photo tour';};
  s.onload=async()=>{
    try{
      await google.maps.importLibrary('maps3d');
      const el=document.createElement('gmp-map-3d');
      el.setAttribute('mode','hybrid');el.setAttribute('gesture-handling','greedy');
      el.center={lat:TOUR.coords.lat,lng:TOUR.coords.lng,altitude:60};
      el.range=450;el.tilt=52;el.heading=315;
      const stage=document.getElementById('stage');
      stage.querySelector('img.hero')?.remove();stage.prepend(el);map3d=el;
      const {Marker3DInteractiveElement}=await google.maps.importLibrary('maps3d');
      const m=new Marker3DInteractiveElement({position:{lat:TOUR.coords.lat,lng:TOUR.coords.lng,altitude:30},
        altitudeMode:'RELATIVE_TO_MESH',extruded:true,label:TOUR.name});
      el.appendChild(m);
      document.getElementById('modeBadge').textContent='3D walkthrough';
      // orbit once
      setTimeout(()=>{try{el.flyCameraAround({camera:{center:{lat:TOUR.coords.lat,lng:TOUR.coords.lng,altitude:60},
        range:450,tilt:52},durationMillis:24000,rounds:1});}catch(e){}},1200);
    }catch(e){document.getElementById('modeBadge').textContent='3D unavailable — photo tour';}
  };
  document.head.appendChild(s);
}
init3d();
</script></body></html>
"""

def chapters(card):
    ident, offers = card.get("identity", {}), card.get("offerings", [])
    ch = [{"title": "Arrival", "text": ident.get("address") or "Location to be confirmed by the owner.",
           "heading": 315, "range": 450}]
    if ident.get("description"):
        ch.append({"title": "The place", "text": ident["description"][:280], "heading": 45, "range": 380})
    for i, o in enumerate([o for o in offers if o.get("name") and not re.search(r"%|\$|fee", o["name"], re.I)][:4]):
        if o.get("name"):
            ch.append({"title": "Experience" if i == 0 else f"More to explore {i}",
                       "text": o["name"][:280], "heading": (90 + i * 70) % 360, "range": 340})
    ch.append({"title": "Talk to us", "text": "Ask the agent a question, call, or message — doors above.",
               "heading": 180, "range": 500})
    return ch

def build(slug_dir):
    card = json.load(open(os.path.join(slug_dir, "card.json")))
    slug = os.path.basename(slug_dir)
    ident = card.get("identity", {})
    name = ident.get("name") or slug
    address = ident.get("address")
    # cached place data: preserved across rebuilds, filled server-side at claim
    cache_path = os.path.join(slug_dir, "tour.json")
    cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
    tour = {
        "slug": slug, "name": name,
        "place_id": cache.get("place_id"),          # null until owner-confirmed match
        "coords": cache.get("coords"),              # {lat,lng} from server geocode cache
        "reviews": cache.get("reviews"),            # {rating,count,url,fetched_at} cached, tier refresh
        "chapters": chapters(card),
        "mapsKey": KEY or None,
    }
    imgs = sorted(glob.glob(os.path.join(slug_dir, "img", "*.jpg")))
    stage = (f'<img class="hero" src="img/{os.path.basename(imgs[0])}" alt="{html.escape(name)}">'
             if imgs else '<div style="height:100%;display:grid;place-items:center" class="muted">Imagery pending</div>')
    mode = "3D walkthrough" if (KEY and tour["coords"]) else "Photo tour — 3D activates at claim"
    rev = tour["reviews"]
    if rev and rev.get("rating") is not None:
        reviews = (f'<p><span class="stars">{"★" * round(rev["rating"])}</span> '
                   f'{rev["rating"]} · {rev.get("count","")} reviews on Google</p>'
                   f'<a class="btn ghost" href="{html.escape(rev.get("url","#"))}" target="_blank" rel="noopener">Read on Google</a>')
    else:
        reviews = '<p class="muted">Google reviews connect when the owner claims this listing and confirms its Place ID. Nothing is shown until then.</p>'
    q = urllib.parse.quote(f"{name} {address or ''}".strip())
    phone = ident.get("phone")
    tel = re.sub(r"[^+0-9]", "", phone or "").replace("++", "+")
    if tel and not tel.startswith("+") and len(re.sub(r"\D","",tel)) == 10:
        tel = "+1" + tel
    if tel.startswith("+") and len(re.sub(r"\D","",tel)) == 10:
        tel = "+1" + tel[1:]
    pvars = palette_vars(slug)
    if pvars["pending"]:
        print("FLAG palette pending (null in CARD, neutral grayscale):", slug)
    page = (TEMPLATE
        .replace("__PALETTE_VARS__", palette_css_vars(slug))
        .replace("__PALETTE_NOTE__", " Palette pending — neutral presentation." if pvars["pending"] else "")
        .replace("__CALLER__", f"https://caller.nostlink.duckdns.org/?npub={tenant_npub(slug)}&company={slug}&name={urllib.parse.quote(name)}&auto=1")
        .replace("__PHONE__", f"https://phone.nostlink.duckdns.org/?company={slug}&npub={tenant_npub(slug)}")
        .replace("__MESH__", f"https://mesh.nostlink.duckdns.org/?company={slug}&npub={tenant_npub(slug)}")
        .replace("__NAME__", html.escape(name))
        .replace("__CATEGORY__", html.escape(ident.get("category") or ""))
        .replace("__ADDRESS__", html.escape(address or "Address pending owner confirmation"))
        .replace("__DESCRIPTION__", html.escape((ident.get("description") or "")[:400]))
        .replace("__STAGE__", stage).replace("__MODE__", mode)
        .replace("__DIRECTIONS__", f"https://www.google.com/maps/search/?api=1&query={q}")
        .replace("__PHONE_BTN__", f'<a class="btn ghost" href="tel:{html.escape(tel)}">Call {html.escape(phone)}</a>' if phone else "")
        .replace("__REVIEWS__", reviews)
        .replace("__TOUR_JSON__", json.dumps(tour).replace("</", "<\\/")))
    open(os.path.join(slug_dir, "tour.html"), "w").write(page)
    # cache file without the key
    json.dump({k: tour[k] for k in ("slug", "name", "place_id", "coords", "reviews", "chapters")},
              open(cache_path, "w"), indent=1)
    return slug, bool(imgs), tour["place_id"], tour["coords"]

if __name__ == "__main__":
    # Registry roster (excl. platform tenant), alphabetical as before;
    # tenants without an extraction dir yet are skipped, not crashed on.
    for slug in sorted(demo_agents()):
        d = os.path.join(ROOT, "out", slug)
        if os.path.isdir(d):
            print(build(d))
        else:
            print("skip (no extraction yet):", slug)
