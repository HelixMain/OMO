# NostLink tier matrix redo — batch 2 — internal proposal only

**OWNER-APPROVAL-PENDING**

**Summary:** This file proposes exact monthly deliverable quantities for the three locked NostLink tiers (Lean / Assistant / Full) so each tier is clearly stepped and effort-plausible; setup fees are copied from the locked card; Elite is listed only as 2–3 unapproved price options with deliverables. Nothing here is approved for external use, publish, deploy, DNS, outreach, or spend. Q-001..Q-009 and B1–B5 stay unfilled. Null fields on the card stay null in source of truth.

## Sources

- `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/04-card/canonical-v4.json` (card v4 DRAFT / UNTRUSTED_DRAFT; locked PR-001..PR-003; offers.included / eligibility / excluded = null; hours = null; `pricing.public_use` = `not_approved`; Elite mentioned in `change_summary` as proposal not on card)
- `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28/A-tier-hardening-matrix.md` (batch 1 hardening matrix; deliverable column NOT IN SOURCE; not overwritten)

Card context that constrains this proposal: Gate 1 HOLD; `confirmed_version` / `confirmed_hash` / confirmer personal name = null; currency = null; taxes_and_fees = null; support principle agent-first, English-only until client asks otherwise (POL-002, owner-confirmed as principle, not as hour/SLA matrix).

---

## Locked commercial terms (copied; not changed)

| Tier | Monthly (LOCKED) | Setup (LOCKED) | AutoPay monthly (5%, LOCKED) | Source |
| --- | --- | --- | --- | --- |
| Lean | $299/mo | $750 | $284 | card `pricing.prices` PR-001 |
| Assistant | $500/mo | $1,000 | $475 | card `pricing.prices` PR-002 |
| Full | $1,500/mo | $1,500 | $1,425 | card `pricing.prices` PR-003 |

Also from card (not deliverables): annual prepay waives setup (`annual_prepay_waives_setup: true`); founding-five setup discount 50%, grandfathered rate while continuously subscribed, 6-month initial term then month-to-month, 30-day cancellation notice, testimonial/case-study rights. Currency and taxes remain null on the card.

---

## Proposed monthly deliverables — OWNER-APPROVAL-PENDING

All cells below are **proposal only**. They fill the card gap where `offers[].included`, `eligibility`, and `excluded` are null. They do not answer Q-004 or any other Q/B item. Where a commercial or ops detail cannot be fixed without owner input, the cell is the exact token `TBD-owner`.

### Comparison table

| Deliverable (per calendar month unless noted) | Lean — OWNER-APPROVAL-PENDING | Assistant — OWNER-APPROVAL-PENDING | Full — OWNER-APPROVAL-PENDING |
| --- | --- | --- | --- |
| Monthly price (LOCKED) | $299/mo | $500/mo | $1,500/mo |
| Setup (LOCKED) | $750 | $1,000 | $1,500 |
| Managed client instance (VPS + OpenBot seat) | 1 included | 1 included | 1 included |
| Included managed ops hours | **6 hours/mo** | **12 hours/mo** | **36 hours/mo** |
| Active guest-facing channels | **1 channel** (owner-chosen: web chat **or** email intake) | **2 channels** (web chat + email intake) | **4 channels** (web chat + email + 1 booking/widget handoff + 1 social DM inbox) |
| Voice minutes (owner locked 2026-12-28) | **500 voice minutes/mo** | **1,000 voice minutes/mo** | **2,000 voice minutes/mo** |
| Content / status posts published | **4 posts/mo** (≈1/week) | **20 posts/mo** (≈1/weekday) | **40 posts/mo** (≈2/weekday) |
| Configuration changes / content revisions | **2 revision packs/mo** | **6 revision packs/mo** | **16 revision packs/mo** |
| Response time (agent-first support, English-only until client asks otherwise) | **1 business day** first reply (Mon–Fri) | **4 business hours** first reply (Mon–Fri) | **1 business hour** first reply (Mon–Fri) + same-day escalation path |
| Support channels (client → NostLink ops) | **1** (in-product agent thread) | **2** (agent thread + email ticket) | **3** (agent thread + email ticket + priority queue) |
| Reporting cadence | **1 monthly summary** (async) | **1 weekly ops note** + **1 monthly summary** | **2× weekly ops notes** + **1 monthly summary** + **1 monthly live review (30 min)** |
| Languages in scope | English only until client asks otherwise | English only until client asks otherwise | English only until client asks otherwise; **1 extra language pack** requestable (setup effort from included hours or overage) |
| Onboarding / knowledge updates | **1 intake pass** at start; **1 knowledge refresh/mo** | **1 intake pass**; **2 knowledge refreshes/mo** | **1 intake pass**; **4 knowledge refreshes/mo** |
| Exclusions (short) | See “What is NOT included” | See “What is NOT included” | See “What is NOT included” |
| Overage rule | Hours / posts / voice minutes above cap billed at **TBD-owner** rate after written OK; unused hours do **not** roll | Same | Same; priority queue does not raise the hour cap |
| Eligibility | **TBD-owner** | **TBD-owner** | **TBD-owner** |
| Tax / currency display | **TBD-owner** (card `currency` null; `taxes_and_fees` null) | same | same |

### Tier intent (proposal framing)

- **Lean:** light keep-alive: one channel, weekly-scale content, next-business-day replies, 500 voice minutes a month.
- **Assistant:** day-to-day helper: two channels, weekday-scale content, same-business-day replies, capped voice door.
- **Full:** high-touch ops: four channels, high post volume, near-real business-hour replies, large voice cap, live monthly review.

Hours step roughly 6 → 12 → 36 so Full is a clear jump above Assistant, not a soft upgrade. Channel, voice, post, revision, SLA, and reporting counts do not share the same number across tiers.

---

## What is NOT included (all tiers unless a higher tier cell explicitly adds it)

**OWNER-APPROVAL-PENDING** list. Applies to Lean, Assistant, and Full proposal packages:

1. **Voice minutes above the locked cap** — Lean 500, Assistant 1,000, Full 2,000 per month. Extra minutes need a written OK at the TBD-owner overage rate. The allowance is not a claim that a phone line is live. Cartesia is not selected.
2. **Extra channels beyond the tier cap** — e.g. Lean does not include email+chat together; Full’s fourth channel is the social DM inbox, not unlimited inboxes.
3. **Unused-hour rollover** — unused managed ops hours expire at month end.
4. **24/7 human live desk** — response times above are first-reply targets on business days; overnight / weekend live human cover is **TBD-owner** and not in these quantities.
5. **Guaranteed booking conversion, revenue, or review-score outcomes** — no outcome SLAs in this matrix.
6. **Custom software build / new product features** — platform change work is out of package; only configuration and content within included hours.
7. **Paid media / ad spend / domain purchase / DNS / third-party subscriptions** — client-funded; not in monthly fee.
8. **Multilingual live ops beyond English** until the client asks; Full’s extra language pack still consumes hours or overage.
9. **Owner personal number access** — founding-five recipient rule only (card POL-002 / locked group 9); not a Lean/Assistant/Full deliverable cell.
10. **Legal, tax, or compliance filing work** — **TBD-owner** if ever offered; not in these tiers.
11. **Elite entitlements** — Elite is not on the card; nothing below is included in Lean/Assistant/Full.

---

## Upgrade triggers (proposal)

**OWNER-APPROVAL-PENDING.** Triggers are operational signals that the current tier’s caps are binding, not automatic billing changes.

### Lean → Assistant

Upgrade when **any two** of the following hold for **two consecutive months**, or the client requests voice:

1. Managed ops hours used ≥ **5 of 6** included hours in a month.
2. Client needs a **second** guest-facing channel (Lean is capped at 1).
3. Client needs **voice door** (Lean = 0).
4. Content demand exceeds **4 posts/mo** for two months.
5. First-reply expectation tighter than **1 business day**.

### Assistant → Full

Upgrade when **any two** of the following hold for **two consecutive months**, or the client needs live monthly review + four-channel coverage:

1. Managed ops hours used ≥ **10 of 12** included hours in a month.
2. Voice minutes used ≥ **900 of 1,000** in a month.
3. Client needs **more than 2** guest-facing channels.
4. Content demand exceeds **20 posts/mo** for two months.
5. Client needs **1 business hour** first-reply or a scheduled **monthly live review**.

Overage without upgrade remains allowed only under the overage rule (**TBD-owner** rate, written OK). Upgrade price is the locked monthly for the destination tier; setup delta for mid-term upgrades is **TBD-owner**.

---

## Elite

Not a public tier. Label: Custom — contact us. Price: null. No dollar amount. No public voice-minute package. Lean, Assistant, and Full are the only priced tiers.

## Explicitly not filled

- **Q-001..Q-009** — left OPEN/null; this file does not supply owner answers.
- **B1–B5** — left pending; this file does not supply billing/support/publication mechanics answers.
- Card `offers[].included` now states the locked voice minutes only. Eligibility, exclusions, other inclusions, and `hours[]` stay null. The rest of this file is the internal work mix.

## Status

- **Internal NostLink proposal only.**
- **No publish, deploy, DNS, outreach, spending, or VoiceBit.**
- **OWNER-APPROVAL-PENDING** for all proposed deliverable quantities, overage rate, upgrade setup delta, eligibility, Elite options, and Elite setups marked TBD-owner.
)
