"""Deterministic DNA book renderer: CARD -> public/private flipbook HTML.

Owner rule 2027-01-01: book is a render, not agent creation. One template
(book-template.html), every value from THAT tenant's CARD + minted identity
(tenant_identity). Missing tenant/name/npub FAILS. Null price stays null
(rendered as no price, never invented). Public book = customer-facing only;
private book adds claims/provenance and must stay off the public webroot.
"""
import argparse, html, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "templates"))
import tenant_identity as ti  # noqa: E402

def esc(v): return html.escape(str(v), quote=True)

def _page(title, body, cls=""):
    return f'<section class="page {cls}" data-title="{esc(title)}"><h2>{esc(title)}</h2>{body}</section>'

def _kv(pairs):
    rows = "".join(f"<tr><th>{esc(k)}</th><td>{esc(v)}</td></tr>" for k, v in pairs if v not in (None, "", []))
    return f"<table>{rows}</table>" if rows else "<p>Not published yet.</p>"

def render_book(card: dict, slug: str, claims: dict | None = None, private: bool = False) -> str:
    ident = card.get("identity") or {}
    name = ident.get("name")
    if not slug or not name:
        raise SystemExit("FAIL: slug and identity.name required; refusing anonymous book")
    npub = ti.tenant_npub(slug)  # fail-closed: no minted identity, no book
    card_npub = ((card.get("doors") or {}).get("identity") or {}).get("npub")
    if card_npub and card_npub != npub:
        raise SystemExit(f"FAIL: CARD npub != registry npub for '{slug}'; refusing cross-tenant book")
    palette = ti.tenant_palette_card(slug)
    vars_ = ti.palette_vars(slug, palette)
    if not vars_:
        vars_ = dict(ti.NEUTRAL_PALETTE_VARS)
    css_vars = ";".join(f"--{k}:{v}" for k, v in vars_.items())
    palette_pending = "" if palette else '<p class="pending">Palette pending extraction.</p>'
    swatches = "".join(f'<span class="sw" style="background:{esc(c)}" title="{esc(c)}"></span>' for c in (palette or []))

    offers = []
    for o in card.get("offerings") or []:
        price = o.get("price")
        price_html = f'<span class="price">{esc(price)}</span>' if price is not None else ""
        offers.append(f'<li>{esc(o.get("name",""))} {price_html}</li>')
    offers_html = f"<ul>{''.join(offers)}</ul>" if offers else "<p>Offerings not published yet.</p>"

    proof = (card.get("proof") or {}).get("reviews") or {}
    score_rows = [(s.get("source"), f"{s.get('rating')} ({s.get('count')} reviews)")
                  for s in proof.get("sources") or [] if s.get("rating") is not None]
    score_html = _kv(score_rows) if score_rows else "<p>Review scorecard pending.</p>"

    doors = [("Talk to our agent", ti.caller_url(slug, name)),
             ("Agent phone page", ti.phone_url(slug)),
             ("Mesh", ti.mesh_url(slug))]
    if ident.get("website"): doors.append(("Website", ident["website"]))
    doors_html = "<ul>" + "".join(
        f'<li><a href="{esc(u)}">{esc(label)}</a></li>' for label, u in doors) + "</ul>"

    pages = [
        _page(name, f'<p class="cat">{esc(ident.get("category",""))}</p>'
                    f'<p>{esc(ident.get("description",""))}</p>', "cover"),
        _page("Identity", _kv([("Name", name), ("Category", ident.get("category")),
                               ("Address", ident.get("address")), ("Phone", ident.get("phone")),
                               ("Email", ident.get("email")), ("Website", ident.get("website"))])),
        _page("Colour palette", f'<div class="swatches">{swatches}</div>{palette_pending}'),
        _page("Offers & services", offers_html),
        _page("Review scorecard", score_html),
        _page("Open doors", doors_html + f'<p class="npub">{esc(npub)}</p>'),
        _page("Business card", _kv([("Card version", card.get("version")),
                                    ("Card hash", card.get("hash")),
                                    ("Status", card.get("status"))])),
    ]
    if private:
        cl = (claims or {}).get("claims") or []
        by_field = {}
        for c in cl: by_field[c.get("field", "?")] = by_field.get(c.get("field", "?"), 0) + 1
        pages.append(_page("Private: claims provenance",
                           _kv(sorted(by_field.items())) +
                           f"<p>{len(cl)} claims. Private book — never publish.</p>", "private"))
    contents = "".join(f'<li>{esc(p.split(chr(34))[3])}</li>' for p in pages)
    tpl = (HERE / "book-template.html").read_text()
    return (tpl.replace("{{TITLE}}", esc(name)).replace("{{CSS_VARS}}", css_vars)
               .replace("{{CONTENTS}}", contents).replace("{{PAGES}}", "\n".join(pages))
               .replace("{{SLUG}}", esc(slug)).replace("{{NPUB}}", esc(npub)))

def render_company(slug: str, card_path, claims_path=None, out_dir=None) -> dict:
    card = json.loads(pathlib.Path(card_path).read_text())
    claims = json.loads(pathlib.Path(claims_path).read_text()) if claims_path else None
    out = pathlib.Path(out_dir or "."); out.mkdir(parents=True, exist_ok=True)
    pub, priv = out / "book.html", out / "client-book.html"
    pub.write_text(render_book(card, slug, claims, private=False))
    priv.write_text(render_book(card, slug, claims, private=True))
    return {"slug": slug, "public": str(pub), "private": str(priv),
            "card_hash": card.get("hash"), "version": card.get("version")}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Render DNA book from CARD (deterministic)")
    ap.add_argument("--slug", required=True); ap.add_argument("--card", required=True)
    ap.add_argument("--claims"); ap.add_argument("--out", default=".")
    a = ap.parse_args()
    print(json.dumps(render_company(a.slug, a.card, a.claims, a.out), indent=1))
