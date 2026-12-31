# NostLink A-tier hardening matrix — 2026-12-28 — internal, not published

**Bottom line:** the card locks three tiers with monthly price and setup only. It carries no monthly deliverable list for any tier, so those cells read NOT IN SOURCE rather than a guessed package. Elite is not on the card at all.

Sources read:

- `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/04-card/canonical-v4.json` (card v4, status DRAFT / UNTRUSTED_DRAFT, internal_draft)
- `/opt/helixmain/repos/OMO/site/data/pricing.json` (site metering snapshot dated 2026-10-10)
- `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/NostLink-1.4-2.5-Brand-and-Site-Review-Options-2026-12-22.md` (internal review options)

Card status that bears on this file: Gate 1 is HOLD, `confirmed_version` and `confirmed_hash` are null, and `pricing.public_use` is `not_approved`, so none of the locked terms is approved for external presentation. Owner approval of this matrix is separate and still outstanding.

**OWNER APPROVAL: PENDING**

## Tier matrix

| Tier | Monthly price | Setup | Monthly deliverables | vs $299/mo managed benchmark | Approval |
| --- | --- | --- | --- | --- | --- |
| Lean | $299/mo (card PR-001, LOCKED) | $750 (LOCKED) | NOT IN SOURCE | Equal to benchmark | PENDING |
| Assistant | $500/mo (card PR-002, LOCKED) | $1,000 (LOCKED) | NOT IN SOURCE | 1.7x benchmark, +$201/mo | PENDING |
| Full | $1,500/mo (card PR-003, LOCKED) | $1,500 (LOCKED) | NOT IN SOURCE | 5.0x benchmark, +$1,201/mo | PENDING |
| Elite | NOT ON CARD | NOT ON CARD | NOT IN SOURCE | NOT COMPARABLE | PENDING |

All prices above are copied from the locked card and carry no currency, tax, or fee line, because the card has `currency: null` and `taxes_and_fees: null`.

## Reading the table

- **Benchmark use only.** The $299/mo managed figure is a comparison point. No lower price is proposed, and nothing here is a new quote.
- **Deliverable gap.** Every offer has `included`, `eligibility`, and `excluded` set to null, the shared hours entry is null, and owner question Q-004 is still open. So the absence is a source gap, not a statement that the tiers deliver nothing.
- **AutoPay is a discount, not a tier.** The card's 5% AutoPay gives $284 / $475 / $1,425 monthly on Lean / Assistant / Full. It is shown once, so it is not added as a fourth price.
- **Founding five terms.** 50% off setup, grandfathered rate for life while continuously subscribed, 6-month initial term then month-to-month, 30-day cancellation notice, and testimonial and case-study rights.
- **Annual prepay** waives setup (card flag true).
- **Elite.** The card's change summary refers to an Elite proposal that was deliberately not added to the card. It is not a card price, so no Elite figure appears here and none should be inferred from it.
- **No emails printed** anywhere in this file.

## Conflict logged, not merged

- `/opt/helixmain/repos/OMO/site/data/pricing.json` shows Free $0, Pro $49/mo, Agency $199/mo, and a $4.99 pack for 150 credits. That is a different product, site metering, not a NostLink A-tier offer. It is listed as a conflict only. It is not merged into any quote, table row, or comparison here.
- That file also says its tiers mirror the API's enforced limits and are a snapshot from 2026-10-10, so it must be updated when the API table changes.

## What would change this file

- Owner approval of this whole matrix, with the confirmer named.
- Owner answers to Q-004, which would fill the deliverable column.
- Owner answers to Q-009, which would decide whether any of this may be shown outside the company.
