# NostLink template registry (canonical, locked 2026-12-30)
Answer to owner: templates existed but scattered/unversioned, generators hard-coded shared npubs.
Now: registry.json declares every surface template + required CARD/DNA inputs; templates/*.md specs;
tenant_identity.py is the ONLY identity lookup generators may use (fail build if tenant unminted);
qa/qa_tenant_isolation.py gate fails cross-tenant npub/phone or hard-coded npub in generators.
Homes: this dir (workspace mirror) + agent-voice repo templates-registry/ (versioned). CARD schema: card-protocol repo.
Generators patched 2026-12-30: build.py, build2.py, build_landing.py, build_tour.py, build_scorecard.py,
company_doors.py, pipeline.py — shared voice/mesh npubs removed, doors carry own npub.
Still unversioned: nostlink-full-extraction + lead-package-conga generators (local workspace only) — move into repo next.
Palette-per-tenant (2026-12-30): CARD agent.palette is source of truth; tenant_identity.tenant_palette_card()/palette_vars()/palette_css_vars() derive CSS vars for book/tour/scorecard/doors/landing. Null palette (villa-castriota, master-vacation-homes, orlando-short-term-rentals, villas-at-fortune-place) -> neutral grayscale + palette-pending note, never NostLink hexes. Registry palettes synced from CARDs.
