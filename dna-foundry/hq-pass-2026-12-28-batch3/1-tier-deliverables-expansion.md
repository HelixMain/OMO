# NostLink tier deliverables expansion — batch 3 — internal draft only

**Status:** INTERNAL DRAFT. **OWNER-APPROVAL-PENDING.** Not an offer, not public, not approved.

**Date:** 2026-12-28 (work check 00:03 EST).

**Lane:** Written on the Grok seat already in this chat. No second provider job was started. Saved host turn limit is 4, but the live cap was still 2 concurrent turns at the last batch 2 note, and this draft does not restart anything to change that.

**What this file is:** A concrete monthly work menu for the three locked tiers. It builds on the batch 2 quantity skeleton. It does not replace that file, does not change locked prices, and does not edit the canonical card.

**What this file is not:** Not a redo of batch 2. Not an Elite offer. Not permission to publish, send, spend, sign anyone up, buy ads, touch DNS, or use VoiceBit. Card fields that are null stay null. Q-001 through Q-009 and B1 through B5 stay unanswered.

## Sources (do not overwrite)

- Batch 2 skeleton, left as-is: `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch2/1-tier-matrix-redo.md`
- Card (system of record for prices): `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/04-card/canonical-v4.json`
  - PR-001 Lean monthly 299, setup 750, autopay_monthly 284, status LOCKED
  - PR-002 Assistant monthly 500, setup 1000, autopay_monthly 475, status LOCKED
  - PR-003 Full monthly 1500, setup 1500, autopay_monthly 1425, status LOCKED
  - `pricing.public_use` = `not_approved`
  - `pricing.currency` = null, `pricing.taxes_and_fees` = null
  - `offers` included / eligibility / excluded stay null on the card
  - `hours[]` stays null on the card
- This draft does **not** adopt the 2026-12-27 Library breakdown (`NostLink-Tier-Matrix-Full-Breakdown-Proposed-2026-12-27.md`). That file puts voice on Lean, prints AutoPay as $284.05, and lists overage prices and margins. Those figures are not on the card and are not used here.

## Locked prices (copied, not changed)

| Tier | Monthly | Setup | AutoPay monthly (card) |
| --- | --- | --- | --- |
| Lean | $299 | $750 | $284 |
| Assistant | $500 | $1,000 | $475 |
| Full | $1,500 | $1,500 | $1,425 |

Also copied, not expanded: annual prepay waives setup; founding five get 50% off setup, grandfathered rate while continuously subscribed, 6-month initial term, then month to month, 30-day cancel notice, testimonial and case-study rights. Currency and tax stay null.

Elite is not in this table. The card does not list Elite. Elite is Custom — contact us. Price: null. This draft does not sell Elite and does not add Elite work.

## Rule for reading the two files together

Batch 2 set the caps. This file says what work fills those caps each month.

Caps that this draft does **not** change:

| Cap | Lean | Assistant | Full |
| --- | --- | --- | --- |
| Managed ops hours (human) | 6 h/mo | 12 h/mo | 36 h/mo |
| Guest-facing channels | 1 | 2 | 4 |
| Voice minutes (owner locked 2026-12-28) | 500 | 1,000 | 2,000 |
| Posts published | 4 | 20 | 40 |
| Revision packs | 2 | 6 | 16 |
| First reply (business days, English until the client asks otherwise) | 1 business day | 4 business hours | 1 business hour, plus a same-day escalation path |
| Client support paths | 1 (in-product agent thread) | 2 (agent thread + email ticket) | 3 (those two + priority queue) |
| Reporting | 1 monthly summary | 1 weekly ops note + 1 monthly summary | 2 weekly ops notes + 1 monthly summary + 1 live review (30 min) |
| Knowledge | 1 intake at start; 1 refresh/mo | 1 intake; 2 refreshes/mo | 1 intake; 4 refreshes/mo |
| Managed instance | 1 VPS + 1 OpenBot seat | same | same |

Unused hours, posts, ad packs, and agent replies do **not** roll into the next month. Same rule batch 2 already set for hours. Overage rate stays the token **TBD-owner**. No work above a cap without a written OK.

## Setup is not the monthly product

Setup is the one-time start. The monthly fee is the operating menu below. A month with no posts, no ad pack, and no agent coverage has not delivered the tier, even if setup finished earlier.

| One-time setup (proposal, inside the locked setup fee) | Lean $750 | Assistant $1,000 | Full $1,500 |
| --- | --- | --- | --- |
| Client instance + OpenBot seat | 1 | 1 | 1 |
| English intake from facts the client supplies | 1 pass | 1 pass | 1 pass |
| Connect channels the client **already** has | the 1 Lean channel | the 2 Assistant channels | the 4 Full channels |
| First ad pack drafted as files (not launched, no spend) | 1 pack | 1 pack | 1 pack |
| How many setup hours that takes | **TBD-owner** | **TBD-owner** | **TBD-owner** |

We do not open new ad, social, or phone accounts as part of this draft. No signups. If the client has no account on the chosen surface, the month's posts and ad pack are delivered as files, and the agent runs on the included seat thread until a channel exists.

## What one unit means

- **Post.** One published item on the tier's content surface: one English caption (about a short paragraph), one image the client already has or a simple still we lay out from their facts, and one link only if they already have a real URL. A QR code is not promised. QR destinations are still null. A fifth Lean post in a long month is not owed. The cap is the cap.
- **Ad pack (labor only).** Two still creatives, one primary text, one headline set, in the client's brand facts. This is the work of making the ad. **Ad spend is not included.** Batch 2 exclusion 7 stands: media spend, domain purchase, and third-party subscriptions are client-funded. We do not enter card details and we do not turn spend on.
- **Ad check.** About five minutes, once a week, only if the client already connected an ad account. Look, flag, pause a clear problem. Not a media-buyer retainer.
- **Agent reply.** One guest message answered by the included seat on an in-cap channel. A person reviews exceptions inside the hour cap. The seat does the repetitive replies. That is how Lean stays inside 6 hours.
- **Revision pack.** One bounded edit batch 2 already counted: copy, hours, or a fact on the card or the month's content. Not a new feature build.

## Where posts and ads go (so Lean does not silently gain a second channel)

Batch 2 gives Lean **one** guest-facing channel, owner-chosen: web chat **or** email intake.

Content surface rule (proposal):

- If the owner picks web chat or email as that one channel, the 4 posts and the ad pack publish on the **included client card page** (the instance they already pay for). That is not a second network.
- Ads that need Meta or Google are delivered as files on Lean unless the owner later allows one external surface. Turning that on would change the batch 2 "1 channel" cap. This draft does not do that.
- Assistant's two channels stay web chat **and** email intake. Its 20 posts go on **one** owner-chosen public surface (Google Business profile, Facebook Page, Instagram, or LinkedIn), which is a content surface, not a third support inbox.
- Full's four channels stay web chat, email, one booking or widget handoff, and one social DM inbox. Its 40 posts may split across **two** public surfaces. The social DM inbox counts as the fourth channel, not as an extra one.

## Proposed monthly operating menu

All quantities below are **OWNER-APPROVAL-PENDING**. Prices are locked. The work mix is not.

| Monthly work | Lean $299 | Assistant $500 | Full $1,500 |
| --- | --- | --- | --- |
| Published posts | **4**, one a week | **20**, weekdays, cap 20 even if the month has more weekdays | **40**, about two on a weekday, cap 40 |
| Post language | English | English | English, unless a requested extra language pack is already inside the hours |
| Ad packs (labor, no spend) | **1 pack / month** (2 stills) | **4 packs / month** (1 a week, 2 stills each) | **8 packs / month** (2 a week, 2 stills each) |
| Ad checks | **4 × ~5 min**, only if an ad account is already connected | **4 × ~5 min** on that one public surface | **8 × ~5 min** across the two public surfaces |
| Agent replies by the seat | **up to 60** on the 1 channel | **up to 250** across the 2 channels | **up to 800** across the 4 channels |
| Voice minutes (owner locked 2026-12-28) | **500** | **1,000** | **2,000** |
| Human exception review | inside the 6 hours | inside the 12 hours | inside the 36 hours |
| Revision packs | 2 | 6 | 16 |
| Knowledge refresh | 1 | 2 | 4 |
| Report the client receives | 1 written monthly summary | 4 weekly notes + 1 monthly summary | 8 ops notes + 1 monthly summary + one 30-minute live review |
| First reply target | next business day | within 4 business hours | within 1 business hour |

### Lean month, in plain order

This is the "not just setup" month at $299.

1. **Week 1.** Publish post 1. Build the month's only ad pack (2 stills + words) as files. Seat is on for the one channel. About 15 minutes of human review for odd replies.
2. **Week 2.** Publish post 2. Five-minute ad check only if an account is already connected. Seat stays on. Short human review.
3. **Week 3.** Publish post 3. Same ad check. Same seat. One revision pack if the client asked.
4. **Week 4.** Publish post 4. Close the ad pack (files updated, nothing bought). Second revision pack if asked. One knowledge refresh. One written monthly summary.

A guest who writes in after the 60th reply that month gets a next-business-day holding line. More replies need a written OK at the **TBD-owner** overage rate, or an upgrade toward Assistant. The seat does not run unlimited traffic inside $299. Per-reply model cost is **unknown (null)**, so the cap is a risk control, not a measured cost.

### Assistant month

Same Lean pattern, plus the second channel (email and web chat together), a post on weekdays up to 20, a fresh ad pack each week on one public surface, voice up to 1,000 minutes, and a weekly ops note. Human time stays inside 12 hours, which only works if a post is a short templated publish (about 12 minutes), not a researched article.

### Full month

Assistant pattern, plus the booking handoff and one social DM inbox, up to 40 posts across two public surfaces, two ad packs a week, voice up to 2,000 minutes, notes twice a week, and one 30-minute live review. The 36-hour cap has room left over. That room is for exceptions and the live review, not for a custom software build. Platform changes stay out of the package, as batch 2 already says.

## What stays out (all three tiers)

Copied from batch 2, restated so the new ads line cannot be misread:

1. Ad **spend**, boosted posts that cost money, domain purchase, DNS, and third-party subscriptions. Client-funded. Not in $299, $500, or $1,500.
2. New account signups. We connect what the client already has, or we hand over files.
3. Voice on Lean. Phone starts at Assistant. Cartesia is not a deliverable of this draft. The live line status stays whatever the card and launch notes already say. This file does not verify it.
4. A second Lean network. Files on the card page are not a second channel.
5. Unused time or unused posts rolling forward.
6. A 24/7 human desk. Overnight and weekend live cover stay **TBD-owner**.
7. Promised bookings, revenue, or review scores.
8. Custom software or new product features.
9. Legal, tax, or compliance filings.
10. Elite entitlements. Not included. Not offered here.
11. Owner's personal number. That remains the founding-five support note on the card, not a tier cell.

## Cost and effort sanity

Human minutes below are an **ASSUMPTION** so we can see whether the menu fits the batch 2 hour cap. They are not a time study. Loaded hourly cost is **TBD-owner**. Model and phone per-unit costs are **null**.

| Work block (assumed minutes) | Lean | Assistant | Full |
| --- | --- | --- | --- |
| Posts | 4 × 30 = 120 | 20 × 12 = 240 | 40 × 12 = 480 |
| Ad packs | 1 × 45 = 45 | 4 × 25 = 100 | 8 × 25 = 200 |
| Ad checks | 4 × 5 = 20 | 4 × 5 = 20 | 8 × 5 = 40 |
| Human review of the seat (and voice, where included) | 4 × 15 = 60 | 4 × 20 = 80 | 8 × 20 = 160 |
| Revision packs | 2 × 20 = 40 | 6 × 12 = 72 | 16 × 12 = 192 |
| Knowledge refresh | 1 × 30 = 30 | 2 × 20 = 40 | 4 × 20 = 80 |
| Notes, summary, live review | 20 | 4 × 15 + 25 = 85 | 8 × 15 + 30 + 30 = 180 |
| **Assumed total** | **335 min** | **637 min** | **1,332 min** |
| Batch 2 cap | 360 min (6 h) | 720 min (12 h) | 2,160 min (36 h) |
| Buffer | about 25 min | about 83 min | about 14 h |
| Fits? | Yes, only as short posts plus a seat that answers the routine guests | Yes, only if a post stays near 12 minutes. At 20 minutes a post, Assistant goes over 12 hours | Yes. The spare hours are the safety margin, not spare scope to invent |

Reading the money without inventing a wage:

- The standing provisioner target is a client VPS around $5 to $7 a month. That figure is the build-order planning range, not a vendor invoice. Hosting is a small slice of $299. It does not make Lean profitable or unprofitable by itself.
- Lean's scarce piece is the **6 human hours**, not the server. If a loaded hour costs half of $299 or more, the month is tight before any model bill. Do not add bespoke campaign writing to Lean without raising the hour cap or the price. This draft does not raise either.
- Assistant at $500 for 12 hours is the same shape, doubled, plus a capped voice door. It is sane only as a factory cadence (templated posts, weekly ad pack, seat on two channels).
- Full at $1,500 for 36 hours is the first tier with real spare time. The risk there is quality: 40 posts and 8 ad packs will look repetitive unless the client has enough real news to fill them. The cap should be treated as a maximum, not a quota we pad with filler.
- Agent-reply caps (60 / 250 / 800) are proposals because an uncapped seat can burn model cost with no ceiling. Actual cost per reply is null until someone measures one. If a measured reply is expensive, lower the cap. Do not drop the cap to "unlimited" to make the tier look bigger.
- Ad labor on Lean is about one hour in the assumption (pack + checks). That is real monthly work. It is not a managed-ads retainer, and it buys **no impressions**.

## Owner decisions still needed

1. Accept this work mix **inside** the batch 2 caps, or send back which cap to change. This draft does not change 6/12/36 hours, 4/20/40 posts, 1/2/4 channels, Voice minutes are owner-locked at 500 / 1,000 / 2,000. This draft does not change 6/12/36 hours, 4/20/40 posts, or 1/2/4 channels.
2. Confirm the Lean content rule: posts and the ad pack live on the included card page unless you explicitly allow one external surface. Allowing Facebook or Google as well as web chat would break the 1-channel cap.
3. Confirm ads mean **labor only**. Spend stays client-funded, matching batch 2. If spend should be included in the monthly fee, the prices no longer cover the promise and this draft should be rejected.
4. Confirm or replace the proposed seat caps of 60 / 250 / 800 guest replies a month.
5. Set the overage rate. It is still **TBD-owner**, including for replies above the cap.
6. Set the upgrade setup delta for a client who moves tier mid-term. Still **TBD-owner** from batch 2.
7. Leave Elite off the public offer. Elite is Custom — contact us. Price: null. Do not quote an Elite dollar amount.
8. Say whether a five-minute ad check may look at a client ad account the client has already connected. This draft assumes look and flag only, no new login created by us, no spend switched on.

## Explicitly not done

- Canonical card not edited. Included, eligibility, excluded, hours, currency, and tax remain null there.
- Batch 2 file not edited.
- Nothing published, sent, billed, or scheduled on a live network.
- No provider lane other than this Grok seat. Kilo, OVH, Hermes, Devin, and Cline were not started for this draft.
- No VoiceBit. No KYC. No credential entry.
