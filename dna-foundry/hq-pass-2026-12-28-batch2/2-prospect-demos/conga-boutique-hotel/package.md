# Conga Boutique Hotel — internal prospect demo package

**Status: OWNER-APPROVAL-PENDING. Internal only. Not published. No outreach, no send, no spend.**

## Ranking citation

Current top-3 order comes from the Checklist 6.1 readiness matrix:
`/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/remote-prospect-completeness-matrix-2026-12-22.md`,
row "1 | Conga Boutique Hotel" under "Completeness matrix" (readiness order 1 of 6).
The shortlist file confirms this is the single readiness order to use:
`/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/remote-prospect-shortlist-2026-12-22.md`
("use the single readiness order in the linked Checklist 6.1 matrix: Conga → Sarinbuana → Villa → …").

## Source paths

- Card draft (system of record for this package): `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/prospect-conga-boutique-hotel-card-draft.json` (status INTERNAL_DRAFT / UNTRUSTED_DRAFT, Gate 1 HOLD)
- Built internal demo: `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/internal-demos/2026-12-27/conga.json` and `conga.html`
- Verified public evidence: `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/top-three-verification-2026-12-22.md` and `top-three-verification-provenance-2026-12-22.csv`
- Official doors: `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/top3-prospect-official-doors-CORRECTED-2026-12-27.md` (section 1)
- Tier proposal context: `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch2/1-tier-matrix-redo.md` (proposal only; locked prices from card PR-001..PR-003)

## Branding

NostLink mark and lockups are copied into `logos/` in this folder from
`/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28/C-publish-prep/logos/` (originals untouched).
Use `logo-paper.svg` on light backgrounds, `logo-ink-header.svg` on ink, `mark-only.svg` for avatars, `favicon-tile.svg` for browser icons.
Palette per publish-prep checklist: ink `#0B2E35`, coral `#FF5A3C` (raw coral only for the connecting stroke), text-safe coral `#C9341B`, amber `#FFC24B`, paper `#F7F3EA`, teal `#0E6B7A` reserved.
No HelixMain or OMO customer-facing brand appears in this package.

## Fixed copy (demo-facing, verified facts only)

**One-line description (verified public facts):**
Conga Boutique Hotel is an Afro-Caribbean-inspired boutique hotel with 17 rooms and suites in a jungle garden in Puerto Viejo de Talamanca, Costa Rica.

**Welcome / chat greeting (fixed copy):**
> Welcome to Conga Boutique Hotel. We are a 17-room boutique hotel in a jungle garden in Puerto Viejo de Talamanca, Costa Rica, with direct booking on our own site, breakfast, tours, massages, a pool, and a garden. Check-in is from 15:00 and check-out is by 11:00. How can we help with your stay?

**Service summary (fixed copy):**
> Book direct on our site and enjoy breakfast, tours, massages, our pool and garden, plus direct-booking perks such as a free water bottle, yoga mat, and bike. Late check-out is subject to availability.

**Claims discipline:** the ratings figures (Google 4.8/138, Booking.com 9.1/404, Expedia 9.6/77, Airbnb 4.88/145, dated Sep 2026) are source claims from the official site, not owner-confirmed card facts. They may appear in an internal demo only if labelled "as published on the hotel's site, Sep 2026"; they must not be presented as verified outcomes. The "Hotel Blue Conga" alias is a known mapping issue and stays out of customer-facing copy until resolved.

## Tier fit: Full — $1,500/mo

**Reason:** Conga is the heaviest operation of the three ranked prospects on verified facts alone: 17 rooms, a live-rate direct booking engine on its own site, a phone/WhatsApp + email + Instagram contact footprint, and review presence across four platforms. Under the proposed (not yet approved) tier quantities in `1-tier-matrix-redo.md`, that maps to Full: 4 channels, 2,000 voice minutes/mo cap, 40 posts/mo, and near-real business-hour first replies. Assistant ($500) would under-cover the channel count and content volume this property already runs; Lean ($299) would not fit a property with a live booking engine and multi-platform review load. Deliverable quantities remain OWNER-APPROVAL-PENDING proposals — only the $1,500/mo price itself is LOCKED on the card.

## Internal-only demo script (~15 minutes)

Audience: owner + internal team only. Nothing is sent to the prospect.

1. **Open (1 min):** show `logos/logo-paper.svg` lockup; state this is an internal dry run for Conga Boutique Hotel, ranked 1 of 6 in the readiness matrix, and that no outreach has happened.
2. **Card walkthrough (3 min):** walk the fields that exist in `prospect-conga-boutique-hotel-card-draft.json`: brand name, category, website, verified social handle, verified contact channels. Read `null_fields` aloud: legal name, description, pricing, offers, hours are all null and stay null.
3. **Fixed copy read (2 min):** read the welcome greeting and service summary above verbatim; confirm every sentence traces to a verified public source.
4. **Demo concept (5 min):** describe, without showing a live system, what a managed instance would do for this prospect under the proposed Full tier: answer booking and FAQ questions on the hotel's own site chat and email intake in the guest's language, post weekly-scale content drafted from the verified service list, and take voice enquiries on one number within the proposed minute cap. Label every quantity as proposal pending owner approval.
5. **Gaps and owner questions (3 min):** list the owner-only gaps below; confirm nothing was invented.
6. **Close (1 min):** restate OWNER-APPROVAL-PENDING; no send, publish, DNS, or spend without Justin's explicit word.

## Demo checklist (run before any owner review)

- [ ] All copy sentences trace to `top-three-verification-2026-12-22.md` / provenance CSV or the official-door file.
- [ ] No emails or phone numbers printed in this package (they live only in the source card drafts).
- [ ] `legal_business_name` remains null; not guessed from "Hotel Blue Conga" alias.
- [ ] Ratings labelled as source claims with their Sep 2026 date, never as results.
- [ ] Tier stated as exactly one of $299 / $500 / $1,500; chosen: $1,500.
- [ ] Demo script is internal-only; no prospect-facing send path exists.
- [ ] Logo files render (open each SVG in a browser).

## QA note

- **Links:** this package cites absolute repo/Library paths, not live URLs, so no outbound link can break the package. Prospect-facing URLs (congahotel.com etc.) were verified HTTP 200 on 2026-12-22 per the shortlist; re-verify before any external use.
- **Rendering:** package is Markdown plus four standalone SVGs; SVGs use only inline shapes/text and system fonts, no external assets. `logo-paper.svg` assumes a light background; do not place it on ink.
- **Spelling:** "Conga Boutique Hotel", "Puerto Viejo de Talamanca", "Costa Rica", "Talamanca" spellings follow the official site and card draft. "Afro-Caribbean" hyphenation matches the shortlist. "check-out"/"check-in" follow the source copy.

## Owner-only gaps (listed, not invented)

- Legal business name: null (needs owner/legal record).
- Owner / decision-maker name and approved recipient: null.
- Room-by-room prices, full cancellation/deposit rules, reception hours: null.
- Whether any additional official social profile should be included: open question on the official contact page.
- "Hotel Blue Conga" alias canonical handling: unresolved.
- Demo capability wording, our booking link, sender identity: null until Gate 1 card is confirmed.
- Tier deliverable quantities: proposal only, pending owner approval of `1-tier-matrix-redo.md`.
