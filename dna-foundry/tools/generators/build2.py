#!/usr/bin/env python3
"""Book layout fix: balanced pagination, localized validated images, no sparse pages."""
import json, html, pathlib, collections, hashlib, re, shutil, io, urllib.request, urllib.parse
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path.home()/'workspace/nostlink-templates'))
from tenant_identity import tenant_npub, caller_url, phone_url, mesh_url, agent as tenant_agent, demo_companies, tenant_palette_card, palette_vars, palette_css_vars
from PIL import Image
ROOT=pathlib.Path.home()/"workspace/nostlink-full-extraction"
TMPL=(ROOT/"book-template.html").read_text()
BUNDLES={}
for f in pathlib.Path("/tmp/nostlink-full/bundles").glob("*.json"):
    d=json.load(open(f))["public_view"]; BUNDLES[d["identity"]["name"]]=d
if not BUNDLES:
    # Reproducible fallback: synced tenant CARD (source of truth) + company.json
    for _slug, _bookslug, _name in demo_companies():
        _card_p = ROOT/"out"/_slug/"card.json"
        if not _card_p.exists(): continue
        _card = json.load(open(_card_p)); _ident = _card.get("identity", {})
        _co_p = ROOT/"out"/_slug/"company.json"
        _co = json.load(open(_co_p)) if _co_p.exists() else {}
        BUNDLES[_ident.get("name") or _name] = {
            "identity": {"name": _ident.get("name") or _name,
                         "tagline": _co.get("tagline") or _ident.get("description"),
                         "location": _ident.get("address") or _co.get("location"),
                         "phone": _ident.get("phone") or _co.get("phone"),
                         "email": _ident.get("email") or _co.get("email"),
                         "website": _ident.get("website") or _co.get("website"),
                         "category": _ident.get("category") or _co.get("category")},
            "offerings": _card.get("offerings", []),
            "operations": {}}
# Roster from identity registry (excl. platform tenant); never hard-code tenants here.
COMPANIES=demo_companies()  # [(slug, bookslug, name)] registry order
def esc(x): return html.escape("" if x is None else str(x))
def txt(v):
    if isinstance(v,dict):
        for k in ("text","name","service","statement","alt","url","color","category","tone"):
            if v.get(k): return str(v[k])
        return ", ".join(f"{k}: {v[k]}" for k in v if v[k] not in (None,"",[],{}))[:300]
    return str(v)
def clean(s,lim=180):
    s=re.sub(r'https?://\S+','',str(s))
    s=re.sub(r'\([^)]*(snapshot|partner page|owner-confirm|owner question|directory|source|stated on site|not stated|event-specific|before quoting|BBB profile|site also mentions|positioning)[^)]*\)','',s,flags=re.I)
    s=re.sub(r'counts differ by source/date,? owner question','',s,flags=re.I)
    s=re.sub(r'\bstated on site\b','',s,flags=re.I)
    s=re.sub(r'\ba cited ','',s,flags=re.I)
    s=re.sub(r'was marked 21\+','21+',s)
    s=re.sub(r'\s*—\s*photo \d+ of \d+','',s,flags=re.I)
    s=re.sub(r'bookan ','book an ',s)
    s=re.sub(r'ofOrlando','of Orlando',s)
    s=s.rstrip(' —-')
    s=re.sub(r'\s+',' ',s).strip(' ·,;-')
    parts=s.split('.');
    if len(parts)>1 and parts[0].strip() and parts[0].strip().lower() in '.'.join(parts[1:]).lower(): s=parts[0].strip()
    if len(s)>lim: s=s[:lim].rsplit(' ',1)[0]+'…'
    return s
def uniq_clean(items,lim=180,maxn=99,minw=1):
    out=[]; seen=set()
    for i in items:
        s=clean(i,lim)
        k=re.sub(r'[^a-z0-9]','',s.lower())
        if not s or len(s.split())<minw or k in seen: continue
        if any(k in o or o in k for o in seen if len(o)>25): continue
        seen.add(k); out.append(s)
        if len(out)>=maxn: break
    return out

CSS="""
<style>
.pg{overflow:hidden}
.rows{margin-top:calc(var(--u)*2);display:flex;flex-direction:column;flex:1;justify-content:space-evenly;min-height:0}
.row{border-bottom:1px solid rgba(20,18,16,.14);padding:calc(var(--u)*1.15) 0;display:grid;grid-template-columns:auto 1fr;gap:calc(var(--u)*1.8);align-items:baseline}
.row .n{font-family:Fraunces,serif;font-style:italic;color:var(--coral);font-size:calc(var(--u)*1.5)}
.row p{font-size:calc(var(--u)*1.38);line-height:1.5;color:color-mix(in srgb,var(--ink) 85%,var(--paper));overflow-wrap:anywhere}
.facts{display:grid;grid-template-columns:1fr 1fr;gap:calc(var(--u)*2.2) calc(var(--u)*3);margin-top:calc(var(--u)*2.4)}
.fact{border-left:2px solid var(--coral);padding-left:calc(var(--u)*1.6)}
.fact h3{font-size:calc(var(--u)*1.05);letter-spacing:.28em;text-transform:uppercase;color:color-mix(in srgb,var(--ink) 58%,var(--paper))}
.fact p{font-size:calc(var(--u)*1.34);line-height:1.5;margin-top:calc(var(--u)*.7);overflow-wrap:anywhere}
.photos{display:grid;grid-template-rows:1fr 1fr;gap:calc(var(--u)*2);margin-top:calc(var(--u)*2);flex:1;min-height:0}
.photos.one{grid-template-rows:1fr}
.photos figure{display:flex;flex-direction:column;min-height:0}
.photos img{width:100%;flex:1;min-height:0;object-fit:cover;border-radius:calc(var(--u)*1)}
.photos figcaption{font-size:calc(var(--u)*1.12);line-height:1.45;color:color-mix(in srgb,var(--ink) 58%,var(--paper));padding-top:calc(var(--u)*.8);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.heroimg{width:100%;height:calc(var(--u)*20);object-fit:cover;border-radius:calc(var(--u)*1);margin-top:calc(var(--u)*2.2)}
.swgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:calc(var(--u)*1.6);margin-top:calc(var(--u)*2.2);flex:1;align-content:stretch}
.sw2{display:flex;flex-direction:column}
.sw2 .chip{flex:1;min-height:calc(var(--u)*9);border-radius:calc(var(--u)*1);border:1px solid rgba(20,18,16,.15)}
.sw2 p{font-family:ui-monospace,monospace;font-size:calc(var(--u)*1.15);padding-top:calc(var(--u)*.8);text-transform:uppercase}
.bigquote{font-family:Fraunces,serif;font-style:italic;font-size:calc(var(--u)*2.5);line-height:1.35;margin-top:calc(var(--u)*2.2);color:var(--ink)}
.nullnote{margin-top:auto;font-size:calc(var(--u)*1.15);line-height:1.55;color:color-mix(in srgb,var(--ink) 45%,var(--paper));border-top:1px solid rgba(20,18,16,.14);padding-top:calc(var(--u)*1.3)}
.cover .heroimg{height:calc(var(--u)*17);margin-top:calc(var(--u)*2.4)}
.pg a{color:var(--coral);text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1px;overflow-wrap:anywhere}
.pg a:hover{text-decoration-thickness:2px}
.dark a,.cover a{color:var(--amber)}
</style>
"""

def fetch_image(url):
    u=url.strip()
    if u.startswith('data:') or '.svg' in u.lower(): return None
    if re.search(r'logo|icon|favicon|placeholder|sprite|badge|seal|award-',u,re.I): return None
    # upscale wix thumbs
    u=re.sub(r'/v1/(fill|crop)/[^/]+/','/v1/fill/w_960,h_660,al_c,q_85,enc_jpg/',u)
    # strip wordpress resize params
    u=re.sub(r'\?(resize|h|w|zoom)=[^&]*(&|$)',lambda m:'?' if m.group(2)=='&' else '',u).rstrip('?')
    u=urllib.parse.quote(u,safe=':/?&=%#~+')
    cache=ROOT/'imgcache'; cache.mkdir(exist_ok=True)
    cf=cache/(hashlib.sha256(u.encode()).hexdigest()[:24]+'.bin')
    try:
        if cf.exists() and cf.stat().st_size>0:
            data=cf.read_bytes()
        else:
            req=urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/126 Safari/537.36','Accept':'image/*'})
            with urllib.request.urlopen(req,timeout=15) as r:
                data=r.read(4_000_000)
                if 'image' not in r.headers.get('Content-Type',''): return None
            cf.write_bytes(data)
        im=Image.open(io.BytesIO(data)); im.load()
        if im.width<560 or im.height<320: return None
        return im.convert('RGB')
    except Exception as e:
        print('  img fail',u[:100],e); return None

def ahash(im):
    g=im.convert('L').resize((8,8)); px=list(g.getdata()); avg=sum(px)/len(px)
    return ''.join('1' if p>avg else '0' for p in px)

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
    def vals(f,n=40): return uniq_clean([txt(v) for v in by.get(f,[])],maxn=n)
    def first(f,default=None):
        v=vals(f,1); return v[0] if v else default
    palette=[]
    for v in by.get("visual.palette_candidate",[]):
        col=v.get("color") if isinstance(v,dict) else v
        if isinstance(col,str) and re.fullmatch(r"#[0-9a-fA-F]{6}",col) and col.lower() not in [p.lower() for p in palette]:
            palette.append(col.lower())
    palette=[p for p in palette if p not in ('#000000','#ffffff')][:6]
    card_palette=tenant_palette_card(slug)  # CARD agent.palette = source of truth
    pvars=palette_vars(slug)
    if pvars["pending"]:
        print('FLAG palette pending (null in CARD, neutral grayscale):',slug)
    desc=clean(first("identity.og_description") or first("identity.description") or ident.get("tagline") or '',340)
    if desc.lower().startswith('demo'): desc=''
    _a=by.get("identity.address",[None])[0]
    addr=(", ".join(str(_a[k]) for k in ("streetAddress","addressLocality","addressRegion","postalCode","addressCountry") if isinstance(_a,dict) and _a.get(k)) if isinstance(_a,dict) else _a) or ident.get("location")
    phone=re.sub(r'^\+\s*\+','+',first("identity.phone") or ident.get("phone") or '') or None
    if phone:
        _d=re.sub(r'[^0-9]','',phone)
        if len(_d)==10: phone='+1 '+phone.lstrip('+')
    email=re.sub(r'^mailto:','',first("identity.email") or ident.get("email") or '') or None
    website=ident.get("website"); category=(ident.get("category") or first("taxonomy.category") or "").replace("/"," & ").title() or None
    JUNK=r'governing law|limitation of liability|owner-facing|lead path|property-management path|consent to|gdpr|disputes resolution|data collection|owners portal|owners documents|owners page|pay your|follow us|contact us|about us|our reviews|check-in time|cookie|privacy|terms|skip to|sign in|log in|data controller|data security|personal information|ccpa|disclaimer|top of page|book now|use tab|click on|last updated|protecting your|introduction|responses|pular para|gestão|entrar|criar conta|início'
    headings=[h for h in vals("brand.headings",60) if 2<=len(h.split())<=14 and not h.endswith('?') and not re.search(JUNK,h,re.I) and not re.match(r'^\d+\.\s',h)]
    offers=[o for o in vals("offers.items",40) if not o.endswith('?') and o.lower()!='demo dna book' and len(o.split())>=2]
    bundle_off=[o.get("name") for o in bundle.get("offerings",[]) if o.get("name") and o["name"]!="Demo DNA book"]
    offers=[o for o in uniq_clean(bundle_off+offers,150,14,2) if not re.search(JUNK,o,re.I)]
    services=[x for x in uniq_clean(vals("services.items",30)+vals("brand.knows_about",20),130,12,1) if len(x.split())>=2]
    social_raw=[txt(v) for v in by.get("doors.social",[])]+[txt(v) for v in by.get("doors.booking",[])]
    def chan_label(u):
        m=re.search(r'(facebook|instagram|twitter|x\.com|linkedin|youtube|tiktok|tripadvisor|booking\.com|expedia|airbnb)',u,re.I)
        if m: return m.group(1).replace('.com','').title()
        d=re.sub(r'^https?://(www\.)?','',u).split('/')[0]
        return d
    channels=[]
    for u in social_raw:
        if 'http' not in u: continue
        if re.search(r'/share|intent/tweet|login|profile\.php$|^https://wa\.me/?$|/blog/',u,re.I): continue
        u=re.sub(r'\.de\.html','.html',u)
        u=re.sub(r'^http://','https://',u)
        u=re.sub(r'([?&])(sda_xdinfo|utm_[^=&]+|fbclid|gclid)=[^&]*','',u).rstrip('?&')
        lbl=chan_label(u)
        if 'google.com/maps' in u: lbl='Google Maps'
        elif 'fareharbor' in u or 'guesty' in u: lbl='Book online'
        elif '.' in lbl and ' ' not in lbl: lbl='Official site'
        if lbl not in [c[0] for c in channels]: channels.append((lbl,u))
    channels=channels[:6]
    proof=uniq_clean(vals("proof.items",10)+vals("proof.award",6)+vals("personas.items",8)+vals("swot.items",6),170,10,2)
    docs=uniq_clean(vals("documents.items",10),150,8,2)
    voice=by.get("voice.tone",[{}])[0]
    tones=", ".join(voice.get("tones",[])) if isinstance(voice,dict) else str(voice)
    text_samples=[t for t in vals("brand.text_sample",16) if len(t.split())>=8 and not re.search(JUNK+r'|saltar al contenido|analytics|all rights reserved|copyright|back to',t,re.I)]
    # images: og first then image_alt, validated + localized
    cand=[]
    for v in by.get("visual.image_alt",[]):
        if isinstance(v,dict) and v.get("src"): cand.append((v["src"],clean(v.get("alt") or '',110)))
    for v in by.get("visual.og_image",[]): cand.append((txt(v),''))
    out=ROOT/"out"/slug; imgdir=out/"img"
    # Preserve previously localized imagery: some tenants' images came from
    # a lane other than claims (no visual.image_alt), and a re-fetch that
    # yields fewer must not strip the book/tour/landing of imagery.
    _prev_imgs=sorted(imgdir.glob("*.jpg")) if imgdir.exists() else []
    _prev_bytes={f.name:f.read_bytes() for f in _prev_imgs}
    if imgdir.exists(): shutil.rmtree(imgdir)
    imgdir.mkdir(parents=True,exist_ok=True)
    imgs=[]; hashes=[]
    for url,alt in cand:
        if len(imgs)>=7: break
        if any(url==c[0] for c in cand[:cand.index((url,alt))]): continue
        im=fetch_image(url)
        if im is None: continue
        h=ahash(im)
        if any(sum(a!=b for a,b in zip(h,x))<6 for x in hashes): continue
        hashes.append(h)
        # center crop 3:2, max 960 wide
        w,hh=im.size; target=1.5
        if w/hh>target: nw=int(hh*target); im=im.crop(((w-nw)//2,0,(w+nw)//2,hh))
        else: nh=int(w/target); im=im.crop((0,(hh-nh)//2,w,(hh+nh)//2))
        im=im.resize((960,640))
        fn=f"{len(imgs)+1:02d}.jpg"; im.save(imgdir/fn,quality=76,optimize=True)
        if alt.lower() in ('array','image','photo','...') or len(alt.split())<3 or re.search(r'\.png|\.jpg|CSPNG|^[A-Z0-9 ._-]+$|[^\x00-\x7F]',alt): alt=''
        imgs.append((f"https://nostlink.duckdns.org/demo/{slug}/img/{fn}",alt))
    if len(imgs)<len(_prev_bytes):
        for _fn,_data in _prev_bytes.items(): (imgdir/_fn).write_bytes(_data)
        imgs=[(f"https://nostlink.duckdns.org/demo/{slug}/img/{_fn}",'') for _fn in sorted(_prev_bytes)]
        print('  preserved',len(imgs),'previously localized images for',slug)
    print(slug,'claims',len(claims),'imgs',len(imgs),'offers',len(offers),'services',len(services),'headings',len(headings),'palette',len(palette))
    # ---- pagination ----
    def page(title,body,dark=False):
        return f'<section data-name="{esc(title)}"{" data-dark=1" if dark else ""}><div class="pg{" cover" if dark else ""}">{body}</div></section>'
    def head(no,lb): return f'<div class="runhead"><span>{esc(name)} DNA</span><span>Brand Portfolio</span></div><div class="sec"><span class="no">{no}</span><span class="lb">{esc(lb)}</span></div>'
    def rows(items):
        return '<div class="rows">'+''.join(f'<div class="row"><span class="n">{i+1:02d}</span><p>{esc(it)}</p></div>' for i,it in enumerate(items))+'</div>'
    def facts(items):
        items=[(k,v) for k,v in items if v]
        def val(k,v):
            v=str(v)
            if k=='Website' and website: return f'<a class="interactive" href="{esc(website)}" target="_blank" rel="noopener">{esc(clean(v,80))}</a>'
            if k=='Email': return f'<a class="interactive" href="mailto:{esc(v)}">{esc(clean(v,80))}</a>'
            if k=='Phone':
                d=re.sub(r'[^0-9]','',v); d='+1'+d if len(d)==10 else '+'+d
                return f'<a class="interactive" href="tel:{esc(d)}">{esc(clean(v,60))}</a>'
            if k=='Channels': return ' · '.join(f'<a class="interactive" href="{esc(u)}" target="_blank" rel="noopener">{esc(lbl)}</a>' for lbl,u in channels)
            return esc(clean(v,130))
        return '<div class="facts">'+''.join(f'<div class="fact"><h3>{esc(k)}</h3><p>{val(k,v)}</p></div>' for k,v in items)+'</div>'
    def photo_page(no,title,pair):
        figs=''.join(f'<figure><img src="{esc(u)}" alt="{esc(a or name)}" loading="eager">{f"<figcaption>{esc(a)}</figcaption>" if a else ""}</figure>' for u,a in pair)
        return page(title,head(no,title)+f'<div class="photos{" one" if len(pair)==1 else ""}">{figs}</div>')
    pages=[]; _no=[0]
    def nxt():
        _no[0]+=1; return f"{_no[0]:02d}"
    hero=f'<img class="heroimg" src="{esc(imgs[0][0])}" alt="{esc(name)}">' if imgs else ''
    pages.append(page("Cover",f'<div class="top"><span>{esc(name)} DNA</span><span>Brand Portfolio · Vol. 01</span></div><div class="hero brackets"><i></i><i></i><i></i><i></i><div class="name" style="font-size:calc(var(--u)*4.4);white-space:normal;line-height:1.12;max-width:94%">{esc(name)} <span class="dna">DNA</span></div><div class="tag">{esc(category or "")}</div>{hero}</div><div class="footline">{esc(clean(addr or website or '',90))}</div>',dark=True))
    rest_imgs=imgs[1:]
    # Identity (+1 photo if only one left)
    id_body=head(nxt(),"Identity")+f'<h1 style="margin-top:calc(var(--u)*1.6);font-size:calc(var(--u)*3.7);line-height:1.08">{esc(name)}</h1>'
    if not desc and offers: desc=offers[0]
    if desc: id_body+=f'<p class="lede" style="margin-top:calc(var(--u)*1.6);max-width:42ch">{esc(desc)}</p>'
    id_body+=facts([("Category",category),("Place",addr),("Website",re.sub(r"^https?://(www\\.)?",'',website or '')),("Phone",phone)])
    if len(rest_imgs)==1:
        id_body+=f'<img class="heroimg" src="{esc(rest_imgs[0][0])}" alt="{esc(name)}">'; rest_imgs=[]
    if pvars["pending"]:
        id_body+='<p class="nullnote">Palette pending — brand colours not yet extracted; neutral presentation.</p>'
    pages.append(page("Identity",id_body))
    # Voice & headings (merged, capped)
    vh=headings[:6]
    if vh:
        b=head(nxt(),"Highlights")
        pass # tone is internal process
        if vh: b+=rows(vh)
        pages.append(page("Highlights",b))
    # Imagery 2/page
    pi=0
    while len(rest_imgs)>=2 and pi<2:
        pi+=1; pair=rest_imgs[:2]; rest_imgs=rest_imgs[2:]
        pages.append(photo_page(nxt(),f"Imagery{' II' if pi==2 else ''}",pair))
    # Offers & services combined, split balanced if dense
    offer_items=offers[:8]; serv_items=[s for s in services if s not in offer_items][:8]
    if offer_items and serv_items and len(offer_items)+len(serv_items)>9:
        pages.append(page("Offers",head(nxt(),"Offers")+rows(offer_items[:7])))
        pages.append(page("Services & know-how",head(nxt(),"Services & know-how")+rows((serv_items+[h for h in headings[6:] if h not in serv_items])[:7])))
    elif offer_items or serv_items:
        items=(offer_items+serv_items)[:8]
        if len(items)<5:
            items+= [h for h in headings[6:] if h not in items][:5-len(items)]
        title="Offers & services" if offer_items and serv_items else ("Offers" if offer_items else "Services & know-how")
        pages.append(page(title,head(nxt(),title)+rows(items)))
    if len(rest_imgs)==1:
        # fold single leftover photo into a proof page below or its own with quote
        pass
    # Place & doors combined
    b=head(nxt(),"Place & doors")+facts([("Address",addr),("Phone",phone),("Email",email),("Website",re.sub(r"^https?://(www\\.)?",'',website or '')),("Hours",bundle.get("operations",{}).get("hours")),("Channels","x" if channels else None)])
    b+='<div class="rows" style="flex:none;margin-top:calc(var(--u)*2.6)">'+''.join(
        f'<div class="row"><span class="n">{i+1:02d}</span><p><a class="interactive" href="{esc(v)}"><b>{esc(k)}</b></a></p></div>'
        for i,(k,v) in enumerate([("Overview",f"https://nostlink.duckdns.org/demo/{slug}/"),("Ask a question",f"https://caller.nostlink.duckdns.org/?npub={tenant_npub(slug)}&company={slug}&name={urllib.parse.quote(name)}&auto=1"),("Call",f"https://phone.nostlink.duckdns.org/?company={slug}&npub={tenant_npub(slug)}"),("Message",f"https://mesh.nostlink.duckdns.org/?company={slug}&npub={tenant_npub(slug)}")]))+'</div>'
    pages.append(page("Place & doors",b))
    # Proof & documents combined; skip if thin (fold note into CARD)
    proof_items=[clean(x,140) for x in proof[:6]]
    if len(proof_items)>=4 and sum(len(x.split()) for x in proof_items)>=36:
        pages.append(page("Proof",head(nxt(),"Proof")+rows(proof_items)))
    elif text_samples:
        pages.append(page("In their words",head(nxt(),"In their words")+rows([clean(t,150) for t in text_samples[:3]])))
    if len(rest_imgs)>=1:
        pages.append(photo_page(nxt(),"Imagery",rest_imgs[:2])); rest_imgs=rest_imgs[2:]
    b=head(nxt(),"Visit")+f'<p class="lede" style="margin-top:calc(var(--u)*1.8);max-width:42ch">Talk to the {esc(name)} agent, browse the directory, or reach the business directly.</p>'
    b+='<div class="rows">'+''.join(f'<div class="row"><span class="n">{i+1:02d}</span><p><a class="interactive" href="{esc(u)}">{esc(k)}</a></p></div>' for i,(k,u) in enumerate([("Ask a question",f"https://caller.nostlink.duckdns.org/?npub={tenant_npub(slug)}&company={slug}&name={urllib.parse.quote(name)}&auto=1"),("Overview",f"https://nostlink.duckdns.org/demo/{slug}/"),("More businesses","https://directory.nostlink.duckdns.org/")]+([("Official website",website)] if website else [])))+'</div>'
    pages.append(page("Visit",b))
    pages.append(page("Back",f'<div class="top"><span>{esc(name)} DNA</span><span>Vol. 01</span></div><div class="hero brackets"><i></i><i></i><i></i><i></i><div class="name" style="white-space:normal">{esc(name)}</div><div class="tag">Ask · Call · Message</div></div><div class="footline"><a class="interactive" href="https://directory.nostlink.duckdns.org/">Browse more businesses</a></div>',dark=True))
    # even count: insert a real content page before CARD if odd
    if len(pages)%2:
        extra=None
        more_h=[h for h in headings[6:12]]
        if len(more_h)>=4:
            extra=page("More highlights",head("—","More highlights")+rows(more_h))
        elif len(text_samples)>=2:
            extra=page("In their words",head("—","In their words")+rows([clean(t,150) for t in text_samples[:3]]))
        elif len(offers)>7:
            extra=page("Offers II",head("—","More offers")+rows(offers[7:13]))
        if not extra:
            extra=page("Good to know",head("—","Good to know")+rows([x for x in [category,addr,phone,website] if x]))
        if extra: pages.insert(-2,extra)
        else:
            # merge: drop palette page if present (least loss) else drop proof
            for i,p in enumerate(pages):
                if 'data-name="Proof"' in p or 'data-name="Highlights"' in p:
                    pages.pop(i); break
    assert len(pages)%2==0, (slug,len(pages))
    book=TMPL.replace("Club Sevilla Resort",name)
    book=(book.replace("__PALETTE_VARS__",palette_css_vars(slug))
              .replace("__ACCENT2__",pvars["amber"])
              .replace("__ACCENT__",pvars["coral"])
              .replace("__MUTED__",pvars["muted"]))
    assert "__PALETTE_VARS__" not in book and "__ACCENT" not in book, slug
    book=book.replace("</style>",CSS+"</style>",1) if "</style>" in book else book
    # CSS already wrapped in <style>; insert before </head>
    book=book.replace(CSS+"</style>","</style>",1)
    book=book.replace("</head>",CSS+"</head>",1)
    book=re.sub(r'<div id="pagesrc" hidden>.*?</div>\s*<script>', '<div id="pagesrc" hidden>\n'+'\n'.join(pages)+'\n</div>\n<script>', book, flags=re.S)
    out.mkdir(parents=True,exist_ok=True)
    (out/"book.html").write_text(book)
    # word counts audit
    wc=[]
    for p in pages:
        t=re.sub(r'<[^>]+>',' ',p); wc.append(len(html.unescape(t).split()))
    report[slug]={"claims":len(claims),"pages":len(pages),"images_localized":len(imgs),"palette":card_palette,"palette_pending":pvars["pending"],"palette_vars":{k:pvars[k] for k in ("ink","coral","amber","paper")},"claims_palette":palette,"page_words":wc}
    print(' ',slug,'pages',len(pages),'words',wc)
(ROOT/"report-layout.json").write_text(json.dumps(report,indent=1))
print("DONE")
