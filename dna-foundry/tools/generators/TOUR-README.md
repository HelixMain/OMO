# Google 3D Walkthrough — NostLink template (2026-12-30)

Source pattern: cryptonomicsed-byte/Maps `Realtor3DTour` (read-only reference; no code copied —
repo has no license and failed execution-risk check, so template is original).
Concepts kept: photorealistic `gmp-map-3d` hybrid, flyCameraTo chapters, orbit, 3D marker,
2D/photo fallback, review summary card, voice narration (browser speechSynthesis, no vendor name public).

## Build / pipeline
`python3 build_tour.py` → `out/<slug>/tour.html` + `tour.json` for all 12 demo companies.
Chapters/address/offers/phone come from each company's `card.json` (CARD-grounded, null stays null).
Deploy: `demo/<slug>/tour.html` beside main/book/caller/phone/mesh. Add "3D Tour" door at claim/$299+.

## Key handling (no exposure)
- Browser key: referrer-restricted to `*.nostlink.duckdns.org`, Maps JavaScript API only.
  Injected at build/deploy via env `MAPS_BROWSER_KEY`; never committed, never in tour.json.
- Server key (Places/Geocoding): server-only env on Contabo, IP-restricted. Never in page.
- Current state 2026-12-30: NO Maps key found in env/workspace → pages ship key-ready with
  honest photo-tour fallback. Blocker: owner creates Google Cloud project key + billing cap.

## Place ID + reviews cache design
`tour.json`: `place_id`, `coords {lat,lng}`, `reviews {rating,count,url,fetched_at}` — all null now.
At claim: owner confirms Place ID match (name+address) → server geocodes once, caches coords →
Places Details (rating, userRatingCount, googleMapsUri) cached; refresh by tier
($299 monthly / $500 weekly / $1,500 daily, same cadence as scrape). Page/agent read cache only,
never live-query per visitor. Attribution "© Google", link out to Google; never invent/filter reviews.
Review-reply drafting + request QR = $299+ feature, human-approved.

## Billing caps (set before key goes live)
- Google Cloud budget alert at $10/$25/$50; hard quota caps per API per day
  (Maps JS loads, Places Details, Geocoding) sized to tier count.
- Cache-first design above keeps per-visitor cost at Maps JS load only; 3D tiles load on tour open.
- Kill switch: unset `MAPS_BROWSER_KEY` + rebuild → photo fallback, zero map spend.

## Fallback ladder
3D (key+coords) → photo hero + chapters + narration → directions link (keyless Google Maps search).
No key / no coords / 3D error / reduced WebGL → fallback renders, badge says so honestly.
