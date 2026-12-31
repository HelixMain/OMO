# B-seat-remap — 2026-12-28 — internal, not published

**Bottom line:** every invalid Gemini slot and every expired native lane remaps to the fallback lane Kilo. No live seat binding was changed — no seat binding file exists in this repo, so all remaps are PROPOSED and UNVERIFIED.

## Fallback lane (remap target)

| Field | Value |
| --- | --- |
| Lane | Kilo |
| Custom provider id | `kilo-free-agent` |
| Model | `kilo-auto/free` |

## Invalid seats — remap FROM

| Seat | Reason observed | Status 2026-12-28 |
| --- | --- | --- |
| `gemini-lite` | HTTP 400 invalid API key on 2026-12-28 | invalid |
| `gemini-lite2` | HTTP 400 invalid API key on 2026-12-28 | invalid |
| `gemini-slot-1` | HTTP 400 invalid API key on 2026-12-28 | invalid |
| `gemini-slot-2` | HTTP 400 invalid API key on 2026-12-28 | invalid |
| `gemini-slot-3` | HTTP 400 invalid API key on 2026-12-28 | invalid |
| `gemini-slot-4` | HTTP 400 invalid API key on 2026-12-28 | invalid |
| `gemini-slot-5` | HTTP 400 invalid API key on 2026-12-28 | invalid |
| `gemini-slot-6` | HTTP 400 invalid API key on 2026-12-28 | invalid |
| `gemini-slot-7` | HTTP 400 invalid API key on 2026-12-28 | invalid |
| `gemini-slot-8` | HTTP 400 invalid API key on 2026-12-28 | invalid |
| `gemini-slot-9` | HTTP 400 invalid API key on 2026-12-28 | invalid |
| `gemini-slot-10` | HTTP 400 invalid API key on 2026-12-28 | invalid |
| `gemini-slot-11` | HTTP 400 invalid API key on 2026-12-28 | invalid |
| `gemini-slot-12` | HTTP 400 invalid API key on 2026-12-28 | invalid |
| `gemini-slot-13` | HTTP 400 invalid API key on 2026-12-28 | invalid |
| OpenCode `http://127.0.0.1:4096` | connection refused at 2026-12-28T02:58:59Z | expired |
| OpenRouter vault | remaining was 0 | expired |
| Cursor account `a7466a5d5ebf223e5` | plan-used-up | expired |

## Seat remap table

| Invalid seat | Remap target provider id | Remap model | Seat remap status | Blocker | Exact file or API that would change |
| --- | --- | --- | --- | --- | --- |
| `gemini-lite` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| `gemini-lite2` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| `gemini-slot-1` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| `gemini-slot-2` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| `gemini-slot-3` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| `gemini-slot-4` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| `gemini-slot-5` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| `gemini-slot-6` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| `gemini-slot-7` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| `gemini-slot-8` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| `gemini-slot-9` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| `gemini-slot-10` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| `gemini-slot-11` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| `gemini-slot-12` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| `gemini-slot-13` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| OpenCode `http://127.0.0.1:4096` | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| OpenRouter vault (remaining 0) | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |
| Cursor account `a7466a5d5ebf223e5` (plan-used-up) | `kilo-free-agent` | `kilo-auto/free` | PROPOSED / UNVERIFIED | no live seat binding file in repo; cannot change a live binding | seat binding registry (not found in repo) |

## Working lanes that may be named

| Lane | Model / account | Notes |
| --- | --- | --- |
| grok | `grok-4.5`, `grok-4.7` | proven |
| kilo | `kilo-free-agent` / `kilo-auto/free` | fallback lane |
| ovhcloud-anonymous | catalog only | |
| hermes | `nous:upstage/solar-mini-4-5:free` | |
| devin | `swe-2-flash-medium` | |
| cline | `cline-free/nemotron-3.5-super-vl` | |
| ChatGPT | account `albinojalayna` only | |

## Prohibited seats (do not use)

- `gemini-lite`, `gemini-lite2`, `gemini-slot-1` through `gemini-slot-13` — HTTP 400 invalid API key on 2026-12-28
- OpenCode at `http://127.0.0.1:4096` — connection refused at 2026-12-28T02:58:59Z
- OpenRouter vault — remaining was 0
- Cursor account `a7466a5d5ebf223e5` — plan-used-up

## Verification status

- No READY proof was run: no live seat binding exists in this repo to change, and no seat-binding API was reachable to verify against.
- All seat remaps above are UNVERIFIED.
- No provider secret fields were edited. No keys were rotated.
