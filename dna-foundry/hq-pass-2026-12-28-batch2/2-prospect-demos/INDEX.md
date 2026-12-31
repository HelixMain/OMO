# Prospect demo packages — batch 2 — internal

**Status: OWNER-APPROVAL-PENDING. Internal demo polish only. Nothing published, sent, deployed, or spent.**

## Ranking used

The current top 3 comes from a written ranking in the repo-adjacent Library (the demo pipeline's system of record files):

- Ranking file: `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/remote-prospect-completeness-matrix-2026-12-22.md` — "Completeness matrix", readiness order 1–3 of 6.
- Confirmation that this is the single readiness order: `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/07-demo/remote-prospect-shortlist-2026-12-22.md` ("use the single readiness order in the linked Checklist 6.1 matrix: Conga → Sarinbuana → Villa → …").

Note: `top-three-verification-2026-12-22.md` lists the same three prospects but in discovery order (Villa, Conga, Sarinbuana); the readiness order above is the current ranking and is what these packages follow.

## Packages

| # | Prospect | Package | Source paths | Tier fit | Owner-only gaps (summary) |
|---|---|---|---|---|---|
| 1 | Conga Boutique Hotel | `conga-boutique-hotel/package.md` | Card draft `prospect-conga-boutique-hotel-card-draft.json`; built demo `internal-demos/2026-12-27/conga.{json,html}`; evidence `top-three-verification-2026-12-22.md` + provenance CSV; doors `top3-prospect-official-doors-CORRECTED-2026-12-27.md` §1 | **$1,500/mo (Full)** — 17 rooms, live-rate booking engine, 4-platform review footprint, phone/WhatsApp+email+Instagram channels | Legal name null; owner/recipient null; room prices, cancellation rules, hours null; "Hotel Blue Conga" alias unresolved; extra social profiles open; demo capability/sender null until Gate 1 |
| 2 | Sarinbuana Eco Lodge | `sarinbuana-eco-lodge/package.md` | Card draft `prospect-sarinbuana-eco-lodge-card-draft.json`; built demo `internal-demos/2026-12-27/sarinbuana.{json,html}`; evidence `top-three-verification-2026-12-22.md` + provenance CSV; doors `top3-prospect-official-doors-CORRECTED-2026-12-27.md` §3 | **$500/mo (Assistant)** — 8 bungalows + off-site options, retreats/workshops/meals need 2 channels and weekday content; smaller than Conga | Legal name null; owner/recipient null; rates, policies, hours null; YouTube channel null; sustainability claims INFERRED not verified; offer rows must stay separate; demo capability/sender null until Gate 1 |
| 3 | Villa Castriota | `villa-castriota/package.md` | Card draft `prospect-villa-castriota-card-draft.json`; built demo `internal-demos/2026-12-27/villa-castriota.{json,html}`; evidence `top-three-verification-2026-12-22.md` + provenance CSV; doors `top3-prospect-official-doors-CORRECTED-2026-12-27.md` §2 | **$299/mo (Lean)** — request-only booking (24h confirmation), no live engine, email/web enquiry only; lightest verified footprint; Lean-vs-Assistant is flagged as owner decision | Legal name null; phone null (unverified); Instagram profile URL unverified; room-count conflict (official 12 vs Airbnb 6 bed/11 beds) unresolved; rates/policies/hours null; multilingual ops consume hours — owner decision; demo capability/sender null until Gate 1 |

All card drafts remain INTERNAL_DRAFT / UNTRUSTED_DRAFT under Gate 1 HOLD. `legal_business_name` is null on all three and stays null.

## Shared rules applied

- Fixed copy uses verified public facts only; every package lists what must not be said (unverified claims, merged offer rows, reconciled conflicts).
- No emails or phone numbers appear in this package — they exist only in the source card drafts.
- NostLink SVGs copied per prospect into `<prospect>/logos/` from `hq-pass-2026-12-28/C-publish-prep/logos/`; originals untouched.
- Tier prices $299 / $500 / $1,500 are the LOCKED card prices; all monthly deliverable quantities are proposals from `1-tier-matrix-redo.md` pending owner approval.
- Each package contains: fixed copy, branding pointers, tier fit + reason, one internal-only demo script, demo checklist, QA note, owner-only gap list.

## Blockers

- Gate 1 HOLD on the NostLink canonical card: no prospect demo can be confirmed or sent.
- Owner approval pending on this whole package and on the tier-matrix-redo proposals.
- No publish, deploy, DNS, outreach, or spend performed or implied.
