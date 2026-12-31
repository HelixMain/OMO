# Dashboard gates — batch 2 — 2026-12-28 — internal, not published

**Date:** 2026-12-28

## Dated changelog

| Date | Change | Author | Evidence linked |
|------|--------|--------|-----------------|
| 2026-12-28 | Initial gate status sheet written; every status linked to its evidence file; stale batch-1/2026-12-27 claims corrected where disproven by a read-back. | Platform Coder | All files in §Evidence |
| 2026-12-28T04:50:41Z | Hardening gap close: rows 8 and 20 moved from agent-doable-now to owner-or-admin-only. Agent-doable-now is 0. | Platform Coder | `3-hardening-remaining.md` §2 and §11 |

## Gate status table

| # | Gate | Status | Evidence file | Basis |
|---|------|--------|---------------|-------|
| 1 | Concurrency turn limit | **IN PROGRESS** | `/var/lib/openbot/.config/OpenBot/openbot-host-turn-limits-v1.json` | Saved `turnLimit` is 4 (`{"version":1,"turnLimit":4,"agentTaskLimit":1}`), but the live value is still 2 per the task record. Owner step between jobs: `sudo openbot restart`, then status should read at most 4. **Do not restart.** |
| 2 | Lane re-check 2026-12-28 | **Verified — mixed** | `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch2/3-hardening-remaining.md` + task record | Startable: Grok `grok-4.5`, Devin `swe-2-flash-medium`, Hermes `nous:upstage/solar-mini-4-5:free`, Cline `cline-free/nemotron-3.5-super-vl`. Not start_task providers: `ovhcloud-anonymous`, `kilo-free-agent`. `OpenCode 127.0.0.1:4096` was refused earlier and is not in this batch. `ovhcloud-anonymous` was rejected by `start_task` (not in `list_models`); router shows `ovh:unconfigured`. |
| 3 | Tier matrix | **OWNER-APPROVAL-PENDING** | `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch2/1-tier-matrix-redo.md` | Locked monthly prices copied from the card: Lean $299, Assistant $500, Full $1,500. Elite is a proposal only because `1-tier-matrix-redo.md` exists; it is not on the card and no Elite price is a fact. All proposed deliverable quantities, overage rate, upgrade setup delta, eligibility, and Elite options are OWNER-APPROVAL-PENDING. |
| 4 | Prospect demos | **OWNER-APPROVAL-PENDING** | `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch2/2-prospect-demos/INDEX.md` | INDEX present; all three packages (Conga, Sarinbuana, Villa Castriota) are INTERNAL_DRAFT / UNTRUSTED_DRAFT under Gate 1 HOLD. No emails, no publish, no outreach, no spend. |
| 5 | Hardening | **IN PROGRESS** | `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch2/3-hardening-remaining.md` | After the 2026-12-28T04:50:41Z gap close: launch checklist 10 DONE, 0 agent-doable-now, 9 owner-or-admin-only, 5 blocked. Sub-items unchanged: 2 DONE, 0 agent-doable-now, 4 owner-or-admin-only, 6 blocked. Combined: 12 / 0 / 13 / 11. Live 9/9 is still not live. QR commit and the down ports are owner steps. |
| 6 | CARD (Q-001..Q-009, B fields) | **Gate 1 HOLD / Publish gate CLOSED** | `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28/D-card-qb-closeout.md` | Q-001 to Q-009 all null/OPEN; B1 to B5 missing in file, not guessed. Card nulls preserved (currency, taxes_and_fees, confirmed_version/hash/by/at, offer included/eligibility/excluded, hours H-001 fields, identity.legal_business_name). `pricing.public_use` is `not_approved`. |

## Stale statuses corrected (disproven by read-back)

| Stale claim | Corrected status | Disproving evidence |
|-------------|------------------|---------------------|
| "Platform hardening 9/9" recorded as 9/9 live | Not live; live count is 1 of 9 | `3-hardening-remaining.md` §1: only `127.0.0.1:3101` answered health (`200 ok dna-foundry`); 8022, 8030, 11434 connect-failed, no listeners (`ss -ltn`), at 2026-12-28T04:40:01Z |
| OVH provider READY pass | Blocked / not a provider | Task record: `start_task` rejected `ovhcloud-anonymous` (not in `list_models`) on 2026-12-28; `provider_router.json` has `ovh` with `api_base: null`, `model: null`; proof trace shows `ovh:unconfigured` |
| AI Horde / NVIDIA NIM / Requesty READY | provider-error, not retested | `3-hardening-remaining.md` §4 rows H5/H6: 2026-12-27 recorded provider-error for all three; not retested in this pass |
| Staging-caller 8030 / sidecar 8022 / ollama 11434 live | Down | `3-hardening-remaining.md` §1: connect-failed on all three ports; 8030 PID 109604 not running, 8030 log 0 bytes, no ollama process |

## Notes

- No emails were sent or read; no publish, deploy, DNS, outreach, spending, or VoiceBit was performed.
- Batch-1 files under `hq-pass-2026-12-28/` were not overwritten; batch-2 is the working area.
- Card nulls stay null; no null was filled anywhere in this batch.
- End state: every proposal in this batch ends **OWNER-APPROVAL-PENDING**.
