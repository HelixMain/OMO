# Review Scorecard v2 (2026-12-30)
All niche sources checked per company (lodging 20, resort/timeshare 18, rental-mgmt 18-19, tours 15):
Google, TripAdvisor, Booking, Expedia, Hotels, Agoda, Airbnb, Vrbo, Kayak, Priceline, Travelocity,
Orbitz, Yelp, Facebook, Trustpilot, BBB, Reddit, Hostelworld, Trip.com, eDreams, Birdeye, RedWeek,
RCI/Interval, Reviews.io / Viator, GetYourGuide, Groupon, Klook, Tiqets, Peek, FareHarbor (tours).
`reviews.json` (provenance URL + note per row) -> `build_scorecard.py` -> scorecard.html|json,
CARD `proof.reviews`, and 2-page Review Scorecard section in each DNA book (before Visit).
Weighted average: weight=min(count,2000), unknown count=25. Mirror pools (Hotels/Travelocity/Vrbo
Expedia pool) and aggregator pools (Birdeye) shown but excluded from average to avoid double-counting.
BBB letter/complaints + Reddit = drift signals, never averaged. Drift = spread + stdev + focus source.
Ratings/counts/themes/links only, no review text. Null = checked, no sourced data, never invented.
Counts crawl-dependent; Google/Booking often aggregator-reported (noted per row) — verify before public quoting.
Jev deterministic mock (live unfunded). Refresh by tier: $299 monthly / $500 weekly / $1500 daily.

## Layers (2026-12-30 correction)
PUBLIC book.html = full customer-facing DNA book; its scorecard section is ONE
page only: overall grade + each rated source's grade/rating, date. No drift,
themes, nulls, or explanatory wording.
PRIVATE client book = out/<slug>/private/client-book.html (full book copy with
in-depth scorecard: drift, signals, themes, all sources checked, counts,
provenance, method) + private/scorecard.html|json + private/card.json
(proof.reviews). Deploy private files ONLY to /opt/helixmain/companies/<slug>/
(outside web root), never into nostlink-site/demo/. Public card.json has no
proof.reviews. Old public demo scorecard.html/json are removed/redirected.
