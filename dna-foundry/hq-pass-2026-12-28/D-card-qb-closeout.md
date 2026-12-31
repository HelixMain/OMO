# D-card Q/B closeout — 2026-12-28 — internal, not published

source: `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/04-card/canonical-v4.json`
record_hash: `5778ca93ec5ce1e3384ef2fe690a76ed517349a11543e4a65cce1b8b043a490a`
NULLS PRESERVED: YES

Checklist read: `/var/lib/openbot/OpenBot/Shared/Library/Templates/NostLink-Launch-Checklist-2026-12-27.md` (present; Library markdown is not permission to fill nulls).

## Gate and card controls (as stored / instructed)

| id | value | status |
| --- | --- | --- |
| Gate 1 | HOLD | HOLD |
| pricing.public_use | not_approved | not_approved |
| card_id | MISSING IN FILE | no card_id |
| approval_decision.confirmer_name | null | not_supplied_in_owner_confirmation |
| locked_group_approval.confirmer_name | null | (same; null) |
| doors.D-002.destination | null | PLANNED |
| identity.legal_business_name | null | (null) |

## Owner questions Q-001 through Q-009

Values are `owner_answer` from `canonical_payload.owner_questions`. Status is the stored `status` field.

| id | value | status |
| --- | --- | --- |
| Q-001 | null | OPEN |
| Q-002 | null | OPEN |
| Q-003 | null | OPEN |
| Q-004 | null | OPEN |
| Q-005 | null | OPEN |
| Q-006 | null | OPEN |
| Q-007 | null | OPEN |
| Q-008 | null | OPEN |
| Q-009 | null | OPEN |

Q-001 is not a host field. Its answer stays null. The host plan is [nostlink-canonical-host-plan.md](nostlink-canonical-host-plan.md). Demo hosts are `nostlink.duckdns.org`, `nostlink-directory.duckdns.org`, `nostlink-card.duckdns.org`, `nostlink-mesh.duckdns.org`, `nostlink-caller.duckdns.org`, and `nostlink-voice.duckdns.org`. A real domain comes after clients. `DIRECTORY_HOST` is `nostlink-directory.duckdns.org`. `domain_purchase_status` stays `parked`.

## Batched items B1 through B5

No structured `B1`–`B5` objects, answer leaves, or status fields exist on `canonical-v4.json`. `change_summary` / `hash_note` assert they remain OPEN/null in prose only. Per closeout rule, missing structured fields are not guessed.

| id | value | status |
| --- | --- | --- |
| B1 | MISSING IN FILE | MISSING IN FILE |
| B2 | MISSING IN FILE | MISSING IN FILE |
| B3 | MISSING IN FILE | MISSING IN FILE |
| B4 | MISSING IN FILE | MISSING IN FILE |
| B5 | MISSING IN FILE | MISSING IN FILE |

## Prospect drafts (checklist + draft files)

Launch checklist: three prospect drafts on disk are `INTERNAL_DRAFT` / `UNTRUSTED_DRAFT`: Conga, Sarinbuana, Villa Castriota. NostLink canonical card stays on Gate 1 HOLD.

| draft | status / trust | legal_business_name |
| --- | --- | --- |
| Conga | INTERNAL_DRAFT / UNTRUSTED_DRAFT | null |
| Sarinbuana | INTERNAL_DRAFT / UNTRUSTED_DRAFT | null |
| Villa Castriota | INTERNAL_DRAFT / UNTRUSTED_DRAFT | null |

No email addresses printed. No price added beyond what is already on the card. No publish, outreach, spending, or VoiceBit contact.
