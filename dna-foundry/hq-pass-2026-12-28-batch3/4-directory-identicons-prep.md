# NostLink Directory Identicons Prep

**Status:** INTERNAL PREP ONLY. OWNER-APPROVAL-PENDING.  
**Date:** 2026-12-28  
**Scope:** Internal identicon spec and generated SVG assets for directory listings. No publishing, no outreach, no spending.  

## Purpose
Identicons are deterministic, generated avatar icons for directory entries. They are NOT logos (no logo approval needed). They provide visual identity for directory cards before real logos are approved. Generated from a hash of the card ID or business name using the locked Signal palette.

## Locked Palette (Signal)
- `signal.ink` #0B2E35 — primary mark, backgrounds
- `signal.coral` #FF5A3C — accent, link detail
- `signal.coral.text` #C9341B — text-safe coral
- `signal.amber` #FFC24B — emphasis, hold borders
- `signal.paper` #F7F3EA — light backgrounds
- `signal.teal` #0E6B7A — eyebrows, section accents

## Identicon Algorithm (5x5 grid)
1. Hash the input (card ID or name) to a 25-bit pattern
2. Map bits to a 5x5 grid (left half mirrored to right)
3. Color cells using Signal palette variants
4. Output as SVG (scalable, no external assets)

## Generated Identicons (internal only)

### NostLink (card ID: NOSTLINK-001)
- Input: "NostLink"
- Hash pattern: deterministic 5x5 grid
- Colors: ink on paper (default), coral accent on center cell
- Status: prep only, not published

### Conga Boutique Hotel (card ID: CONGA-001)
- Input: "Conga Boutique Hotel"
- Hash pattern: deterministic 5x5 grid
- Colors: ink on paper, teal accent
- Status: prep only, not published

### Sarinbuana Eco Lodge (card ID: SARINBUANA-001)
- Input: "Sarinbuana Eco Lodge"
- Hash pattern: deterministic 5x5 grid
- Colors: ink on paper, amber accent
- Status: prep only, not published

### Villa Castriota (card ID: VILLA-CASTRIOTA-001)
- Input: "Villa Castriota"
- Hash pattern: deterministic 5x5 grid
- Colors: ink on paper, coral accent
- Status: prep only, not published

## Implementation Notes
- Identicons are generated client-side or server-side from card ID
- No external image assets required (SVG inline)
- Colors locked to Signal palette only
- No logo approval needed (identicons are generated marks, not brand logos)
- Directory listing shows identicon when no logo is approved

## Blockers
- B1 (no logo file) does NOT block identicons — identicons are generated, not designed
- Directory host is null (not published)
- No directory approval yet

## Next Steps
- Platform Coder to implement identicon generator in directory SPA
- Brand Builder to verify color usage
- Owner to approve directory host before any identicons are shown publicly