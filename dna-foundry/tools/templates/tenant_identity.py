"""Canonical per-tenant identity lookup for ALL NostLink generators.

Owner rule 2026-12-30: one universal template, every value per client.
A generator must NEVER hard-code an npub/phone/name or fall back to
NostLink values for another tenant. Missing tenant -> raise (fail build).

Registry source order: $NOSTLINK_IDENTITY_REGISTRY,
/opt/helixmain/identity/registry-public.json (Contabo),
~/workspace/nostlink-templates/identity-registry-public.json (mirror).
Public registry only: npubs/pubkeys/doors. Private keys never here.
"""
import json, os, pathlib, urllib.parse

_CANDIDATES = [
    os.environ.get("NOSTLINK_IDENTITY_REGISTRY", ""),
    "/opt/helixmain/identity/registry-public.json",
    str(pathlib.Path.home() / "workspace/nostlink-templates/identity-registry-public.json"),
]
_REG = None

def registry() -> dict:
    global _REG
    if _REG is None:
        for p in _CANDIDATES:
            if p and pathlib.Path(p).exists():
                _REG = json.load(open(p)); break
        else:
            raise SystemExit("FAIL: identity registry not found; refusing to build with shared/default identity")
    return _REG

def agent(slug: str) -> dict:
    a = registry().get("agents", {}).get(slug)
    if not a or not a.get("npub"):
        raise SystemExit(f"FAIL: no minted identity for tenant '{slug}'; mint first, never reuse another agent's npub")
    return a

def tenant_npub(slug: str) -> str:
    return agent(slug)["npub"]

def tenant_doors(slug: str) -> dict:
    return agent(slug)["doors"]

def caller_url(slug: str, name: str = "") -> str:
    a = agent(slug)
    return (f"https://caller.nostlink.duckdns.org/?npub={a['npub']}&company={slug}"
            f"&name={urllib.parse.quote(name or a['name'])}&auto=1")

def phone_url(slug: str) -> str:
    return f"https://phone.nostlink.duckdns.org/?company={slug}&npub={tenant_npub(slug)}"

def mesh_url(slug: str) -> str:
    return f"https://mesh.nostlink.duckdns.org/?company={slug}&npub={tenant_npub(slug)}"

RELAY = "wss://relay.nostlink.duckdns.org"  # shared infrastructure, legitimately identical

# --- Roster: ALWAYS derived from the registry, never hard-coded in a
# generator/renderer/QA script (2026-12-30). Minting a tenant in the
# registry is the only step needed for it to appear everywhere.
PLATFORM_SLUG = "nostlink"  # the platform tenant itself, not a roster

def agents(exclude=()) -> dict:
    """All registry agents in registry order, minus `exclude` slugs."""
    return {s: a for s, a in registry().get("agents", {}).items()
            if s not in exclude}

def slugs(exclude=()) -> list:
    return list(agents(exclude))

def demo_agents() -> dict:
    """Every tenant except the platform tenant (demo/client roster)."""
    return agents(exclude=(PLATFORM_SLUG,))

def demo_companies() -> list:
    """(slug, bookslug, name) per demo tenant, registry order.

    bookslug == slug: the legacy per-company book slug (only ever
    differed for one tenant) was unpacked but never used by the book
    generators, so it is not carried in the registry.
    """
    return [(s, s, a["name"]) for s, a in demo_agents().items()]

def agent_by_name(name: str):
    """(slug, agent) for an exact registry display name, else (None, None)."""
    for s, a in agents().items():
        if a.get("name") == name:
            return s, a
    return None, None

def tenant_palette(slug: str):
    """Extracted DNA palette from the registry, or None if not extracted."""
    return agent(slug).get("palette")

# --- Palette: tenant CARD agent.palette is the source of truth (2026-12-30).
# Generators derive CSS vars from THAT tenant's palette. Null palette ->
# neutral grayscale + pending flag, NEVER the NostLink palette (except the
# nostlink tenant itself, whose registry palette IS its own).
import colorsys as _colorsys, re as _re

_HEX = _re.compile(r"^#[0-9a-fA-F]{6}$")
NEUTRAL_PALETTE_VARS = {
    "ink": "#232323", "coral": "#595959", "amber": "#a6a6a6",
    "paper": "#f5f5f5", "paper2": "#e8e8e8", "desk": "#161616",
    "desk2": "#232323", "cream": "#f5f5f5", "muted": "#737373",
}

def _card_candidates(slug: str):
    home = pathlib.Path.home()
    dirs = [os.environ.get("NOSTLINK_CARD_DIR", ""),
            "/opt/helixmain/companies",
            str(home / "workspace/nostlink-full-extraction/out"),
            str(home / "workspace/nostlink-templates/cards")]
    for d in dirs:
        if d:
            yield pathlib.Path(d) / slug / "card.json"
            yield pathlib.Path(d) / f"{slug}.json"

def tenant_palette_card(slug: str):
    """Palette from the tenant's CARD (agent.palette) via the synced card
    cache; registry palette as fallback; None if neither (palette pending).
    An explicit null in the CARD stays null — it is NOT filled from a stale
    registry value for demo tenants. (nostlink's card carries no agent
    block, so its own registry palette applies.)"""
    for p in _card_candidates(slug):
        try:
            if p.exists():
                card = json.load(open(p))
                agent_block = card.get("agent")
                if isinstance(agent_block, dict) and "palette" in agent_block:
                    pal = agent_block.get("palette")
                    if pal:
                        clean = [c.lower() for c in pal
                                 if isinstance(c, str) and _HEX.match(c)]
                        return clean or None
                    return None  # explicit null stays null
        except Exception:
            continue
    pal = agent(slug).get("palette")
    if pal:
        return [c.lower() for c in pal if isinstance(c, str) and _HEX.match(c)] or None
    return None

def _rgb(hexc):
    return tuple(int(hexc[i:i+2], 16) for i in (1, 3, 5))

def _hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(c))) for c in rgb)

def _lum(hexc):
    def f(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (f(c) for c in _rgb(hexc))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b

def _contrast(a, b):
    la, lb = _lum(a), _lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)

def _sat(hexc):
    r, g, b = (c / 255 for c in _rgb(hexc))
    return _colorsys.rgb_to_hsv(r, g, b)[1]

def _hue(hexc):
    r, g, b = (c / 255 for c in _rgb(hexc))
    return _colorsys.rgb_to_hsv(r, g, b)[0]

def _mix(hexc, other, frac):
    """frac of `other` mixed into hexc."""
    return _hex(tuple(a + (b - a) * frac
                      for a, b in zip(_rgb(hexc), _rgb(other))))

def _darken_until(hexc, against, ratio):
    out = hexc
    for _ in range(40):
        if _contrast(out, against) >= ratio:
            break
        out = _mix(out, "#000000", 0.12)
    return out

def _lighten_until(hexc, against, ratio):
    out = hexc
    for _ in range(40):
        if _contrast(out, against) >= ratio:
            break
        out = _mix(out, "#ffffff", 0.12)
    return out

def palette_vars(slug: str = None, palette=None) -> dict:
    """CSS var values derived from a tenant palette.

    ink = darkest, coral/accent = most saturated (darkened only as needed
    for contrast on paper / under white button text), amber/accent2 =
    next distinct-hue saturated colour (lightened for use on ink),
    paper = lightest if near-white else a near-white tint of it.
    Null palette -> neutral grayscale, pending=True. Exact palette hexes
    are preserved under pal_1..pal_n so the tenant's own colours are
    present verbatim in the output.
    """
    pal = palette if palette is not None else (
        tenant_palette_card(slug) if slug else None)
    if not pal:
        out = dict(NEUTRAL_PALETTE_VARS)
        out.update({"accent": out["coral"], "accent2": out["amber"],
                    "pending": True, "palette": None})
        return out
    pal = [c.lower() for c in pal if isinstance(c, str) and _HEX.match(c)]
    if not pal:
        return palette_vars(palette=None)
    ink = min(pal, key=_lum)
    if _contrast(ink, "#ffffff") < 7:
        ink = _darken_until(ink, "#ffffff", 7)
    lightest = max(pal, key=_lum)
    paper = lightest if _lum(lightest) > 0.72 else _mix(lightest, "#ffffff", 0.9)
    # Accent scoring: saturation, earlier (more prominent) palette entries
    # preferred, known CMS-default swatches deprioritised (they are platform
    # defaults in claims, not brand colours), ink excluded when possible.
    _generic = {"#116dff", "#1a73e8", "#0f2ccf", "#2f5dff",
                "#00d084", "#7bdcb5", "#0693e3", "#abb8c3"}
    def _score(i_c):
        i, c = i_c
        return _sat(c) - 0.01 * i - (0.5 if c in _generic else 0)
    ranked = [c for _, c in sorted(enumerate(pal), key=_score, reverse=True)]
    accent_candidates = [c for c in ranked if c != min(pal, key=_lum)] or ranked
    accent_src = accent_candidates[0]
    by_sat = ranked
    accent = _darken_until(accent_src, paper, 3.2)
    accent = _darken_until(accent, "#ffffff", 3.2)
    accent2_src = None
    for c in sorted(by_sat, key=lambda c: c in _generic):
        if c in (accent_src, min(pal, key=_lum)):
            continue
        if min(abs(_hue(c) - _hue(accent_src)),
               1 - abs(_hue(c) - _hue(accent_src))) > 0.08 and _sat(c) > 0.08 and _lum(c) < 0.72 \
                and _lum(c) > _lum(ink):
            accent2_src = c
            break
    if accent2_src is None:
        accent2_src = max(pal, key=_lum) if len(pal) > 1 else accent_src
    amber = _lighten_until(accent2_src, ink, 3.2)
    out = {
        "ink": ink, "coral": accent, "amber": amber, "paper": paper,
        "paper2": _mix(paper, ink, 0.08), "desk": _mix(ink, "#000000", 0.35),
        "desk2": ink, "cream": paper, "muted": _mix(paper, ink, 0.45),
        "accent": accent, "accent2": amber,
        "pending": False, "palette": pal,
    }
    for i, c in enumerate(pal, 1):
        out[f"pal_{i}"] = c
    return out

def palette_css_vars(slug: str = None, palette=None) -> str:
    """--ink/--coral/--amber/--paper/... declarations for a :root rule."""
    v = palette_vars(slug, palette)
    keys = ["ink", "paper", "paper2", "coral", "amber",
            "desk", "desk2", "cream", "muted"]
    parts = [f"--{k}:{v[k]}" for k in keys]
    parts += [f"--pal-{i}:{c}" for i, c in enumerate(v["palette"] or [], 1)]
    return ";".join(parts) + ";"
