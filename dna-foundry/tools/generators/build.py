#!/usr/bin/env python3
import json, html, pathlib, collections, hashlib, re, shutil, urllib.parse
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path.home()/'workspace/nostlink-templates'))
from tenant_identity import tenant_npub, caller_url, phone_url, mesh_url, agent as tenant_agent, demo_companies
ROOT=pathlib.Path.home()/"workspace/nostlink-full-extraction"
TMPL=(ROOT/"book-template.html").read_text()
BUNDLES={}
for f in pathlib.Path("/tmp/nostlink-full/bundles").glob("*.json"):
    d=json.load(open(f))["public_view"]; BUNDLES[d["identity"]["name"]]=d
# Roster from identity registry (excl. platform tenant); never hard-code tenants here.
COMPANIES=demo_companies()  # [(slug, bookslug, name)] registry order
def esc(x): return html.escape("" if x is None else str(x))
def uniq(v):
    out=[]
    for x in v:
        s=x if isinstance(x,str) else json.dumps(x,sort_keys=True)
        if s not in out: out.append(s)
    return out
def txt(v):
    if isinstance(v,dict):
        for k in ("text","name","service","statement","alt","url","color","category","tone"):
            if v.get(k): return str(v[k])
        return ", ".join(f"{k}: {v[k]}" for k in v if v[k] not in (None,"",[],{}))[:300]
    return str(v)
report={}
for slug,bookslug,name in COMPANIES:
    if name not in BUNDLES:
        print('skip (no bundle yet):',slug); continue
    bundle=BUNDLES[name]; ident=bundle["identity"]
    ex=ROOT/"extracts"/slug
    claims=[]
    if (ex/"claims.json").exists():
        c=json.load(open(ex/"claims.json")); claims=c if isinstance(c,list) else c.get("claims",[])
    by=collections.defaultdict(list)
    for cl in claims: by[cl["field"]].append(cl["value"])
    def vals(f,n=14): return uniq([txt(v) for v in by.get(f,[]) if txt(v).strip()])[:n]
    def first(f,default=None):
        v=vals(f,1); return v[0] if v else default
    palette=[]
    for v in by.get("visual.palette_candidate",[]):
        col=v.get("color") if isinstance(v,dict) else v
        if isinstance(col,str) and re.fullmatch(r"#[0-9a-fA-F]{3,8}",col) and col.lower() not in [p.lower() for p in palette]:
            palette.append(col)
    palette=palette[:10]
    og=first("visual.og_image"); logo=first("visual.logo") or first("visual.logo_candidate")
    desc=first("identity.og_description") or first("identity.description") or ident.get("tagline")
    _a=by.get("identity.address",[None])[0]
    addr=(", ".join(str(_a[k]) for k in ("streetAddress","addressLocality","addressRegion","postalCode","addressCountry") if isinstance(_a,dict) and _a.get(k)) if isinstance(_a,dict) else _a) or ident.get("location")
    phone=first("identity.phone") or ident.get("phone"); email=first("identity.email") or ident.get("email")
    website=ident.get("website"); category=ident.get("category") or first("taxonomy.category")
    headings=vals("brand.headings",18); offers=[o for o in vals("offers.items",30) if not o.strip().endswith("?")][:16]; services=vals("services.items",12)
    bundle_off=[o.get("name") for o in bundle.get("offerings",[]) if o.get("name") and o["name"]!="Demo DNA book"]
    offers=list(dict.fromkeys(bundle_off+offers))[:16]
    social=vals("doors.social",10)+vals("doors.booking",6); knows=vals("brand.knows_about",12)
    images=[v for v in by.get("visual.image_alt",[]) if isinstance(v,dict) and v.get("src")]
    seen=set(); imgs=[]
    for im in images:
        if im["src"] not in seen: seen.add(im["src"]); imgs.append(im)
    imgs=imgs[:8]
    voice=by.get("voice.tone",[{}])[0]
    tones=", ".join(voice.get("tones",[])) if isinstance(voice,dict) else str(voice)
    # pages
    def page(title,body,dark=False):
        return f'<section data-name="{esc(title)}"{" data-dark=1" if dark else ""}><div class="pg{" cover" if dark else ""}">{body}</div></section>'
    def head(no,lb): return f'<div class="runhead"><span>{esc(name)} DNA</span><span>Brand Portfolio</span></div><div class="sec"><span class="no">{no}</span><span class="lb">{esc(lb)}</span></div>'
    def traits(items):
        return '<div class="traits" style="margin-top:calc(var(--u)*1.6)">'+''.join(
            f'<div class="trait"><h3>{esc(k)}</h3><p>{esc(v) if v else "null — not extracted / not owner-confirmed"}</p></div>' for k,v in items)+'</div>'
    def lst(items,empty="null — none extracted; owner confirmation needed"):
        if not items: return f'<p class="lede" style="margin-top:calc(var(--u)*1.6)">{empty}</p>'
        return '<div class="traits" style="margin-top:calc(var(--u)*1.4)">'+''.join(f'<div class="trait"><p>{esc(i)[:260]}</p></div>' for i in items)+'</div>'
    cover_img=""
    pages=[]
    pages.append(page("Cover",f'<div class="top"><span>{esc(name)} DNA</span><span>Brand Portfolio · Vol. 01</span></div><div class="hero brackets"><i></i><i></i><i></i><i></i><div class="name" style="font-size:calc(var(--u)*4.6);white-space:normal;line-height:1.15;max-width:92%">{esc(name)} <span class="dna">DNA</span></div><div class="tag">{esc(category or "")}</div>{cover_img}</div><div class="footline">{esc(addr or website or "")}</div>',dark=True))
    pages.append(page("Identity",head("01","Identity")+f'<h1 style="margin-top:calc(var(--u)*1.4);font-size:calc(var(--u)*4)">{esc(name)}</h1><p class="lede" style="margin-top:calc(var(--u)*1.4)">{esc(desc or "null")}</p>'+traits([("Category",category),("Place",addr),("Website",website),("Claims extracted",f"{len(claims)} provenance-tagged claims" if claims else "0 — extraction blocked (robots); prior directory data only")])))
    pages.append(page("Voice & headings",head("02","Voice & headings")+traits([("Tone",tones or None)])+lst(headings[:10])))
    sw=''.join(f'<div class="sw" style="display:inline-block;width:22%;margin:1%;vertical-align:top"><div style="height:calc(var(--u)*7);background:{esc(c)};border:1px solid #0002"></div><p>{esc(c)}</p></div>' for c in palette)
    pages.append(page("Colour palette",head("03","Colour palette")+(f'<div style="margin-top:calc(var(--u)*1.6)">{sw}</div><p style="margin-top:calc(var(--u)*1.2)">Extracted from the live site CSS — provenance in claims.json.</p>' if palette else '<p class="lede" style="margin-top:calc(var(--u)*1.6)">null — no palette extracted.</p>')))
    img_html=''.join(f'<figure style="display:inline-block;width:47%;margin:1%;vertical-align:top"><img src="{esc(im["src"])}" alt="{esc(im.get("alt",""))}" loading="lazy" style="width:100%;height:calc(var(--u)*11);object-fit:cover;border-radius:4px"><figcaption style="font-size:calc(var(--u)*1.15)">{esc((im.get("alt") or "")[:110])}</figcaption></figure>' for im in imgs[:4])
    pages.append(page("Imagery",head("04","Imagery")+(f'<div style="margin-top:calc(var(--u)*1.4)">{img_html}</div>' if img_html else '<p class="lede" style="margin-top:calc(var(--u)*1.6)">null — no sourced imagery extracted.</p>')))
    if len(imgs)>4:
        img2=''.join(f'<figure style="display:inline-block;width:47%;margin:1%;vertical-align:top"><img src="{esc(im["src"])}" alt="{esc(im.get("alt",""))}" loading="lazy" style="width:100%;height:calc(var(--u)*11);object-fit:cover;border-radius:4px"><figcaption style="font-size:calc(var(--u)*1.15)">{esc((im.get("alt") or "")[:110])}</figcaption></figure>' for im in imgs[4:8])
        pages.append(page("Imagery II",head("05","Imagery II")+f'<div style="margin-top:calc(var(--u)*1.4)">{img2}</div>'))
    pages.append(page("Offers",head("06","Offers")+lst(offers or [o.get("name") for o in bundle.get("offerings",[])])))
    pages.append(page("Services & know-how",head("07","Services & know-how")+lst(services+knows)))
    pages.append(page("Place & contact",head("08","Place & contact")+traits([("Address",addr),("Phone",phone),("Email",email),("Website",website),("Hours",bundle.get("operations",{}).get("hours"))])))
    pages.append(page("Doors & channels",head("09","Doors & channels")+lst(social)+traits([("Demo main",f"https://nostlink.duckdns.org/demo/{slug}/"),("Caller",f"https://caller.nostlink.duckdns.org/?npub={tenant_npub(slug)}&company={slug}&name={urllib.parse.quote(name)}&auto=1"),("Phone",f"https://phone.nostlink.duckdns.org/?company={slug}&npub={tenant_npub(slug)}"),("Mesh",f"https://mesh.nostlink.duckdns.org/?company={slug}&npub={tenant_npub(slug)}")])))
    proof=vals("proof.items",8)+vals("personas.items",6)+vals("swot.items",6)
    pages.append(page("Proof & personas",head("10","Proof & personas")+lst(proof)))
    docs=vals("documents.items",8)+vals("brand.llms_txt",2)
    pages.append(page("Documents & site",head("11","Documents & site")+lst(docs)+traits([("Sitemap",txt(by["site.sitemap"][0])[:220] if by.get("site.sitemap") else None),("Logo",logo),("Theme colour",first("visual.theme_color"))])))
    card_hash=hashlib.sha256(json.dumps({"slug":slug,"claims":len(claims),"name":name},sort_keys=True).encode()).hexdigest()
    pages.append(page("CARD",head("12","CARD")+f'<p class="lede" style="margin-top:calc(var(--u)*1.6)">Draft / unclaimed — {len(claims)} claims, provenance per claim in claims.json.</p><p style="word-break:break-all;margin-top:calc(var(--u)*1.2)">manifest hash {card_hash}</p><p style="margin-top:calc(var(--u)*1.2)">Null stays null. Prices null unless owner-confirmed. This book is the CARD, rendered — hash-synced machine layer beside it.</p>'))
    pages.append(page("Back",f'<div class="top"><span>{esc(name)} DNA</span><span>Vol. 01</span></div><div class="hero brackets"><i></i><i></i><i></i><i></i><div class="name">Claim this card</div><div class="tag">Directory · Caller · Phone · Mesh — one CARD, every door</div></div><div class="footline">https://directory.nostlink.duckdns.org/</div>',dark=True))
    if len(pages)%2: pages.insert(-1,page("Notes",head("—","Notes")+'<p class="lede" style="margin-top:calc(var(--u)*1.6)">Extraction draft. Conflicts become owner questions, never guesses.</p>'))
    book=TMPL.replace("Club Sevilla Resort",name)
    book=re.sub(r'<div id="pagesrc" hidden>.*?</div>\s*<script>', '<div id="pagesrc" hidden>\n'+'\n'.join(pages)+'\n</div>\n<script>', book, flags=re.S)
    out=ROOT/"out"/slug; out.mkdir(parents=True,exist_ok=True)
    (out/"book.html").write_text(book)
    if (ex/"claims.json").exists(): shutil.copy(ex/"claims.json",out/"claims.json")
    else: (out/"claims.json").write_text(json.dumps({"claims":[],"blocked":"robots.txt disallows extractor; no bypass"},indent=1))
    # company json for pipeline
    cj={"name":name,"slug":slug,"tagline":desc,"description":desc,"voice":tones or None,
        "palette":palette[:4] or None,"offers":[{"name":o,"price":None} for o in offers[:8]],
        "channels":social[:6],"category":category,"location":addr,"phone":phone,"website":website}
    (out/"company.json").write_text(json.dumps(cj,indent=1))
    # per-company grounded agent + card.json
    agent_card={"identity":{"name":name,"category":category,"website":website,"phone":phone,"email":email,"address":addr,"description":desc},
      "offerings":[{"name":o,"price":None} for o in (offers or [o.get("name") for o in bundle.get("offerings",[])])[:12]],
      "doors":{"main":f"https://nostlink.duckdns.org/demo/{slug}/","book":f"https://nostlink.duckdns.org/demo/{slug}/book.html",
               "caller":f"https://caller.nostlink.duckdns.org/?npub={tenant_npub(slug)}&company={slug}&name={urllib.parse.quote(name)}&auto=1","phone_page":f"https://phone.nostlink.duckdns.org/?company={slug}&npub={tenant_npub(slug)}",
               "mesh_page":f"https://mesh.nostlink.duckdns.org/?company={slug}&npub={tenant_npub(slug)}","directory":"https://directory.nostlink.duckdns.org/",
               "mesh":{"relay":"wss://relay.nostlink.duckdns.org","npub":tenant_npub(slug),"pubkey_hex":tenant_agent(slug)["pubkey_hex"]},"identity":{"npub":tenant_npub(slug),"pubkey_hex":tenant_agent(slug)["pubkey_hex"],"relay":"wss://relay.nostlink.duckdns.org"}},
      "claims":len(claims),"status":"draft-unclaimed-demo","price":None,"manifest_hash":card_hash}
    (out/"card.json").write_text(json.dumps(agent_card,indent=1))
    report[slug]={"name":name,"claims":len(claims),"palette":palette,"pages":len(pages),"images":len(imgs),"offers":len(offers),"headings":len(headings)}
    print(slug,len(claims),"pages",len(pages),"palette",palette[:4])
(ROOT/"report.json").write_text(json.dumps(report,indent=1))
