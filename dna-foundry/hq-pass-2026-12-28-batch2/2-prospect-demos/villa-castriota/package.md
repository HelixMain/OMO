# Villa Castriota — internal prospect demo package

**Status: OWNER-APPROVAL-PENDING. Internal only. Not published. No outreach, no send, no spend.**

## Ranking citation

Current top-3 order comes from the Checklist 6.1 readiness matrix:
`/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/remote-prospect-completeness-matrix-2026-12-22.md`,
row "3 | Villa Castriota" under "Completeness matrix" (readiness order 3 of 6).
Confirmed as the single readiness order by
`/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/remote-prospect-shortlist-2026-12-22.md`.

## Source paths

- Card draft: `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/prospect-villa-castriota-card-draft.json` (INTERNAL_DRAFT / UNTRUSTED_DRAFT, Gate 1 HOLD)
- Built internal demo: `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/internal-demos/2026-12-27/villa-castriota.json` and `villa-castriota.html`
- Verified public evidence: `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/top-three-verification-2026-12-22.md` and `top-three-verification-provenance-2026-12-22.csv`
- Official doors: `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/top3-prospect-official-doors-CORRECTED-2026-12-27.md` (section 2)
- Tier proposal context: `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch2/1-tier-matrix-redo.md` (proposal only)

## Branding

NostLink mark and lockups copied into `logos/` from
`/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28/C-publish-prep/logos/` (originals untouched).
Use `logo-paper.svg` on light backgrounds, `logo-ink-header.svg` on ink, `mark-only.svg` for avatars, `favicon-tile.svg` for browser icons.
Palette: ink `#0B2E35`, coral `#FF5A3C` (stroke only), text-safe coral `#C9341B`, amber `#FFC24B`, paper `#F7F3EA`, teal `#0E6B7A` reserved.
No HelixMain or OMO customer-facing brand appears in this package.

## Fixed copy (demo-facing, verified facts only)

**One-line description (verified public facts):**
Villa Castriota is a family-run boutique hotel in Krujë, Albania, near the castle and Old Bazaar, with 12 rooms, a restaurant, and a patisserie.

**Welcome / chat greeting (fixed copy):**
> Welcome to Villa Castriota. We are a family-run boutique hotel in Krujë, Albania, steps from the castle and Old Bazaar, with 12 rooms, a restaurant, and a patisserie. Booking is by request — our team checks availability and confirms within 24 hours. How can we help with your stay?

**Service summary (fixed copy):**
> We offer rooms, a gourmet restaurant, a patisserie, cultural activities, airport transfer, and laundry. Our site is available in English, German, Italian, and Albanian. Bookings are requests confirmed by our team within 24 hours.

**Claims discipline:** the room-count conflict is real and unresolved — the official site says 12 rooms while an Airbnb listing describes 6 bedrooms / 11 beds. Copy uses only the official-site figure (12 rooms) and the conflict stays in the gap list; it must not be silently reconciled. Google Hotels 5.0 / 173 reviews is a source claim, labelled and dated if used. The official Instagram profile URL is unverified — handle evidence exists but the profile was not confirmed, so no Instagram link goes into customer-facing copy.

## Tier fit: Lean — $299/mo

**Reason:** Villa Castriota is the lightest operation of the three on verified facts: booking is request-only (no live-rate engine), the public content surface is rooms + restaurant + patisserie, and there is no verified phone channel — enquiries arrive by email/web. Under the proposed tier quantities in `1-tier-matrix-redo.md`, Lean fits: 1 channel (email intake or web chat), 4 posts/mo, next-business-day first reply, 6 managed hours. Assistant ($500) would fit too if the owner wants the second channel or faster replies — that is an owner decision, noted below, not assumed. Full ($1,500) clearly over-covers this property. Only the $299/mo price is LOCKED on the card.

## Internal-only demo script (~15 minutes)

Audience: owner + internal team only.

1. **Open (1 min):** show `logos/logo-paper.svg`; state internal dry run for Villa Castriota, readiness rank 3 of 6, no outreach sent.
2. **Card walkthrough (3 min):** walk `prospect-villa-castriota-card-draft.json`: brand name, hospitality category, website (villacastriota.com), verified handle and email channel, and `contact.phone` = null (unverified — do not fill). Read `null_fields`.
3. **Fixed copy read (2 min):** read the greeting and service summary verbatim; confirm each sentence traces to verified evidence. State the 12-rooms vs Airbnb conflict out loud and confirm copy uses only the official figure.
4. **Demo concept (5 min):** describe the proposed Lean-tier managed instance: one enquiry channel (web chat or email intake) answering questions about rooms, restaurant, patisserie, activities, transfers, and the 24-hour request-confirmation flow; four posts/mo drafted from verified services; next-business-day replies. Flag that a multilingual greeting (EN/DE/IT) is feasible but extra-language ops consume hours — an owner decision. Label all quantities as proposals.
5. **Gaps and owner questions (3 min):** list owner-only gaps, especially the inventory conflict and unverified Instagram/phone.
6. **Close (1 min):** restate OWNER-APPROVAL-PENDING.

## Demo checklist

- [ ] Every copy sentence traces to `top-three-verification-2026-12-22.md` / provenance CSV or the official-door file.
- [ ] No emails or phone numbers printed here (they live only in source card drafts).
- [ ] `legal_business_name` and `contact.phone` stay null.
- [ ] Room count stated as 12 (official site) with the Airbnb conflict disclosed internally, never merged.
- [ ] Instagram shown as handle evidence only; no profile URL asserted.
- [ ] Tier stated as exactly one of $299 / $500 / $1,500; chosen: $299.
- [ ] Logo SVGs render in a browser.

## QA note

- **Links:** package cites absolute paths only. Prospect URLs verified 2026-12-22; the Booking.com path exists in two forms (`.de.html` suffix on the official site vs canonical without suffix) — keep both noted, do not pick silently.
- **Rendering:** Markdown plus standalone SVGs; `logo-paper.svg` needs a light background.
- **Spelling:** "Villa Castriota", "Krujë" (ë preserved), "Old Bazaar", "patisserie" follow the official site and card draft. "request-only" booking phrasing matches the 24-hour confirmation flow.

## Owner-only gaps (listed, not invented)

- Legal business name: null.
- Owner / decision-maker name and approved recipient: null.
- Phone: null (unverified / not provided in official door).
- Official Instagram profile URL: unverified — needs owner confirmation.
- Room-count conflict (official 12 rooms vs Airbnb 6 bedrooms / 11 beds): unresolved.
- Room rates, policies, office hours: null.
- Whether Lean's single channel and next-business-day replies are enough, or Assistant's two channels/4-hour replies are wanted: owner decision.
- Demo capability wording, our booking link, sender identity: null until Gate 1 confirmed.
- Tier deliverable quantities: proposal only, pending owner approval.
