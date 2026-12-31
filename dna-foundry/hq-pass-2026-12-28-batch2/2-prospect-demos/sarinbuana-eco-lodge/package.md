# Sarinbuana Eco Lodge — internal prospect demo package

**Status: OWNER-APPROVAL-PENDING. Internal only. Not published. No outreach, no send, no spend.**

## Ranking citation

Current top-3 order comes from the Checklist 6.1 readiness matrix:
`/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/remote-prospect-completeness-matrix-2026-12-22.md`,
row "2 | Sarinbuana Eco Lodge" under "Completeness matrix" (readiness order 2 of 6).
Confirmed as the single readiness order by
`/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/remote-prospect-shortlist-2026-12-22.md`.

## Source paths

- Card draft: `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/prospect-sarinbuana-eco-lodge-card-draft.json` (INTERNAL_DRAFT / UNTRUSTED_DRAFT, Gate 1 HOLD)
- Built internal demo: `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/internal-demos/2026-12-27/sarinbuana.json` and `sarinbuana.html`
- Verified public evidence: `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/top-three-verification-2026-12-22.md` and `top-three-verification-provenance-2026-12-22.csv`
- Official doors: `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/top3-prospect-official-doors-CORRECTED-2026-12-27.md` (section 3)
- Tier proposal context: `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch2/1-tier-matrix-redo.md` (proposal only)

## Branding

NostLink mark and lockups copied into `logos/` from
`/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28/C-publish-prep/logos/` (originals untouched).
Use `logo-paper.svg` on light backgrounds, `logo-ink-header.svg` on ink, `mark-only.svg` for avatars, `favicon-tile.svg` for browser icons.
Palette: ink `#0B2E35`, coral `#FF5A3C` (stroke only), text-safe coral `#C9341B`, amber `#FFC24B`, paper `#F7F3EA`, teal `#0E6B7A` reserved.
No HelixMain or OMO customer-facing brand appears in this package.

## Fixed copy (demo-facing, verified facts only)

**One-line description (verified public facts):**
Sarinbuana Eco Lodge is a nature retreat in Bali's central mountains near Tabanan, with eight private bungalows (six on-site, two off-site), rainforest walks, workshops, meals, and retreat packages.

**Welcome / chat greeting (fixed copy):**
> Welcome to Sarinbuana Eco Lodge. We are a nature retreat in Bali's central mountains, near rainforest trails, with eight private bungalows, guided rainforest walks, workshops, home-style meals, and retreat packages for nature lovers, hikers, birdwatchers, and guests looking for a quieter setting. How can we help plan your stay?

**Service summary (fixed copy):**
> Choose from six on-site bungalows or two off-site options, book direct through our reservation page, and ask us about rainforest walks, workshops, meals, and retreat packages. We are on Instagram and Facebook as @baliecolodge.

**Claims discipline:** review figures (TripAdvisor 4.7 / 455 via public discovery) are source claims, not owner-confirmed card facts; label and date them if used internally. The sustainability/permaculture angle is INFERRED from site copy and must not be stated as an independently verified credential. YouTube channel stays null — a video exists but no canonical official channel was verified.

## Tier fit: Assistant — $500/mo

**Reason:** Sarinbuana is a smaller property than Conga (eight bungalows plus off-site options vs 17 rooms and a live booking engine) but its offer mix — retreats, workshops, meals, walks — needs more than Lean's four posts and single channel to stay current. Under the proposed tier quantities in `1-tier-matrix-redo.md`, Assistant fits: 2 channels (web chat + email intake), 20 posts/mo, 4-business-hour first replies, and one capped voice number for booking enquiries. Full ($1,500) would over-cover a lodge this size; Lean ($299) risks under-serving a business whose enquiries are mostly pre-booking questions across web and messaging. Only the $500/mo price is LOCKED on the card; deliverable counts remain proposals.

## Internal-only demo script (~15 minutes)

Audience: owner + internal team only.

1. **Open (1 min):** show `logos/logo-paper.svg`; state this is an internal dry run for Sarinbuana Eco Lodge, readiness rank 2 of 6, no outreach sent.
2. **Card walkthrough (3 min):** walk `prospect-sarinbuana-eco-lodge-card-draft.json`: brand name, eco-lodge category, website (baliecolodge.com), verified Instagram/Facebook handle, verified contact channels. Read `null_fields`: legal name, description, pricing, offers, hours are null.
3. **Fixed copy read (2 min):** read the greeting and service summary verbatim; confirm each sentence traces to the verified-evidence file. Flag the sustainability claim as INFERRED, not verified.
4. **Demo concept (5 min):** describe the proposed Assistant-tier managed instance for this prospect: web chat + email intake answering questions about bungalows, off-site options, walks, workshops, meals, and retreat packages; weekday-scale content drafted only from the verified offer list; one voice number within the proposed minute cap. Label all quantities as proposals.
5. **Gaps and owner questions (3 min):** list owner-only gaps; confirm the offer-separation rule (lodge vs off-site vs retreat vs transport stay separate rows) is respected.
6. **Close (1 min):** restate OWNER-APPROVAL-PENDING.

## Demo checklist

- [ ] Every copy sentence traces to `top-three-verification-2026-12-22.md` / provenance CSV or the official-door file.
- [ ] No emails or phone numbers printed here (they live only in source card drafts).
- [ ] `legal_business_name` stays null.
- [ ] Sustainability/permaculture language labelled INFERRED or removed from customer-facing copy.
- [ ] Lodge, off-site, retreat, and transport offers kept as separate rows — never merged.
- [ ] Tier stated as exactly one of $299 / $500 / $1,500; chosen: $500.
- [ ] Logo SVGs render in a browser.

## QA note

- **Links:** package cites absolute paths only. Prospect URLs (baliecolodge.com, booking engine, Booking.com listing) verified 2026-12-22; re-verify before external use.
- **Rendering:** Markdown plus standalone SVGs; `logo-paper.svg` needs a light background.
- **Spelling:** "Sarinbuana Eco Lodge", "Tabanan", "Bali", "baliecolodge" follow the official site and card draft. "bungalows" two words per source copy. "eco lodge" unhyphenated as brand/category written.

## Owner-only gaps (listed, not invented)

- Legal business name: null.
- Owner / decision-maker name and approved recipient: null.
- Current room rates, policies, operating hours: null.
- Official YouTube channel: null (only a video found).
- Independent confirmation of sustainability claims: not established.
- Demo capability wording, our booking link, sender identity: null until Gate 1 confirmed.
- Tier deliverable quantities: proposal only, pending owner approval.
