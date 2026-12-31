# C — Publish Prep Checklist (NostLink)

Date: 2026-12-28
Lane: Devin (working named lane). OpenCode at 127.0.0.1:4096 failed READY (connection refused 2026-12-28T02:58:59Z). Kilo is not a start_task provider id, so this package ran on Devin.

Scope: staging and prep assets only. Nothing here is public.

## What this package contains

- `logos/logo-paper.svg` — full lockup (mark + "NostLink" wordmark) on paper `#F7F3EA`. Ink `#0B2E35` wordmark, "Link" in text-safe coral `#C9341B` (raw coral `#FF5A3C` is reserved for the connecting stroke, never small text).
- `logos/logo-ink-header.svg` — same lockup for an ink header. Transparent background, paper dots and wordmark, "Link" in amber `#FFC24B`, coral stroke.
- `logos/favicon-tile.svg` — 32x32 ink tile, paper dots, coral stroke. Matches the direction already in `site-staging/static/favicon.svg`.
- `logos/mark-only.svg` — mark without wordmark, for avatars and tight spaces.

Mark direction in all variants: two paper dots joined by a coral stroke, wordmark beside the mark.

Palette used: ink `#0B2E35`, coral `#FF5A3C`, text-safe coral `#C9341B`, amber `#FFC24B`, paper `#F7F3EA`, teal `#0E6B7A` (teal reserved, not used in these assets).

## Staging state (verified, not changed)

- Staging already exists at `/opt/helixmain/repos/OMO/dna-foundry/site-staging/`. It is not a public URL. This package did not modify it.
- Hugo source `/opt/helixmain/repos/OMO/site` is not writable and still carries OMO / helixmain user-facing copy. It was not edited.
- `/opt/helixmain/caller-site` was not touched.

## Before anything goes public (owner gates, all still open)

- [ ] Owner approval to publish at all.
- [ ] Owner DNS approval for hostnames. Hostnames stay as-is until then.
- [ ] Replace or retire OMO / helixmain user-facing copy in the Hugo source path (blocked: source not writable from this lane).
- [ ] Content review: no invented customers, metrics, or testimonials may ship. Anything unverified stays null.
- [ ] Logo sign-off: pick paper vs ink-header lockup and confirm favicon tile against `site-staging/static/favicon.svg`.
- [ ] Confirm staging renders correctly before any deploy step.

## Hard rules carried into this package

- Do not edit the Hugo site or `/opt/helixmain/caller-site`.
- Do not overwrite `site-staging`.
- No publish, deploy, DNS change, service restart, spend, or outreach from this package.
- Push only on Justin's explicit word.

PUBLISH: NOT DONE
