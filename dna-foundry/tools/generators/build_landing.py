#!/usr/bin/env python3
"""Per-company landing pages built from DNA package: palette (from own imagery,
fallback extracted), imagery, voice, offers, category -> distinct archetype.
No vendor names, nulls honest, demo/unclaimed badge kept."""
import json, urllib.parse, pathlib, html, re, colorsys
import sys as _sys, pathlib as _pl; _sys.path.insert(0, str(_pl.Path.home()/'workspace/nostlink-templates'))
from tenant_identity import tenant_npub, caller_url, phone_url, mesh_url, agent as tenant_agent, demo_agents, palette_vars, palette_css_vars
from PIL import Image
ROOT = pathlib.Path.home()/'workspace/nostlink-full-extraction'
def archetype(c):
    """Landing archetype from the company's own extracted category
    (was a hard-coded slug->archetype roster; same mapping for the
    current tenants, new tenants classify by category)."""
    cat=(c.get('category') or '').lower()
    if re.search(r'tour|airboat|boat|helicopter',cat): return 'adventure'
    if re.search(r'rental|property management|vacation home',cat): return 'corporate'
    if re.search(r'resort|hotel|event venue',cat): return 'resort'
    return 'editorial'
DEFAULTS={'#000','#000000','#0f2ccf','#116dff','#1a73e8','#2f5dff','#ffffff','#fff','#abb8c3'}
def img_palette(imgs):
    cols=[]
    for p in imgs[:4]:
        try:
            im=Image.open(p).convert('RGB').resize((80,53)).quantize(6).convert('RGB')
            for n,(r,g,b) in sorted(im.getcolors(80*53),reverse=True):
                h,s,v=colorsys.rgb_to_hsv(r/255,g/255,b/255)
                if s>0.25 and 0.15<v<0.92: cols.append((n,(r,g,b)))
        except Exception: pass
    cols.sort(reverse=True); out=[]
    for _,c in cols:
        if all(sum((a-b)**2 for a,b in zip(c,o))>4500 for o in out): out.append(c)
        if len(out)>=4: break
    return ['#%02x%02x%02x'%c for c in out]
def lum(hexc):
    r,g,b=[int(hexc[i:i+2],16)/255 for i in (1,3,5)]; return .2126*r+.7152*g+.0722*b
def clean(s): return re.sub(r'\s+',' ',(s or '')).strip()
def esc(s): return html.escape(clean(str(s)))
CSS={
'editorial':"""body{background:#f6f1e7;color:#26221b;font-family:Georgia,'Times New Roman',serif}
header{border-bottom:1px solid #26221b33}.hero{display:grid;grid-template-columns:1.05fr .95fr;gap:0;min-height:78vh}
.hero .txt{padding:9vh 6vw}.hero img{width:100%;height:100%;object-fit:cover;min-height:420px}
h1{font-size:clamp(44px,6.5vw,84px);line-height:.98;font-weight:500}h1 em{color:var(--a);font-style:italic}
.kicker{letter-spacing:.28em;text-transform:uppercase;font-size:12px;color:var(--a)}
.lede{font-size:20px;line-height:1.65}.lede::first-letter{font-size:2.6em;float:left;line-height:.85;padding-right:10px;color:var(--a)}
.btn{background:var(--a);color:#fff;border-radius:2px}.card{border-top:2px solid var(--a);background:transparent;border-radius:0}
.gal img{border-radius:2px}section h2{font-weight:500;font-size:clamp(30px,4vw,46px)}""",
'resort':"""body{background:#fdfbf7;color:#17303a;font-family:'Segoe UI',system-ui,sans-serif}
.hero{position:relative;min-height:86vh;display:flex;align-items:flex-end;color:#fff}
.hero>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}
.hero::after{content:'';position:absolute;inset:0;background:linear-gradient(180deg,transparent 30%,color-mix(in srgb,var(--a) 78%,#000))}
.hero .txt{position:relative;z-index:2;padding:8vh 6vw;max-width:900px}
h1{font-size:clamp(46px,7vw,92px);line-height:.95;font-weight:800}h1 em{color:var(--b);font-style:normal}
.kicker{letter-spacing:.22em;text-transform:uppercase;font-size:12px;color:var(--b);font-weight:700}
.lede{font-size:20px;line-height:1.55}.btn{background:var(--b);color:#17303a;border-radius:999px}
.card{background:#fff;border-radius:26px;box-shadow:0 18px 44px #17303a1c}.gal img{border-radius:26px}""",
'adventure':"""body{background:#101613;color:#eef3ec;font-family:Arial Narrow,Arial,sans-serif}
.hero{position:relative;min-height:88vh;display:flex;align-items:center;overflow:hidden}
.hero>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:saturate(1.15)}
.hero::after{content:'';position:absolute;inset:0;background:linear-gradient(100deg,#101613ee 18%,transparent 68%)}
.hero .txt{position:relative;z-index:2;padding:8vh 6vw;max-width:820px}
h1{font-size:clamp(50px,8vw,104px);line-height:.9;text-transform:uppercase;font-weight:900;letter-spacing:-.01em}
h1 em{color:var(--b);font-style:normal}.kicker{letter-spacing:.3em;text-transform:uppercase;color:var(--b);font-weight:800;font-size:12px}
.lede{font-size:20px;line-height:1.5}.btn{background:var(--b);color:#101613;border-radius:4px;text-transform:uppercase;letter-spacing:.08em}
.card{background:#1a211c;border:1px solid #ffffff22;border-radius:6px;transform:skewY(-1deg)}.gal img{border-radius:6px}
section h2{text-transform:uppercase;font-size:clamp(30px,4.5vw,52px)}""",
'corporate':"""body{background:#f4f6f8;color:#16242e;font-family:system-ui,-apple-system,'Segoe UI',sans-serif}
.hero{display:grid;grid-template-columns:1.1fr .9fr;gap:44px;align-items:center;padding:8vh 6vw 6vh;max-width:1240px;margin:auto}
.hero img{width:100%;height:480px;object-fit:cover;border-radius:18px}
h1{font-size:clamp(40px,5.5vw,68px);line-height:1.02;letter-spacing:-.02em}h1 em{color:var(--a);font-style:normal}
.kicker{letter-spacing:.18em;text-transform:uppercase;font-size:12px;font-weight:700;color:var(--a)}
.lede{font-size:19px;line-height:1.6;color:#3d5261}.btn{background:var(--a);color:#fff;border-radius:10px}
.card{background:#fff;border:1px solid #16242e14;border-radius:16px}.gal img{border-radius:16px}
.stats{display:flex;gap:14px;flex-wrap:wrap}.stats div{background:#fff;border:1px solid #16242e14;border-radius:14px;padding:16px 20px}"""}
BASE="""*{box-sizing:border-box}body{margin:0}header{position:sticky;top:0;z-index:50;backdrop-filter:blur(14px);
background:color-mix(in srgb,currentColor 0%,transparent);display:flex;gap:20px;align-items:center;flex-wrap:wrap;padding:14px 6vw}
header .brand{font-weight:800}header nav{display:flex;gap:16px;flex-wrap:wrap;margin-left:auto}
header a{color:inherit;text-decoration:none;font-size:14px;font-weight:600;opacity:.85}header a:hover{opacity:1;text-decoration:underline}
.badge{font-size:11px;letter-spacing:.12em;text-transform:uppercase;border:1px solid currentColor;border-radius:999px;padding:4px 10px;opacity:.7}
.btn{display:inline-block;font-weight:800;text-decoration:none;padding:15px 28px;margin:14px 12px 0 0}
.btn.ghost{background:transparent;border:2px solid currentColor;color:inherit}
section{padding:7vh 6vw;max-width:1240px;margin:auto}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:18px}
.card{padding:26px}.card .k{font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:var(--a);font-weight:800}
.card h3{margin:8px 0;font-size:22px}.card p{line-height:1.55;opacity:.85;margin:0}.card a{color:inherit;text-decoration:none}
.gal{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}.gal img{width:100%;height:300px;object-fit:cover}
.sw{display:flex;gap:8px;margin:20px 0}.sw i{width:38px;height:38px;border-radius:10px;display:block;border:1px solid #0002}
footer{padding:36px 6vw;font-size:13px;opacity:.75}footer a{color:inherit}
@media(max-width:760px){.hero{grid-template-columns:1fr!important}.hero img{min-height:300px;height:340px}}"""
def build(slug):
    c=json.load(open(ROOT/'out'/slug/'company.json')); arch=archetype(c)
    imgs=sorted((ROOT/'out'/slug/'img').glob('*.jpg'))
    # Palette source: tenant CARD agent.palette (never NostLink palette,
    # never category tone). Null -> neutral grayscale + palette pending.
    pv=palette_vars(slug)
    if pv['pending']:
        print('FLAG palette pending (null in CARD, neutral grayscale):',slug)
        src='palette pending — neutral presentation'
    else:
        src='CARD palette'
    pal=pv['palette'] or [pv['ink'],pv['coral'],pv['amber'],pv['paper']]
    a,b=pv['coral'],pv['amber']
    name=esc(c['name']); raw=c.get('tagline') or ''
    if 'Demo / unclaimed' in raw or 'Sleeps 18' in raw: raw=''
    raw=raw.split('\n')[0].split('|')[0].strip()
    if len(raw)<25 and c.get('offers'): raw=c['offers'][0]['name'].split(';')[0]
    if len(raw)<25: raw=f"{c.get('category') or 'Business'} in {re.sub(r'.*?, ','',c.get('location') or '')}".strip()
    tag=esc(raw[:240])
    offers=[]
    for o in c.get('offers') or []:
        for part in re.split(r';\s*',o['name']):
            part=part
            part=clean(part)
            if len(part)>12 and 'owner-confirm' not in part and 'partner page' not in part: offers.append(part)
    offers=list(dict.fromkeys(offers))[:8]
    def var(p):
        im=Image.open(p).convert('L').resize((60,40)); px=list(im.getdata()); m=sum(px)/len(px)
        return sum((x-m)**2 for x in px)/len(px)
    hero_img=max(imgs,key=var) if imgs else None
    hero=f'<img src="img/{hero_img.name}" alt="{name}">' if hero_img else ''
    gal=''.join(f'<img src="img/{p.name}" alt="{name} photo" loading="lazy">' for p in imgs if p!=hero_img)
    _caller=f'https://caller.nostlink.duckdns.org/?npub={tenant_npub(slug)}&company={slug}&name={urllib.parse.quote(c["name"])}&auto=1'  # actual door + tenant
    doors=[('Ask a question','Talk to the agent, grounded in this company’s DNA book.',_caller),
           ('DNA Book','Offers, voice, imagery and doors — the full company book.','book.html'),
           ('Phone','Agent identity and phone bridge.',f'https://phone.nostlink.duckdns.org/?company={slug}&npub={tenant_npub(slug)}'),
           ('Mesh','Message or call the agent over the NostLink relay.',f'https://mesh.nostlink.duckdns.org/?company={slug}&npub={tenant_npub(slug)}')]
    cards=''.join(f'<div class="card"><a href="{h}"><span class="k">Door</span><h3>{t}</h3><p>{p}</p></a></div>' for t,p,h in doors)
    off=''.join(f'<div class="card"><span class="k">{esc(c.get("category") or "Offer")}</span><h3 style="font-size:18px;line-height:1.4">{esc(o)}</h3></div>' for o in offers)
    chan=[]
    for u in c.get('channels') or []:
        if any(x in u for x in ('share','login','intent','sharer','sda_xdinfo')): continue
        if u.rstrip('/').endswith(('profile.php','facebook.com')) or 'youtube.com/U' in u: continue
        lab=re.sub(r'^https?://(www\.|web\.)?','',u).split('/')[0].split('.')[0].title()
        if lab in [x.split('>')[1].split('<')[0] for x in chan]: continue
        chan.append(f'<a href="{esc(u.replace("http://","https://"))}" rel="noopener">{esc(lab)}</a>')
    ph=re.sub(r'[^+0-9]','',c.get('phone') or '')
    contact=' · '.join(x for x in [esc(re.sub(r' \(site also.*','',c.get('location') or '')),(f'<a href="tel:{ph}">{esc(c.get("phone"))}</a>' if ph else '')] if x)
    stats=''
    if arch=='corporate':
        stats='<div class="stats">'+''.join(f'<div><b>{esc(x)}</b></div>' for x in
          [c.get('category') or '',c.get('location') or '',c.get('phone') or ''] if x)+'</div>'
    hero_txt=f"""<div class="txt"><p class="kicker">{esc(c.get('category') or '')}</p>
<h1>{name}</h1>{f'<p class="lede">{tag}</p>' if tag else ''}
<a class="btn" href="{_caller}">Ask a question</a><a class="btn ghost" href="book.html">DNA Book</a>
{f'<a class="btn ghost" href="{esc(c["website"])}" rel="noopener">Official website</a>' if c.get('website') else ''}</div>"""
    hero_html=(f'<div class="hero">{hero_txt}{hero}</div>' if arch in('editorial','corporate')
               else f'<div class="hero">{hero}{hero_txt}</div>')
    v=sum(slug.encode())%3
    variant=f".hero .txt{{text-align:{['left','left','center'][v]}}}.card,.gal img{{border-radius:{[6,18,30][v]}px}}h1{{letter-spacing:{['-.02em','0','.01em'][v]}}}.kicker{{text-shadow:0 1px 8px #0009}}"
    doc=f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{name} · NostLink Directory</title>
<link rel="icon" href="https://nostlink.duckdns.org/brand/favicon.ico">
<style>:root{{{palette_css_vars(slug)}--a:{a};--b:{b}}}{BASE}{CSS[arch]}{variant}</style></head><body>
<header><span class="brand">{name}</span><span class="badge">Demo · unclaimed</span>
<nav><a href="./">Main</a><a href="book.html">DNA Book</a><a href="{_caller}">Caller</a>
<a href="https://phone.nostlink.duckdns.org/?company={slug}&npub={tenant_npub(slug)}">Phone</a><a href="https://mesh.nostlink.duckdns.org/?company={slug}&npub={tenant_npub(slug)}">Mesh</a>
<a href="https://directory.nostlink.duckdns.org/">Directory</a></nav></header>
{hero_html}
{f'<section><h2>Offers &amp; services</h2><div class="grid">{off}</div></section>' if off else ''}
{f'<section><h2>In their own imagery</h2><div class="gal">{gal}</div></section>' if gal else ''}
<section><h2>Ways in</h2>{stats}<div class="grid">{cards}</div></section>
<footer>{contact}{' · '+' · '.join(chan) if chan else ''}<br>
Demo / unclaimed — built from {name}’s extracted DNA ({src}), not owner-confirmed.
Hosted in the <a href="https://directory.nostlink.duckdns.org/">NostLink Directory</a>.</footer>
<script src="https://nostlink.duckdns.org/brand/menu.js" data-surface="company" data-company="{name}" defer></script>
</body></html>"""
    out=ROOT/'out'/slug/'site'/'index.html'; out.write_text(doc)
    return slug,arch,pal,src,len(imgs),len(offers),len(doc)
if __name__=='__main__':
    for slug in demo_agents():  # registry roster, excl. platform tenant
        if not (ROOT/'out'/slug/'company.json').exists():
            print('skip (no extraction yet):',slug); continue
        print(build(slug))
