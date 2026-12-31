# NostLink hardening remaining - batch 2 - 2026-12-28 - internal, not published

**Bottom line:** The 2026-12-27 launch checklist's "Platform hardening 9/9" is a recorded summary, not a live 9/9. At 2026-12-28T04:40:01Z only helix-api on 127.0.0.1:3101 answered health; sidecar 8022, staging-caller 8030, and ollama 11434 were not listening. OVH is contradicted: `ovhcloud-anonymous` was rejected by start_task as not in list_models, and the free-lane router/proof show `ovh:unconfigured`. This file splits all 24 launch-checklist items and all 12 Platform Hardening 9/9 sub-items into DONE, agent-doable-now, owner-or-admin-only, or blocked. Gap close at 2026-12-28T04:50:41Z moved the last two agent-doable rows to owner-or-admin-only. Agent-doable-now is now 0. The file records what was verified, backs up the batch2 directory before writing, and gives the exact remaining owner step for every open item. No publish, deploy, DNS, outreach, spending, VoiceBit, service restarts, live seat or binding changes, or credential reads were performed. Card nulls stay null.

**Checklist source:** `/var/lib/openbot/OpenBot/Shared/Library/Templates/NostLink-Launch-Checklist-2026-12-27.md` (24 rows).

**Hardening source:** `partner-proof-packet-internal-draft-2026-12-27.md` section 26 "Platform Hardening 9/9" (12 rows), cross-checked against `/var/lib/openbot/OpenBot/Agents/agent-c3a0e2a5-7fbf-4810-aa1c-62cffdf3f60a/dashboard-nostlink/provider-health.txt` and `daily-priorities.txt`.

**Scope:** Internal NostLink/HelixMain hardening state only. No external action. Card nulls are not filled. Tier proposals in `1-tier-matrix-redo.md` remain OWNER-APPROVAL-PENDING.

**Timestamp rule:** All evidence timestamps are UTC (`date -u`). Local CET is shown only when quoting a source.

**Secrets:** No API keys, passwords, tokens, or private credentials were read or printed. Phone numbers are not reproduced.

---

## 1. Read-only verification performed first

| Check | Command or path | Read-back | UTC |
| --- | --- | --- | --- |
| Live listeners | `ss -ltn` | Among the checked ports, only 127.0.0.1:8040 and 127.0.0.1:3101 were listening. 8022, 8030, and 11434 had no listener. | 2026-12-28T04:40:01Z |
| Live health | `curl` on 8022, 8030, 3101, 11434 `/health` or `/api/tags` | 3101 returned `200 {"ok":true,"service":"dna-foundry"}`. 8022, 8030, and 11434 returned connect-failed. | 2026-12-28T04:40:01Z |
| Service units | `systemctl is-active`; `systemctl --failed` | helix-api, helix-agent-voice, and openbot active. 0 failed units. | 2026-12-28T04:40:01Z |
| Provider hardening tests | `pytest infra/test_provider_health.py -q` | 23 passed. | 2026-12-28T04:40:10Z to 04:40:14Z |
| QR door tests | `pytest qr-door -q` | 11 passed. | 2026-12-28T04:40:14Z |
| Free-lane tests | `pytest . -q --ignore=test_vad_spike.py` | 12 passed, 1 failed: `test_free_lane.py::SyntheticProof::test_local_stack_latency` failed with `ModuleNotFoundError: No module named 'piper_tts'` in the test venv, not a code failure. | 2026-12-28T04:40:14Z |
| API Node suite | `node --test api/test/*.mjs` | 180 passed, 1 failed: `api/test/genAuthorizationMatrix.mjs` failed with `EACCES: permission denied, open '/opt/helixmain/repos/OMO/docs/authorization-matrix.md'`. | 2026-12-28T04:40:15Z to 04:40:41Z |
| Permissions | `stat`, `test -w`, `namei -l`, `id` | `/opt/helixmain/repos/OMO/.git` is `drwxr-x--- root:root`, not writable by openbot. `docs/authorization-matrix.md` is `-rw-r----- root:root`, not readable by openbot. batch2 is `drwx------ openbot:openbot`, writable. The user is only in group `openbot`, not `adm` or `systemd-journal`. | 2026-12-28T04:41:20Z |
| Drive archive manifest | `Drive_Archive_Manifest_20261227.md` plus `sha256sum` | Manifest is 2,011 bytes. All 12 listed candidate paths exist. 10 of 10 listed file hashes pass, including the 224 MB `openbot` file. The two `autom4te.cache` entries are directories and are not hashable as files. The 67 MB Drive upload itself is not locally accessible. | 2026-12-28T04:40:59Z to 04:41:07Z |
| Staging logs | `/tmp/staging-caller.jsonl`; `/tmp/staging-caller-test.jsonl`; `/tmp/staging-caller-8030.log` | `staging-caller.jsonl`: 23 lines, all 200, last 2026-12-27T22:07:43Z. `staging-caller-test.jsonl`: 24 lines, 22x200, 1x405, 1x414, last 2026-12-28T04:36:59Z; the 405 and 414 are expected POST and overlong-path refusals. The 8030 log is 0 bytes and PID 109604 is not running. | 2026-12-28T04:41:21Z |
| Journal access | `journalctl -u helix-api.service` | Denied: "No journal files were opened due to insufficient permissions." The user is not in `adm` or `systemd-journal`. | 2026-12-28T04:41:21Z |
| Stale logs | `stat` on `/opt/helixmain/logs/agent-voice.log` and `fix.log` | Both are from 2026-12-13 and do not cover the current 2026-12-27/28 uptime. `/opt/helixmain/logs` has no files newer than 2026-12-14. | 2026-12-28T04:41:36Z |
| SEO staging files | `Website-Demo-Draft/schema.organization.json-ld`, `sitemap.xml`, `robots.txt`, `index-seo-staging.html` | All four exist and parse. JSON 392 bytes, XML 187 bytes, robots 81 bytes, HTML 7,420 bytes. | 2026-12-28T04:42:38Z |
| Card nulls | `canonical-v4.json` and `D-card-qb-closeout.md` | Status DRAFT / UNTRUSTED_DRAFT / internal_draft. confirmed_version, confirmed_hash, confirmed_by, confirmed_at, currency, taxes_and_fees, offer included/eligibility/excluded, and hours H-001 descriptive fields are null. pricing.public_use is `not_approved`. Q-001 to Q-009 are null/OPEN. B1 to B5 are missing in file. | 2026-12-28T04:41:07Z |

---

## 2. Classification summary

| Category | Launch checklist (24) | Hardening 9/9 sub-items (12) | Total |
| --- | ---: | ---: | ---: |
| DONE | 10 | 2 | 12 |
| agent-doable-now | 0 | 0 | 0 |
| owner-or-admin-only | 9 | 4 | 13 |
| blocked | 5 | 6 | 11 |
| **Total** | **24** | **12** | **36** |

Gap close 2026-12-28T04:50:41Z: the two former `agent-doable-now` rows (signed QR commit, and live hardening 9/9) are reclassified to `owner-or-admin-only`. This seat cannot commit OMO (`.git` is `drwxr-x--- root:root`, not writable) and cannot start 8022, 8030, or 11434 without a service start, which this pass does not do. Zero `agent-doable-now` rows remain. See section 11.

---

## 3. Launch checklist, every item split (24)

| # | Item | Owner on checklist | Category | Evidence / read-back (UTC) | Exact remaining step |
| --- | --- | --- | --- | --- | --- |
| 1 | OVH provider READY | unassigned | blocked | 2026-12-28: `start_task` rejected `ovhcloud-anonymous` (not in list_models) per the task record. `free-lane/provider_router.json` has `ovh` with `api_base: null`, `model: null`, `requires_key: true`. `free-lane/proof/staging-caller.json` router trace includes `ovh:unconfigured`. Launch checklist says "Pass, as recorded ... not retested." | Owner/admin: register a valid OVH provider id in the provider registry or `list_models`, or confirm a supported id. Then Platform Coder or VPS Scout re-runs the READY check. No provider secret edits. |
| 2 | AI Horde provider READY | unassigned | blocked | 2026-12-27 recorded provider-error. Not retested. Launch checklist row 2. | Owner/provider admin: clear the provider-error or remove AI Horde from launch scope. Then re-run the READY check. |
| 3 | NVIDIA NIM provider READY | unassigned | blocked | 2026-12-27 recorded provider-error. Not retested. Launch checklist row 3. | Owner/provider admin: clear the provider-error or remove NVIDIA NIM from launch scope. Then re-run the READY check. |
| 4 | Requesty provider READY | unassigned | blocked | 2026-12-27 recorded provider-error. Not retested. Launch checklist row 4. | Owner/provider admin: clear the provider-error or remove Requesty from launch scope. Then re-run the READY check. |
| 5 | Card drafts | Card Steward | DONE | `hq-pass-2026-12-28-batch2/2-prospect-demos/INDEX.md` and the three `package.md` files list Conga, Sarinbuana, and Villa Castriota as INTERNAL_DRAFT / UNTRUSTED_DRAFT. `D-card-qb-closeout.md` records Gate 1 HOLD and null legal names. Read at 2026-12-28T04:42Z. | None for draft labeling. Gate 1 owner step: owner approval and confirmer name before any confirmed card. |
| 6 | Receipt QR Section 14 | unassigned | DONE (proposal only) | Partner packet section 14 and launch checklist row 6 record a proposed spec only. It is not built and is not a live receipt QR. Read at 2026-12-28T04:42Z. | None for proposed-spec status. Owner step: approve a signed build. Platform Coder then builds; no live QR until that approval. |
| 7 | English speech lock | Platform Coder for prototype; root for live service | owner-or-admin-only | Launch checklist row 7 and `daily-priorities.txt` item 4 record the prototype on HelixMain/SID main at `76accd53b8b07887585e3851ed9f49e8310920a0`. `systemctl status helix-agent-voice.service` shows active since 2026-12-27 19:52 CET and no restart during this pass. Read at 2026-12-28T04:40Z. | Root: apply `conformance/fixtures/gemini_live_en_us.diff` to `/opt/helixmain/repos/agent-voice/src/agent_voice/gemini_live.py`, then restart `helix-agent-voice` between jobs. No restart now. |
| 8 | Signed QR door prototype | root, because this seat cannot write OMO `.git` | owner-or-admin-only | Tests already done: `qr-door` 11 passed at 2026-12-28T04:40:14Z. Re-checked 2026-12-28T04:50:41Z: `/opt/helixmain/repos/OMO/.git` is `drwxr-x--- root:root` and `test -w` fails for this seat. `qr-door/` itself is writable (`drwx------ openbot:openbot`) but a commit needs `.git`. | Root, between jobs: commit `dna-foundry/qr-door` on the OMO branch. No force push. No push unless the owner says so. |
| 9 | Free lane install | VPS Scout | owner-or-admin-only | `free-lane/README.md` says a user systemd service is unavailable and the sidecar runs as the user on 8022. `provider_router.json` selects ollama. At 2026-12-28T04:40:01Z, 8022 had no listener. No matching systemd unit file exists. | VPS Scout/root: start the sidecar between jobs or install/enable the unit. Verify `/health` and `/ready`. Do not restart the voice service. |
| 10 | Stripe payment links | Owner | DONE (recorded) | Launch checklist row 10 and partner packet section 26 record Stripe approved, tax active with no registrations, and 6 links. No credential reads; not retested. Read at 2026-12-28T04:42Z. | None for recording. Owner/Finance: re-test or refresh links only if needed. No spend. |
| 11 | Sidecar 8022 live user service | VPS Scout | blocked | 2026-12-28T04:40:01Z: `curl` to 8022 returned connect-failed; `ss` showed no listener. `/tmp/free-lane-8022.log` is 0 bytes. No matching unit file. The 2026-12-27 record says it was live. | VPS Scout/root: start or install the sidecar between jobs, then verify `/health` returns free lane and en-US. Do not restart the voice service. |
| 12 | KMS adapter | Owner | owner-or-admin-only | `qr-door/KEY-CUSTODY-PLAN.md` and partner packet section 26 record no KMS module and no adapter. Pending owner decision. Read at 2026-12-28T04:42Z. | Owner: select or confirm the KMS adapter, or confirm that none is needed. Platform Coder implements key custody only after that decision. No secret edits. |
| 13 | Logo options (Signal palette) | Brand Builder | owner-or-admin-only | `hq-pass-2026-12-28/C-publish-prep/logos/` and `2-prospect-demos/*/logos/` contain four SVGs each. No logo asset is approved. Launch checklist row 13. Read at 2026-12-28T04:42Z. | Brand Builder/owner: select the paper vs ink-header lockup and confirm the favicon tile. Then Gate 1 can clear on logo. |
| 14 | Social approval pack | Social Operator | owner-or-admin-only | `social-approval-pack-internal-2026-12-27.md` records internal prep only, handles proposed-only, and G8 not given. Launch checklist row 14. Read at 2026-12-28T04:42Z. | Social Operator: per-account result report. Owner: approve G8/go. No claiming or account creation. |
| 15 | HubSpot prep | Owner | owner-or-admin-only | `hubspot-prep-internal-2026-12-27.md` records the owner Yes tap pending on phone for Google 2SV and contact creation blocked. Launch checklist row 15. Read at 2026-12-28T04:42Z. | Owner: tap Yes on the phone for Google 2SV. Do not retry or nag. Then the owner re-checks contact creation. No contact creation now. |
| 16 | Drive reconnect prep | VPS Scout | owner-or-admin-only | `Drive_Archive_Manifest_20261227.md` is 2,011 bytes. All 12 candidate paths exist; 10 of 10 hashes pass at 2026-12-28T04:40:59Z to 04:41:07Z. The 67 MB Drive upload itself is not locally accessible. The prep file records sign-in ended and reconnect pending. | Owner: sign into Google Drive, reconnect, and verify the 67 MB archive. No credential reads. |
| 17 | SEO prep, landing meta/schema/sitemap | Brand Builder | DONE (internal draft only) | `seo-prep-internal-2026-12-27.md` records meta/schema/sitemap drafts and host null, domain parked. No publish, domain purchase, or hosting. Read at 2026-12-28T04:42Z. | None for the internal draft. Owner: decide domain/host and approve. Brand Builder publishes only after owner word. No domain purchase. |
| 18 | Handoff pack, owner/agent | Orchestrator | DONE | `handoff-pack-internal-2026-12-27.md` exists at 7,293 bytes and 109 lines. It records current state and blockers by work area, gates 1/6, and internal-only status. Read at 2026-12-28T04:42Z. | None for the document. Later gate owners use the pack. |
| 19 | Skills audit refresh | Orchestrator | DONE | `skills-audit-2026-12-27.md` exists at 14,414 bytes and 207 lines. It records unused skills assigned to owners/tasks and no installs without owner go. Read at 2026-12-28T04:42Z. | None for the document. Owner go is still required before any install. |
| 20 | Platform hardening 9/9 | VPS Scout | owner-or-admin-only | Read-only re-check already done at 2026-12-28T04:40:01Z: 3101 health 200; 8022, 8030, and 11434 connect-failed; live count 1 of 9. Provider tests 23 passed. API 180 passed / 1 EACCES. Free-lane 12 passed / 1 missing `piper_tts`. Nothing left for this seat that is internal, reversible, and no-spend: bringing those ports up is a service start, and this pass does not start or restart services. | VPS Scout/root, between jobs: start 8022, 8030, and 11434, then re-check health. Separately fix OVH, AI Horde, NVIDIA NIM, and Requesty before anyone writes 9/9 as live. |
| 21 | Staging runbook live-ready | VPS Scout | DONE (documented only) | `staging-runbook-live-ready-2026-12-27.md` records staging 8030/8022/11434, root deploy steps, and rollback, all documented only and not executed. The 8030 port being down at 2026-12-28T04:40:01Z is a live-state gap, not a runbook edit. Read at 2026-12-28T04:42Z. | None for the runbook. VPS Scout/root: start staging 8030 between jobs and verify `/ready`. No restart now. |
| 22 | SEO staging files | Brand Builder | DONE (staging only) | `Website-Demo-Draft/index-seo-staging.html`, `schema.organization.json-ld`, `sitemap.xml`, and `robots.txt` exist and parse. Host is null, not published. Read at 2026-12-28T04:42:38Z. | None for the staging files. Brand Builder: publish only after owner domain/host approval. No domain purchase. |
| 23 | Handoff bundle | Orchestrator | DONE | `handoff-bundle-internal-2026-12-27.md` exists at 5,841 bytes and 102 lines. It indexes the prep docs and is internal only. Read at 2026-12-28T04:42Z. | None for the document. Later gate owners use the bundle. |
| 24 | Directory approval proof | Orchestrator | DONE | `directory-approval-proof-internal-2026-12-27.md` exists at 4,765 bytes and 100 lines. It is a mock approval flow with no live approval or account creation. Read at 2026-12-28T04:42Z. | None for the mock. Owner: live approval only after real gate evidence. |

---

## 4. Platform Hardening 9/9, every sub-item split (12)

The 12 sub-items expand launch rows 1, 2 to 4, 10, 11, 12, 15, 16, and 20. Cartesia is the only sub-item not already a separate launch row.

| # | Hardening sub-item | Category | Evidence / read-back (UTC) | Exact remaining step |
| --- | --- | --- | --- | --- |
| H1 | Sidecar 8022 live | blocked | 2026-12-28T04:40:01Z: connect-failed, no listener, 0-byte `/tmp/free-lane-8022.log`, no unit file. The 2026-12-27 record says live. | VPS Scout/root: start or install between jobs, then verify `/health`. Do not restart voice. |
| H2 | helix-api 3101 health ok | DONE | 2026-12-28T04:40:01Z: `curl` returned 200 `{"ok":true,"service":"dna-foundry"}`. `systemctl is-active` says active since 2026-12-27 17:47 CET. No restart during this pass. | None. Owner/root: only restart between jobs if a change is approved. |
| H3 | Import route POST `/companies/:companyId/card/import-draft` returns 404 on live process | blocked | 2026-12-27 record: 404 gated. The route is write-only, so this pass did not POST it. `checklist-32-owner-proof.sh` is the root proof path. Partner packet says it needs an owner-only root key and root service restart. | Owner/root: authorize the import proof and provide the root key. Platform Coder runs `checklist-32-owner-proof.sh` between jobs. No POST now. |
| H4 | Stripe 6 payment links live | DONE (recorded) | 2026-12-27 record: approved, tax active, no registrations, 6 links. No credential reads; not retested. Read at 2026-12-28T04:42Z. | None for recording. Owner/Finance: re-test only if needed. No spend. |
| H5 | OVH provider READY pass | blocked | 2026-12-28: `start_task` rejected `ovhcloud-anonymous` as not in list_models. `free-lane/provider_router.json` has `ovh` with null api_base/model. `free-lane/proof/staging-caller.json` has `ovh:unconfigured`. The 2026-12-27 "pass" was not retested. | Owner/admin: register a valid OVH provider id or confirm a supported id. Then re-run the READY check. No secret edits. |
| H6 | AI Horde / NVIDIA NIM / Requesty provider-error | blocked | 2026-12-27 recorded provider-error for all three. Not retested. | Owner/provider admin: clear the provider-errors or remove the providers from launch scope. Then re-run the READY check. |
| H7 | Drive archive 67 MB manifest uploaded; sign-in ended; reconnect pending | owner-or-admin-only | `Drive_Archive_Manifest_20261227.md` is 2,011 bytes. All 12 local candidate paths exist; 10 of 10 hashes pass at 2026-12-28T04:40:59Z to 04:41:07Z. The 67 MB Drive upload is not locally accessible. Sign-in ended; reconnect pending. | Owner: sign into Google Drive, reconnect, and verify the 67 MB archive. No credential reads. |
| H8 | KMS adapter absent; pending owner decision | owner-or-admin-only | `qr-door/KEY-CUSTODY-PLAN.md` and partner packet section 26 record no KMS module or adapter. Pending owner decision. | Owner: select or confirm the KMS adapter, or confirm none. Platform Coder implements only after that decision. No secret edits. |
| H9 | Cartesia UNVERIFIED; do not publish | owner-or-admin-only | Partner packet section 26 and provider health record Cartesia as unverified and do-not-publish. The fail-closed prompt and no-SIP state are recorded. The number is not reproduced here. | Owner: verify the Cartesia number with the provider. Platform Coder records the verified status. No publish until verified. |
| H10 | HubSpot owner Yes tap pending | owner-or-admin-only | `hubspot-prep-internal-2026-12-27.md` and launch checklist row 15 record the owner Yes tap pending on phone for Google 2SV. Contact creation blocked. Do not retry or nag. | Owner: tap Yes on the phone for Google 2SV. Then the owner re-checks contact creation. No contact creation now. |
| H11 | Staging-caller 8030 live | blocked | 2026-12-28T04:40:01Z: connect-failed, no listener. `/tmp/staging-caller-8030.pid` is 109604, not running. `/tmp/staging-caller-8030.log` is 0 bytes. No unit file. The 2026-12-27 record says it was live. | VPS Scout/root: start or install the staging caller between jobs, then verify `/ready`. Do not restart voice. |
| H12 | Ollama 11434 live | blocked | 2026-12-28T04:40:01Z: connect-failed, no listener, no ollama process. No unit file. The 2026-12-27 record says it was live. | VPS Scout/root: start ollama between jobs, then verify `/api/tags` returns qwen3:0.6b. Do not restart voice or the API. |

---

## 5. What was done this turn (agent-doable, internal, reversible, no-spend)

1. **Doc.** Wrote this report at `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch2/3-hardening-remaining.md`. It classifies all 36 items, records evidence, and preserves card nulls.
2. **Backup-verification.** Read the Drive archive manifest and verified the local archive candidates. All 12 listed paths exist. 10 of 10 listed SHA-256 hashes pass, including the 224 MB `openbot` file. The two `autom4te.cache` entries are directories and have no file hash. The manifest is 2,011 bytes. The 67 MB Drive upload itself is not locally accessible, so that part remains owner-verified, not locally verified.
3. **Permission audit.** Found that `/opt/helixmain/repos/OMO/.git` is `750 root:root` and not writable by openbot, so the QR commit and any OMO git write are root-only. Found that `docs/authorization-matrix.md` is `640 root:root` and not readable by openbot; this is why the API Node suite has 1 failure in `genAuthorizationMatrix.mjs`. Found that batch2 is `700 openbot:openbot` and writable. The user is only in group `openbot`, not `adm` or `systemd-journal`, which explains the journal denial.
4. **Read-only log review.** `staging-caller.jsonl` has 23 lines, all 200, last 2026-12-27T22:07:43Z. `staging-caller-test.jsonl` has 24 lines: 22x200, 1x405, 1x414, last 2026-12-28T04:36:59Z. The 405 and 414 are expected POST and overlong-path refusals. The 8030 log is 0 bytes and its PID is dead. `/opt/helixmain/logs` has no files newer than 2026-12-14. Journal access is denied. `systemctl --failed` reports 0 failed units. 3101 is active; 8022, 8030, and 11434 are not listening.
5. **Re-ran read-only tests.** Provider hardening: 23 passed. QR door: 11 passed. Free lane: 12 passed, 1 failed because the test venv lacks `piper_tts`; this is a test-environment gap, not a code failure. API Node suite: 180 passed, 1 failed on the unreadable `docs/authorization-matrix.md`.
6. **Live health read-only check.** 3101 answered. 8022, 8030, and 11434 did not. No restart was attempted.

No existing file was edited. The only repository change is the new untracked report file in batch2. The batch1 directory `hq-pass-2026-12-28` was not overwritten.

---

## 6. Changes, backup, and before/after

- **Before state (2026-12-28T04:42:36Z):** batch2 contained 17 files: `1-tier-matrix-redo.md` and 16 files under `2-prospect-demos/` (INDEX, three package.md, and 12 logos).
- **Backup:** `/var/lib/openbot/OpenBot/Shared/backups/hq-pass-2026-12-28-batch2-pre-3-hardening-20261228T0443Z.tar.gz`, 12,420 bytes. Its listing matches the before file list exactly.
- **After state:** batch2 contains 18 files, adding this report. No before file was modified or removed.
- **Reversal:** delete this new report file to restore the before state. The tar is the before snapshot. The backup is internal and contains no secrets.
- **No hq-pass-2026-12-28 writes:** batch1 was not overwritten.
- **No service restarts:** helix-api, helix-agent-voice, and openbot were only queried, not restarted.
- **No provider secret edits:** no keys, tokens, or credentials were read or changed.

---

## 7. Remaining owner/admin queue

| Owner or role | Exact remaining steps |
| --- | --- |
| Owner/admin | Resolve the OVH provider id or confirm a supported id; clear or remove AI Horde, NVIDIA NIM, and Requesty provider-errors; approve the KMS adapter decision; verify the Cartesia number; tap Yes on phone for Google 2SV; sign into Google Drive and reconnect the 67 MB archive; decide domain/host and approve publishing; approve the signed Receipt QR build if wanted. |
| VPS Scout/root | Start or install 8022 sidecar, 8030 staging caller, and 11434 ollama between jobs; install/supervise units; re-run the 9/9 record. Do not restart voice or the API. |
| Root | Apply the English speech diff and restart `helix-agent-voice` between jobs; commit `qr-door` on the OMO branch without force push; authorize the import proof and provide the root key. |
| Brand Builder | Select the logo lockup and favicon tile; publish SEO/staging files only after owner domain/host approval. |
| Social Operator | Provide per-account results; owner approves G8/go. No claims or account creation. |
| Card Steward | Gate 1 owner approval and confirmer name before any confirmed card. Do not fill card nulls. |
| Platform Coder | Re-run READY checks after owner/admin fixes; run the import proof between jobs; implement KMS key custody only after owner decision; do not edit provider secrets. |

---

## 8. Null preservation on the card

This file does not write to the card and does not fill any null. The card remains `DRAFT` / `UNTRUSTED_DRAFT` / `internal_draft`, with `approval_required: owner`.

| Field | Current value | Status |
| --- | --- | --- |
| confirmed_version | null | not supplied |
| confirmed_hash | null | not supplied |
| confirmed_by | null | not supplied |
| confirmed_at | null | not supplied |
| currency | null | not supplied |
| taxes_and_fees | null | not supplied |
| pricing.public_use | `not_approved` | not approved |
| O-001, O-002, O-003 included | null | not supplied |
| O-001, O-002, O-003 eligibility | null | not supplied |
| O-001, O-002, O-003 excluded | null | not supplied |
| hours H-001 offer_or_service, day_or_date_rule, opens, closes, timezone, seasonal_or_exception_notes | null | not supplied |
| identity.legal_business_name | null | not supplied |
| Q-001 to Q-009 | null / OPEN | owner answers pending |
| B1 to B5 | missing in file | not guessed |

The `1-tier-matrix-redo.md` proposal is separate and remains OWNER-APPROVAL-PENDING. It uses `TBD-owner` for eligibility, overage rate, and upgrade setup delta. It does not write to the card. Elite is not on the card and no Elite price is a fact.

---

## 9. Unchecked or unverified parts

- Journal and current API/service logs are not readable by this seat. The 2026-12-13 `/opt/helixmain/logs` files are stale.
- The 67 MB Drive archive upload is not locally accessible. Only the local manifest and its candidate files/hashes were verified.
- Stripe links, provider READY checks, and the import route were not retested. Stripe and provider checks need credentials or provider-side fixes; the import route is write-only and was not POSTed.
- The free-lane test failure is a missing `piper_tts` module in the contract test venv, not a code failure. The live sidecar, when started, uses `/opt/helixmain/venv`.
- The API Node suite failure is an EACCES permission problem on `docs/authorization-matrix.md`, not a code assertion.
- 8022, 8030, and 11434 are down as of 2026-12-28T04:40:01Z. This report did not restart them.
- The 2026-12-27 9/9 record is retained as history. It is not re-declared as live 9/9 by this report.

---

## 10. Acceptance check

- Every launch item has a category, evidence or file path, a UTC timestamp, and, when open, an exact owner step.
- Every hardening sub-item has the same treatment.
- Completed items were verified by command or file read-back in section 1.
- Remaining items name the owner or admin and the exact step.
- Proposals, including the tier matrix and Elite options, are marked OWNER-APPROVAL-PENDING.
- Card nulls are preserved and not filled.
- No publish, deploy, DNS, outreach, spending, VoiceBit, service restart, live seat or binding change, or credential read was performed.
- The only change is this new report file, backed up before writing and reversible by deletion.

---

## 11. Gap close addendum — 2026-12-28T04:50:41Z

Before: launch checklist agent-doable-now = 2 (rows 8 and 20); owner-or-admin-only = 7; totals DONE 12 / agent-doable-now 2 / owner-or-admin-only 11 / blocked 11.

After: agent-doable-now = 0; owner-or-admin-only = 13; DONE 12 and blocked 11 unchanged. Grand total still 36.

Backup of this file and the dashboard, taken before the edit: `/var/lib/openbot/OpenBot/Shared/backups/hq-pass-2026-12-28-batch2-pre-gapclose-20261228T045041Z/`.

What was tried, and why it stopped:

- Row 8, signed QR commit. The prototype and its 11 passing tests were already on disk. A commit is the only remaining step. At 2026-12-28T04:50:41Z, `stat` on `/opt/helixmain/repos/OMO/.git` was `drwxr-x--- root:root`, and `test -w` failed. The `qr-door` directory is writable by this seat, which does not grant a commit. No `sudo`, no restart, no push.
- Row 20, live hardening 9/9. The read-only re-check was already logged in section 1. The remaining work is starting ports 8022, 8030, and 11434 and fixing providers. This pass does not start or restart services. No second health probe was required to reclassify.

Nothing in either row was left as agent-doable-now.
