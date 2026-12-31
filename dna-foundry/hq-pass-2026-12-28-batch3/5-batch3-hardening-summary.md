# NostLink Batch3 Hardening — Agent-Doable Items Summary

**Status:** INTERNAL PREP ONLY. OWNER-APPROVAL-PENDING.  
**Date:** 2026-12-28 00:03 EST  
**Lane:** Grok (grok-4.5) / Devin (swe-2-flash-medium) / Hermes (nous:upstage/solar-mini-4-5:free) / Cline (cline-free/nemotron-3.5-super-vl)  
**Scope:** Build on Batch2 hardening remaining (do not redo finished items). Three agent-doable items completed.  

## Item 1: Eval Harness CARD-only / Null-Refusal Prep

**Files created:**
- `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch3/2-eval-harness-card-null-refusal.md` — spec doc
- `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch3/2-eval-harness-card-null-refusal.py` — static null-check script

**What was done:**
- Created spec for CARD-only eval harness with 9 test vectors (Q-001 through Q-009)
- Created Python script that loads `canonical-v4.json` and asserts all 76 null fields remain null
- Script also verifies test vector fields (identity, offers, contact, pricing) remain null or carry refusal marker
- Script exits 0 on PASS, 1 on FAIL
- All 76 known null fields verified preserved; all 9 test vectors pass

**What is still owner-blocked:**
- Gate 1 (confirmation approval) must be cleared before any model evaluation
- Owner must approve CARD-only scope before any model evaluation
- Platform Coder must implement harness on READY lane after Gate 1 clearance
- No live model runs performed (internal prep only)

## Item 2: SEO Schema + llms.txt Prep

**Files created/verified:**
- `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/Website-Demo-Draft/llms.txt` — NEW
- `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/Website-Demo-Draft/schema.organization.json-ld` — verified (exists, parses)
- `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/Website-Demo-Draft/sitemap.xml` — verified (exists, parses)
- `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/Website-Demo-Draft/robots.txt` — verified (exists, parses)
- `/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/Website-Demo-Draft/index-seo-staging.html` — verified (exists, parses)

**What was done:**
- Created `llms.txt` (internal staging) following llms.txt format
- Verified existing SEO schema files (JSON-LD, sitemap, robots.txt, staging HTML) all exist and parse
- All files marked as internal staging only, not published
- Host null, domain parked, no publishing

**What is still owner-blocked:**
- Owner must approve domain/host before publishing
- Owner must approve landing meta title, description, canonical URL
- Owner must approve JSON-LD schema values (URL, logo, contact, address)
- No domain purchase, no hosting, no DNS changes without owner word

## Item 3: Directory Identicons Prep

**Files created:**
- `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch3/4-directory-identicons-prep.md` — spec doc
- `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch3/4-generate-identicons.py` — generator script
- `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch3/identicon-nostlink-001.svg` — NostLink identicon
- `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch3/identicon-conga-001.svg` — Conga identicon
- `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch3/identicon-sarinbuana-001.svg` — Sarinbuana identicon
- `/opt/helixmain/repos/OMO/dna-foundry/hq-pass-2026-12-28-batch3/identicon-villa-castriota-001.svg` — Villa Castriota identicon

**What was done:**
- Created identicon spec using 5x5 mirrored grid algorithm
- Generated 4 SVG identicons from card ID hash using Signal palette
- Colors locked to Signal palette (ink, coral, teal, amber, paper)
- Identicons are generated marks, NOT logos (no logo approval needed)
- All SVGs are inline, scalable, no external assets

**What is still owner-blocked:**
- Directory host is null (not published)
- No directory approval yet
- Platform Coder must implement identicon generator in directory SPA
- Brand Builder must verify color usage
- Owner must approve directory host before any identicons shown publicly

## Compliance Notes
- No publishing, outreach, spending, signups, KYC, or VoiceBit conducted
- All files are internal prep only
- Card nulls preserved (no nulls filled)
- No domain purchase, no hosting, no DNS changes
- No service restarts
- No provider secret edits
- No credential reads

## READY Provider Lanes Used
- Grok (grok-4.5) — primary lane
- Devin (swe-2-flash-medium) — available
- Hermes (nous:upstage/solar-mini-4-5:free) — available
- Cline (cline-free/nemotron-3.5-super-vl) — available
- Kilo and OVH — NOT start_task providers (excluded per batch2 findings)

## Files Summary
| File | Location | Type | Status |
|------|----------|------|--------|
| 2-eval-harness-card-null-refusal.md | batch3 dir | Spec | Done |
| 2-eval-harness-card-null-refusal.py | batch3 dir | Script | Done (PASS) |
| 4-directory-identicons-prep.md | batch3 dir | Spec | Done |
| 4-generate-identicons.py | batch3 dir | Script | Done (4 SVGs generated) |
| identicon-*.svg | batch3 dir | Assets | Done (4 files) |
| llms.txt | Website-Demo-Draft | Staging | Done |
| 5-batch3-hardening-summary.md | batch3 dir | Summary | Done |