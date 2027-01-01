#!/usr/bin/env python3
"""Rich-claims lane agent: deterministic HTML claim atomizer.

Ported 2027-01-01 into OMO (HelixMain line) from the dna-extractor
v0.8.0 reference implementation (read as reference; this is the OMO
copy). Finding that motivated it: original Conga extraction = 535
claims from this deterministic atomizer (headings 186, image alt 121,
hreflang 33, per-page meta/schema/palette/accessibility), 534/535 own
site, no LLM/manual. Tonight's schema lane yields 15 CARD fields.
Claims are the evidence layer BENEATH CARD fields: they never merge
into schema fields, never overwrite owner-confirmed values, null
stays null. Confidence <0.70 = owner-confirm/private, never public
(same MIN_PUBLIC_CONFIDENCE gate as pipeline.project_public).
Stdlib only. Robots honored, SSRF-guarded, no bypass, no credentials.
"""
from __future__ import annotations
import hashlib, heapq, ipaddress, json, os, re, socket, sys, time
from collections import Counter
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse, parse_qsl, urlencode, urlunparse
from urllib.request import Request, urlopen, build_opener, HTTPRedirectHandler
from urllib.robotparser import RobotFileParser

VERSION = "rich-claims/1.0 (atomizer port of dna-extractor 0.8.0)"
UA = f"NostLink-DNA-Extractor/{VERSION} (+draft CARD extraction; robots honored)"
MAX_BYTES = 2_000_000
SOCIAL = {"facebook.com": "facebook", "instagram.com": "instagram", "x.com": "x",
          "twitter.com": "x", "youtube.com": "youtube", "tiktok.com": "tiktok",
          "linkedin.com": "linkedin", "threads.net": "threads"}
CRITICAL = ["identity.name", "identity.phone", "identity.email", "identity.address",
            "identity.hours", "offers.items", "policies.allergen",
            "doors.booking", "doors.ordering"]
# Fields where differing values across sources are a genuine conflict to
# surface to the owner (never auto-resolved). Descriptive/page-variant
# fields (title, description, headings) legitimately differ per page.
SINGLETON = ["identity.name", "identity.hours", "offers.price_range",
             "visual.theme_color", "visual.logo"]  # language excluded: multilingual != conflict
# Legitimately multi-valued: many phones/emails/addresses can all be true.
# Not conflicts — owner picks a primary (suggestion scored, never auto-resolved).
MULTI_VALUE = ["identity.phone", "identity.email", "identity.address"]
RANK = {"schema": 40, "visible": 30, "meta": 20, "social": 10, "inferred": 5}
ORG_TYPES = {"Organization", "LocalBusiness", "Restaurant", "Museum",
             "TravelAgency", "RealEstateAgent", "HairSalon", "BarberShop",
             "BeautySalon", "Store", "Corporation", "NGO", "Hotel",
             "TouristAttraction", "MedicalClinic", "Dentist", "Physician",
             "EducationalOrganization", "GovernmentOrganization",
             "SportsOrganization", "PerformingGroup", "LibrarySystem"}
LAYERS = {
    "identity": ["identity.name", "identity.title", "identity.description",
                 "identity.language", "identity.schema_type", "identity.phone",
                 "identity.email", "identity.address", "identity.hours"],
    "brand": ["brand.headings", "brand.text_sample"],
    "voice": ["voice.tone"],
    "visual": ["visual.og_image", "visual.theme_color", "visual.icon",
               "visual.logo", "visual.logo_candidate", "visual.palette_candidate"],
    "sonic": ["sonic.identity"],
    "offers": ["offers.items", "offers.price_range"],
    "services": ["services.items"],
    "people": ["people.team"],
    "policies": ["policies.allergen"],
    "competitors": ["competitors.items"],
    "personas": ["personas.items"],
    "swot": ["swot.items"],
    "proof": ["proof.aggregate_rating"],
    "doors": ["doors.website", "doors.social", "doors.menu",
              "doors.ordering", "doors.booking"],
    "taxonomy": ["taxonomy.category"],
}
# First-scrape enrichment: reported as breadth, NOT in the 34-field core
# coverage denominator (keeps coverage comparable across versions).
ENRICHMENT_FIELDS = [
    "identity.og_title", "identity.og_description", "identity.og_type",
    "identity.locale", "identity.slogan", "identity.founded",
    "identity.language_alternates", "visual.favicon", "visual.manifest",
    "visual.manifest_app", "visual.image_alt", "accessibility.signals",
    "documents.items", "documents.text_sample", "doors.social_profile",
    "proof.review", "proof.award", "brand.knows_about", "brand.llms_txt",
    "services.area_served", "policies.payment", "site.robots",
    "site.sitemap", "site.manifest_theme"]
SKIP_EXT = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".ico", ".pdf",
            ".zip", ".css", ".js", ".mp4", ".mp3", ".xml", ".json", ".woff",
            ".woff2", ".ttf")
SKIP_PATH = ("login", "signin", "sign-in", "wp-admin", "admin", "cart",
             "checkout", "account", "register", "password")
PRIORITY_WORDS = {"menu": 50, "allergen": 45, "nutrition": 45, "order": 45,
                  "about": 40, "contact": 40, "location": 35, "hours": 35,
                  "service": 35, "pricing": 35, "plans": 35, "faq": 30,
                  "book": 30, "reserve": 30, "team": 25, "review": 25,
                  "testimonial": 25, "privacy": 15, "terms": 15,
                  "policy": 15, "gallery": 10, "blog": 5, "news": 5}


def now():
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Claim:
    field: str
    value: object
    source_url: str
    fetched_at: str
    extractor: str
    extractor_version: str
    evidence: str
    confidence: float
    status: str = "draft"
    source_kind: str = "visible"
    source_rank: int = 30
    sources: list = field(default_factory=list)

    def key(self):
        return (self.field, json.dumps(self.value, sort_keys=True, default=str))


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""; self.lang = None; self.meta = {}; self.canonical = None
        self.headings = []; self.links = []; self.images = []; self.icons = []
        self.jsonld = []; self.text = []; self.styles = []
        self.alternates = []; self.manifests = []; self.link_records = []
        self.aria_labels = 0; self.landmarks = 0; self._a = None
        self._tag = None; self._buf = []; self._skip = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag in ("script", "style", "noscript"):
            self._skip += 1
        if tag == "script" and "ld+json" in (a.get("type") or ""):
            self._tag = "jsonld"; self._buf = []
        elif tag == "style":
            self._tag = "style"; self._buf = []
        elif tag == "title":
            self._tag = "title"; self._buf = []
        elif tag in ("h1", "h2", "h3"):
            self._tag = tag; self._buf = []
        if tag == "meta":
            k = a.get("property") or a.get("name")
            if k and a.get("content"):
                self.meta[k.lower()] = a["content"].strip()
        if a.get("aria-label"):
            self.aria_labels += 1
        if tag in ("main", "nav", "header", "footer") or a.get("role") in (
                "main", "navigation", "banner", "contentinfo"):
            self.landmarks += 1
        if tag == "link":
            rel = (a.get("rel") or "").lower(); href = a.get("href")
            if href and "canonical" in rel:
                self.canonical = href
            if href and "alternate" in rel and a.get("hreflang"):
                self.alternates.append({"hreflang": a["hreflang"], "href": href})
            if href and "manifest" in rel:
                self.manifests.append(href)
            if href and "icon" in rel:
                self.icons.append({"rel": rel, "href": href,
                                   "sizes": a.get("sizes"), "type": a.get("type")})
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
            self._a = [a["href"], a.get("aria-label") or ""]
        if tag == "img" and a.get("src"):
            self.images.append({"src": a["src"], "alt": a.get("alt"),
                                "width": a.get("width"), "height": a.get("height")})
        if a.get("style"):
            self.styles.append(a["style"])

    def handle_endtag(self, tag):
        if tag == "a" and self._a:
            self.link_records.append({"href": self._a[0],
                                      "text": " ".join(self._a[1].split())[:120]})
            self._a = None
        if tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1
        if self._tag and ((self._tag == "jsonld" and tag == "script") or
                          (self._tag == "style" and tag == "style") or self._tag == tag):
            txt = (" ".join("".join(self._buf).split())
                   if self._tag != "jsonld" else "".join(self._buf))
            if self._tag == "title":
                self.title = txt
            elif self._tag in ("h1", "h2", "h3") and txt:
                self.headings.append({"level": self._tag, "text": txt})
            elif self._tag == "jsonld" and txt.strip():
                self.jsonld.append(txt)
            elif self._tag == "style":
                self.styles.append(txt)
            self._tag = None; self._buf = []

    def handle_data(self, data):
        if self._a is not None and data.strip():
            self._a[1] += " " + data.strip()
        if self._tag:
            self._buf.append(data)
        elif not self._skip and data.strip():
            self.text.append(data.strip())


# ------------------------------------------------------------ SSRF guard
class UnsafeUrl(ValueError):
    """Seed/redirect/sitemap URL refused by policy (scheme/host/IP)."""

def _resolve(host):
    return {info[4][0] for info in socket.getaddrinfo(host, None)}

def assert_public_url(url, resolver=_resolve):
    """http(s) only, no userinfo, host must resolve ONLY to global IPs.

    Blocks file:/ftp:/gopher: etc., credentials-in-URL, and SSRF to
    loopback/private/link-local/reserved targets (incl. cloud metadata
    169.254.169.254). Operator escape hatch for local dev fixtures:
    DNA_ALLOW_PRIVATE=1 (never set in hosted/multi-tenant use).
    Residual: DNS-rebinding TOCTOU between this check and connect;
    IP pinning would break TLS SNI/vhosts, so re-check on every redirect.
    """
    if any(ord(ch) <= 0x20 for ch in url):
        raise UnsafeUrl("URL contains whitespace/control characters")
    p = urlparse(url)
    if p.scheme not in ("http", "https"):
        raise UnsafeUrl(f"scheme not allowed: {p.scheme!r}")
    if p.username or p.password:
        raise UnsafeUrl("userinfo in URL not allowed")
    host = p.hostname
    if not host:
        raise UnsafeUrl("URL has no host")
    if os.environ.get("DNA_ALLOW_PRIVATE") == "1":
        return url
    try:
        ips = [ipaddress.ip_address(host)]
    except ValueError:
        try:
            ips = [ipaddress.ip_address(a) for a in resolver(host)]
        except Exception as e:
            raise UnsafeUrl(f"cannot resolve host {host}: {type(e).__name__}")
    # Deny-list, not strict is_global: fake-IP resolvers (corporate/VPN/
    # sandbox egress proxies) synthesize 198.18.0.0/15 benchmarking-range
    # answers for public hosts, and strict is_global breaks all fetching
    # there. 198.18/15 is not assigned to services; everything that can
    # actually reach internal infra is denied. DNA_STRICT_GLOBAL=1
    # restores strict is_global for hosted/multi-tenant deployment.
    fakeip = ipaddress.ip_network("198.18.0.0/15")
    shared = ipaddress.ip_network("100.64.0.0/10")  # CGNAT/Tailscale: is_private is False
    def _ok(ip):
        if os.environ.get("DNA_STRICT_GLOBAL") == "1":
            return ip.is_global
        if ip.version == 4 and ip in fakeip:
            return True
        if ip.version == 4 and ip in shared:
            return False
        return not (ip.is_loopback or ip.is_private or ip.is_link_local
                    or ip.is_multicast or ip.is_reserved
                    or ip.is_unspecified or getattr(ip, 'is_site_local', False))
    if not ips or not all(_ok(ip) for ip in ips):
        raise UnsafeUrl(f"host {host} resolves to non-public address(es): "
                        f"{sorted(str(i) for i in ips)}")
    return url

class _GuardedRedirect(HTTPRedirectHandler):
    max_redirections = 5
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        assert_public_url(newurl)  # every hop re-validated, incl. scheme
        return super().redirect_request(req, fp, code, msg, headers, newurl)

_OPENER = build_opener(_GuardedRedirect)


def fetch(url, timeout=15):
    assert_public_url(url)
    req = Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*;q=0.5"})
    with _OPENER.open(req, timeout=timeout) as r:
        body = r.read(MAX_BYTES + 1)[:MAX_BYTES]
        return r.geturl(), r.headers.get_content_type(), body


class Robots:
    """One robots.txt fetch per host; checked for every crawled URL."""
    def __init__(self, seed_url, fetcher=None):
        p = urlparse(seed_url)
        self.rp = RobotFileParser()
        self.rp.set_url(f"{p.scheme}://{p.netloc}/robots.txt")
        self.loaded = False
        self.summary = {"loaded": False, "sitemaps_declared": 0,
                        "disallow_rules": 0, "allow_rules": 0}
        try:
            assert_public_url(self.rp.url)
            req = Request(self.rp.url, headers={"User-Agent": UA})
            with _OPENER.open(req, timeout=10) as r:
                lines = r.read(200_000).decode("utf-8", "replace").splitlines()
            self.rp.parse(lines)
            self.loaded = True
            low = [ln.strip().lower() for ln in lines]
            self.summary = {
                "loaded": True,
                "sitemaps_declared": sum(1 for ln in low if ln.startswith("sitemap:")),
                "disallow_rules": sum(1 for ln in low if ln.startswith("disallow:")),
                "allow_rules": sum(1 for ln in low if ln.startswith("allow:")),
                "crawl_delay": self.delay()}
        except Exception:
            pass  # no robots.txt reachable = allowed by convention

    def allows(self, url):
        return self.rp.can_fetch(UA, url) if self.loaded else True

    def delay(self):
        try:
            d = self.rp.crawl_delay(UA) if self.loaded else None
        except Exception:
            d = None
        return min(float(d), 30.0) if d else None  # honor robots; cap only absurd values

    def sitemaps(self):
        try:
            return list(self.rp.sitemaps or []) if self.loaded else []
        except Exception:
            return []


def robots_allows(url):
    r = Robots(url)
    return r.allows(url), r.delay()


def walk_schema(obj, _depth=0):
    if _depth > 12:  # hostile JSON-LD nesting must not blow the stack
        return
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from walk_schema(v, _depth + 1)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_schema(v, _depth + 1)


def extract_page(url, html, fetched_at):
    page = Page(); page.feed(html)
    claims = []; seen = set()

    def add(field_, value, evidence, conf, status="draft", kind="visible"):
        if value in (None, "", [], {}):
            return
        c = Claim(field_, value, url, fetched_at, "deterministic-html", VERSION,
                  str(evidence)[:240], conf, status, kind, RANK[kind], [url])
        if c.key() not in seen:
            seen.add(c.key()); claims.append(c)

    m = page.meta
    add("identity.name", m.get("og:site_name"), "meta og:site_name", .8, kind="meta")
    add("identity.title", page.title, "<title>", .7, kind="meta")
    add("identity.description", m.get("description") or m.get("og:description"),
        "meta description", .75, kind="meta")
    add("identity.language", page.lang, "html lang", .9, kind="meta")
    p = urlparse(url)
    add("doors.website", f"{p.scheme}://{p.netloc}/", "canonical/seed origin", .9, kind="meta")
    add("visual.og_image", urljoin(url, m["og:image"]) if m.get("og:image") else None,
        "meta og:image", .85, kind="meta")
    add("visual.theme_color", m.get("theme-color"), "meta theme-color", .9, kind="meta")
    add("identity.og_title", m.get("og:title"), "meta og:title", .85, kind="meta")
    add("identity.og_description", m.get("og:description"), "meta og:description", .85, kind="meta")
    add("identity.og_type", m.get("og:type"), "meta og:type", .8, kind="meta")
    add("identity.locale", m.get("og:locale"), "meta og:locale", .8, kind="meta")
    if m.get("twitter:site"):
        add("doors.social_profile",
            {"platform": "x", "handle": m["twitter:site"].lstrip("@"),
             "url": "https://x.com/" + m["twitter:site"].lstrip("@")},
            "meta twitter:site (metadata only, profile not scraped)", .8, kind="meta")
    for alt in page.alternates[:12]:
        add("identity.language_alternates",
            {"hreflang": alt["hreflang"], "url": urljoin(url, alt["href"])},
            "link rel=alternate hreflang", .85, kind="meta")
    for man in page.manifests[:2]:
        add("visual.manifest", urljoin(url, man), "link rel=manifest", .85, kind="meta")
    for icon in page.icons:
        add("visual.icon", urljoin(url, icon["href"]), f"link rel={icon['rel']}", .8, kind="meta")
        add("visual.favicon",
            {"url": urljoin(url, icon["href"]), "rel": icon["rel"],
             "sizes": icon.get("sizes"), "type": icon.get("type")},
            f"link rel={icon['rel']} sizes={icon.get('sizes')}", .8, kind="meta")
    for h in page.headings[:30]:
        add("brand.headings", h, f"<{h['level']}>", .65, kind="visible")
    for raw in page.jsonld:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            continue
        for node in walk_schema(data):
            t = node.get("@type")
            if not t:
                continue
            add("identity.schema_type", t, "JSON-LD @type", .9, kind="schema")
            types = t if isinstance(t, list) else [t]
            if any(x in ("MenuItem", "Product", "Service", "Offer", "Menu",
                         "MenuSection", "FAQPage", "Question") for x in types):
                item = {k: node.get(k) for k in ("name", "description") if node.get(k)}
                offers = node.get("offers")
                if isinstance(offers, dict) and offers.get("price") is not None:
                    item["price"] = offers["price"]
                    item["priceCurrency"] = offers.get("priceCurrency")
                if node.get("price") is not None:
                    item["price"] = node["price"]
                if item.get("name"):
                    add("offers.items", item, f"JSON-LD {types[0]}", .88, kind="schema")
                continue
            agg = node.get("aggregateRating")
            if isinstance(agg, dict) and agg.get("ratingValue") is not None:
                add("proof.aggregate_rating",
                    {k: agg.get(k) for k in ("ratingValue", "reviewCount",
                                             "bestRating", "worstRating") if agg.get(k) is not None},
                    "JSON-LD aggregateRating (vendor-published)", .7, kind="schema")
            if "Review" in types and isinstance(node.get("reviewRating"), dict):
                rr = node["reviewRating"]
                add("proof.review",
                    {k: rr.get(k) for k in ("ratingValue", "bestRating", "worstRating")
                     if rr.get(k) is not None} |
                    ({"datePublished": node["datePublished"]} if node.get("datePublished") else {}),
                    "JSON-LD Review rating (vendor-published; author/body not copied)",
                    .65, kind="schema")
            # Only organization-like nodes may claim identity; WebPage/Person/
            # Place/Breadcrumb names polluted identity.name in benchmark.
            if not any(x in ORG_TYPES or x.endswith(("Business", "Organization"))
                       for x in types):
                continue
            add("identity.name", node.get("name"), "JSON-LD name", .92, kind="schema")
            add("identity.description", node.get("description"), "JSON-LD description", .9, kind="schema")
            add("identity.phone", node.get("telephone"), "JSON-LD telephone", .92, kind="schema")
            add("identity.email", node.get("email"), "JSON-LD email", .92, kind="schema")
            add("identity.hours", node.get("openingHours") or node.get("openingHoursSpecification"),
                "JSON-LD openingHours", .9, kind="schema")
            addr = node.get("address")
            if isinstance(addr, dict):
                add("identity.address", {k: addr.get(k) for k in
                    ("streetAddress", "addressLocality", "addressRegion",
                     "postalCode", "addressCountry") if addr.get(k)},
                    "JSON-LD address", .92, kind="schema")
            elif addr:
                add("identity.address", addr, "JSON-LD address", .85, kind="schema")
            logo = node.get("logo")
            if isinstance(logo, dict):
                logo = logo.get("url")
            add("visual.logo", urljoin(url, logo) if logo else None, "JSON-LD logo", .92, kind="schema")
            for s in node.get("sameAs") or []:
                add("doors.social", s, "JSON-LD sameAs", .92, kind="schema")
            add("offers.price_range", node.get("priceRange"), "JSON-LD priceRange", .9, kind="schema")
            add("identity.slogan", node.get("slogan"), "JSON-LD slogan", .9, kind="schema")
            add("identity.founded", node.get("foundingDate"), "JSON-LD foundingDate", .9, kind="schema")
            for aw in ([node["award"]] if isinstance(node.get("award"), str)
                       else node.get("award") or []):
                add("proof.award", aw, "JSON-LD award (vendor-published)", .7, kind="schema")
            for ka in ([node["knowsAbout"]] if isinstance(node.get("knowsAbout"), str)
                       else node.get("knowsAbout") or []):
                if isinstance(ka, str):
                    add("brand.knows_about", ka, "JSON-LD knowsAbout", .85, kind="schema")
            area = node.get("areaServed")
            if isinstance(area, (str, dict)):
                add("services.area_served",
                    area.get("name") if isinstance(area, dict) else area,
                    "JSON-LD areaServed", .85, kind="schema")
            add("policies.payment", node.get("paymentAccepted"),
                "JSON-LD paymentAccepted", .85, kind="schema")
            cp = node.get("contactPoint")
            for c in ([cp] if isinstance(cp, dict) else cp or []):
                if isinstance(c, dict):
                    add("identity.phone", c.get("telephone"), "JSON-LD contactPoint", .9, kind="schema")
                    add("identity.email", c.get("email"), "JSON-LD contactPoint", .9, kind="schema")
            add("doors.menu", urljoin(url, node["menu"]) if isinstance(node.get("menu"), str) else None,
                "JSON-LD menu", .9, kind="schema")
    for href in page.links:
        full = urljoin(url, href)
        host = urlparse(full).netloc.lower().removeprefix("www.")
        for dom, name in SOCIAL.items():
            if host == dom or host.endswith("." + dom):
                add("doors.social", full.split("?")[0], f"link to {name}", .8, kind="social")
        low = full.lower()
        for kw, field_ in (("order", "doors.ordering"), ("book", "doors.booking"),
                           ("menu", "doors.menu"), ("reserve", "doors.booking")):
            if kw not in low:
                continue
            if urlparse(full).netloc == urlparse(url).netloc:
                add(field_, full, f"link containing '{kw}'", .55, "inferred", kind="visible")
            elif kw in ("order", "book", "reserve") and host not in SOCIAL:
                # External ordering/booking platform (POS/Booksy/etc.) is
                # still the business's door; lower confidence, owner confirms.
                add(field_, full.split("?")[0],
                    f"external link containing '{kw}'", .45, "inferred", kind="visible")
    for rec in page.link_records:
        full = urljoin(url, rec["href"])
        host = urlparse(full).netloc.lower().removeprefix("www.")
        for dom, name in SOCIAL.items():
            if host == dom or host.endswith("." + dom):
                parts = [x for x in urlparse(full).path.split("/") if x]
                if parts and parts[0] not in ("sharer", "share", "intent", "dialog"):
                    add("doors.social_profile",
                        {"platform": name, "handle": parts[0].lstrip("@"),
                         "url": full.split("?")[0]},
                        f"profile link metadata only ({name} not scraped)",
                        .8, kind="social")
        if urlparse(full).path.lower().endswith(".pdf") and same_host(full, url):
            add("documents.items",
                {"url": full.split("?")[0], "title": rec["text"] or None,
                 "kind": "pdf"},
                "same-site PDF link", .75, kind="visible")
    colors = Counter(c.lower() for s in page.styles
                     for c in re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", s))
    for color, n in colors.most_common(12):
        add("visual.palette_candidate", {"color": color, "occurrences": n},
            "CSS hex color", .6, "inferred", kind="inferred")
    text = " ".join(page.text)
    for ph in sorted(set(re.findall(r"(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}", text)))[:5]:
        add("identity.phone", ph.strip(), "visible page text", .7, kind="visible")
    for em in sorted(set(re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", text)))[:5]:
        add("identity.email", em.rstrip("."), "visible page text", .7, kind="visible")
    for img in page.images[:40]:
        alt = img["alt"] or ""
        if "logo" in (img["src"] + alt).lower():
            add("visual.logo_candidate", urljoin(url, img["src"]),
                f"img alt={alt!r}", .65, "inferred", kind="inferred")
        if len(alt.strip()) >= 3:
            add("visual.image_alt",
                {"src": urljoin(url, img["src"]), "alt": alt.strip()[:200]},
                "img alt attribute", .7, kind="visible")
    if page.images or page.lang:
        with_alt = sum(1 for i in page.images if i["alt"] is not None)
        add("accessibility.signals",
            {"html_lang": page.lang, "viewport": bool(m.get("viewport")),
             "images": len(page.images), "images_with_alt_attr": with_alt,
             "alt_coverage_pct": round(100 * with_alt / len(page.images), 1) if page.images else None,
             "aria_labels": page.aria_labels, "landmarks": page.landmarks},
            "html lang/viewport/img alt/aria/landmark scan", .8, kind="visible")
    add("brand.text_sample", text[:600], "visible text sample", .5, "inferred", kind="visible")
    return claims, page.links


def extract(url, html, fetched_at):
    return extract_page(url, html, fetched_at)[0]


# ---------- multi-source gather ----------

def normalize_url(url):
    p = urlparse(url)
    q = [(k, v) for k, v in parse_qsl(p.query)
         if not k.lower().startswith(("utm_", "fbclid", "gclid"))]
    path = re.sub(r"/index\.html?$", "/", p.path) or "/"
    return urlunparse((p.scheme.lower(), p.netloc.lower(), path, "",
                       urlencode(q), ""))


def same_host(a, b):
    ha = urlparse(a).netloc.lower().removeprefix("www.")
    hb = urlparse(b).netloc.lower().removeprefix("www.")
    return ha == hb


def crawlable(url, seed):
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not same_host(url, seed):
        return False
    if p.path.lower().endswith(SKIP_EXT):
        return False
    if any(w in p.path.lower() for w in SKIP_PATH):
        return False
    return True


def url_priority(url):
    path = urlparse(url).path.lower()
    if path in ("", "/"):
        return 100
    return sum(w for word, w in PRIORITY_WORDS.items() if word in path)


def parse_sitemap(xml_text):
    """Return (page_urls, nested_sitemap_urls) from sitemap XML."""
    locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", xml_text)
    if "<sitemapindex" in xml_text:
        return [], locs
    return locs, []


def discover_sitemaps(seed, robots, fetcher=fetch, max_docs=5, max_urls=500, meta=None):
    p = urlparse(seed)
    candidates = list(robots.sitemaps()) if robots else []
    candidates += [f"{p.scheme}://{p.netloc}/sitemap.xml",
                   f"{p.scheme}://{p.netloc}/sitemap_index.xml"]
    urls, docs, errors, seen_docs = [], [], [], set()
    queue = list(dict.fromkeys(candidates))
    while queue and len(docs) < max_docs and len(urls) < max_urls:
        doc = queue.pop(0)
        if doc in seen_docs:
            continue
        seen_docs.add(doc)
        if not same_host(doc, seed):
            errors.append({"url": doc, "error": "off-host sitemap skipped (policy)"})
            continue
        if robots and not robots.allows(doc):
            errors.append({"url": doc, "error": "robots-disallowed"})
            continue
        try:
            final, ctype, body = fetcher(doc)
        except Exception as e:
            errors.append({"url": doc, "error": type(e).__name__})
            continue
        if b"<loc>" not in body:
            errors.append({"url": doc, "error": "not-a-sitemap"})
            continue
        docs.append(final)
        if meta is not None:
            meta.setdefault("lastmods", []).extend(
                re.findall(r"<lastmod>\s*([^<\s]+)\s*</lastmod>",
                           body.decode("utf-8", "replace")))
        pages, nested = parse_sitemap(body.decode("utf-8", "replace"))
        urls += [u for u in pages if crawlable(u, seed)]
        queue += [u for u in nested if same_host(u, seed)]
    return list(dict.fromkeys(urls))[:max_urls], docs, errors


def normalize_value(field_, value):
    if field_ == "identity.phone":
        digits = re.sub(r"\D", "", str(value))
        return digits[-10:] if len(digits) >= 10 else digits
    if field_ == "identity.email":
        return str(value).strip().lower().rstrip(".")
    if field_ == "identity.language":
        return str(value).strip().lower().split("-")[0]
    if field_ in ("doors.social", "doors.website", "doors.menu",
                  "doors.ordering", "doors.booking", "visual.logo",
                  "visual.og_image", "visual.icon", "visual.logo_candidate",
                  "visual.manifest"):
        p = urlparse(str(value))
        return f"{p.netloc.lower().removeprefix('www.')}{p.path.rstrip('/')}".lower()
    if field_ == "offers.items" and isinstance(value, dict):
        return json.dumps({"name": str(value.get("name", "")).strip().lower(),
                           "price": value.get("price")}, sort_keys=True)
    if field_ == "visual.palette_candidate" and isinstance(value, dict):
        return str(value.get("color", "")).lower()
    if isinstance(value, dict):
        return json.dumps({k: re.sub(r"\s+", " ", str(v)).strip().lower()
                           for k, v in sorted(value.items())}, sort_keys=True)
    if isinstance(value, list):
        return json.dumps([normalize_value(field_, v) for v in value], sort_keys=True)
    return re.sub(r"[^a-z0-9]+", " ", str(value).lower()).strip()


def merge_claims(claims):
    """Dedupe across sources; keep highest-ranked claim, accumulate sources."""
    best = {}
    for c in claims:
        k = (c.field, normalize_value(c.field, c.value))
        cur = best.get(k)
        if cur is None:
            c.sources = list(dict.fromkeys(c.sources or [c.source_url]))
            best[k] = c
        else:
            for s in (c.sources or [c.source_url]):
                if s not in cur.sources:
                    cur.sources.append(s)
            if (c.source_rank, c.confidence) > (cur.source_rank, cur.confidence):
                c.sources = cur.sources
                best[k] = c
    merged = sorted(best.values(),
                    key=lambda c: (c.field, -c.source_rank, -c.confidence,
                                   str(c.value)[:60]))
    return merged, len(claims) - len(merged)


def primary_picks(claims):
    """Score multi-value candidates; suggest a primary, owner confirms.
    Score = source_rank + confidence*10 + min(sources,12). Deterministic."""
    by = {}
    for c in claims:
        if c.field in MULTI_VALUE:
            by.setdefault(c.field, []).append(c)
    picks = {}
    for f, cs in by.items():
        # collapse normalized duplicates, keep best
        best = {}
        for c in cs:
            k = normalize_value(f, c.value)
            score = c.source_rank + round(c.confidence * 10, 2) + min(len(c.sources or []), 12)
            if k not in best or score > best[k]["score"]:
                best[k] = {"value": c.value, "score": score,
                           "source_kind": c.source_kind, "source_rank": c.source_rank,
                           "confidence": c.confidence, "sources": len(c.sources or []),
                           "source_url": c.source_url, "evidence": c.evidence}
        ranked = sorted(best.values(), key=lambda d: -d["score"])
        picks[f] = {"primary_suggested": ranked[0]["value"],
                    "status": "suggested-owner-confirms" if len(ranked) > 1 else "single-value",
                    "candidates": ranked,
                    "note": "all values may be true; primary is a scored suggestion, never auto-resolved"}
    return picks


def fuse(claims):
    """Conflicts + nulls + owner questions over merged claims."""
    by = {}
    for c in claims:
        by.setdefault(c.field, []).append(c)
    conflicts, questions = [], []
    for f in SINGLETON:
        vals = {}
        for c in by.get(f, []):
            vals.setdefault(normalize_value(f, c.value), []).append(c)
        if len(vals) > 1:
            ranked = sorted(by[f], key=lambda c: (-c.source_rank, -c.confidence))
            conflicts.append({
                "field": f,
                "values": [c.value for c in ranked],
                "sources": [{"value": c.value, "source_url": c.source_url,
                             "source_kind": c.source_kind,
                             "source_rank": c.source_rank,
                             "confidence": c.confidence} for c in ranked],
                "preferred_by_rank": ranked[0].value,
                "note": "rank preference only — owner confirms, never auto-resolved"})
            questions.append(
                f"Multiple {f} values found — which is correct? "
                + " | ".join(str(c.value)[:80] for c in ranked))
    for f, pick in primary_picks(claims).items():
        if len(pick["candidates"]) > 1:
            questions.append(
                f"Multiple {f} values (all may be true) — confirm primary; "
                f"suggested: {pick['primary_suggested']} | alternates: "
                + " | ".join(str(c["value"])[:80] for c in pick["candidates"][1:]))
    # same offer item, differing price
    items = {}
    for c in by.get("offers.items", []):
        if isinstance(c.value, dict) and c.value.get("name"):
            items.setdefault(str(c.value["name"]).strip().lower(), []).append(c)
    for name, cs in items.items():
        prices = {str(c.value.get("price")) for c in cs if c.value.get("price") is not None}
        if len(prices) > 1:
            conflicts.append({"field": "offers.items.price", "item": name,
                              "values": sorted(prices),
                              "sources": [{"value": c.value, "source_url": c.source_url,
                                           "source_kind": c.source_kind,
                                           "source_rank": c.source_rank,
                                           "confidence": c.confidence} for c in cs]})
            questions.append(f"Offer '{name}' has multiple prices {sorted(prices)} — which is correct?")
    nulls = [f for f in CRITICAL if f not in by]
    for f in nulls:
        questions.append(f"{f} not found in public sources — owner to supply or confirm null.")
    return conflicts, nulls, questions


def coverage_report(claims, conflicts):
    by = {}
    for c in claims:
        by.setdefault(c.field, []).append(c)
    conflict_fields = {c["field"] for c in conflicts}
    layers, tot_e, tot_f, tot_n, tot_c = {}, 0, 0, 0, 0
    for layer, fields in LAYERS.items():
        detail = {}
        for f in fields:
            status = ("conflict" if f in conflict_fields else
                      "filled" if f in by else "null")
            detail[f] = {"status": status, "claims": len(by.get(f, [])),
                         "sources": len({s for c in by.get(f, []) for s in c.sources})}
        filled = sum(1 for f in fields if f in by)
        null = len(fields) - filled
        conf = sum(1 for f in fields if f in conflict_fields)
        layers[layer] = {"expected": len(fields), "filled": filled,
                         "null": null, "conflict": conf, "fields": detail}
        tot_e += len(fields); tot_f += filled; tot_n += null; tot_c += conf
    enrich_present = [f for f in ENRICHMENT_FIELDS if f in by]
    return {"enrichment": {"fields_present": enrich_present,
                           "present": len(enrich_present),
                           "tracked": len(ENRICHMENT_FIELDS),
                           "claims": sum(len(by.get(f, [])) for f in enrich_present)},
            "layers": layers,
            "totals": {"expected": tot_e, "filled": tot_f, "null": tot_n,
                       "conflict": tot_c,
                       "coverage_pct": round(100 * tot_f / tot_e, 1) if tot_e else 0}}


def enrich_first_scrape(seed, claims, robots, fetcher=fetch, delay=0.2,
                        sitemap_meta=None, max_pdfs=0):
    """Same-site enrichment: llms.txt, linked manifest, robots/sitemap
    metadata. PDF text is the docling lane's job in OMO, not duplicated
    here. Robots honored, same-host only, failures recorded not fatal."""
    out, errors, fetched = [], [], []
    origin = f"{urlparse(seed).scheme}://{urlparse(seed).netloc}"
    ts = now()
    def claim(field_, value, source, evidence, conf, kind="meta"):
        out.append(Claim(field_, value, source, ts, "first-scrape-enrichment",
                         VERSION, evidence[:240], conf, "draft", kind,
                         RANK[kind], [source]))
    def get(url):
        if not same_host(url, seed):
            errors.append({"url": url, "error": "off-host skipped (policy)"}); return None
        if robots and not robots.allows(url):
            errors.append({"url": url, "error": "robots-disallowed"}); return None
        if fetched and delay:
            time.sleep(delay)
        try:
            final, ctype, body = fetcher(url)
        except Exception as e:
            errors.append({"url": url, "error": type(e).__name__}); return None
        fetched.append(final)
        return final, ctype, body
    if robots is not None:
        claim("site.robots", dict(getattr(robots, "summary", {"loaded": None})),
              f"{origin}/robots.txt", "robots.txt rule counts (content not copied)", .9)
    if sitemap_meta is not None:
        lastmods = sorted(sitemap_meta.get("lastmods", []))
        claim("site.sitemap",
              {"docs": sitemap_meta.get("docs", []),
               "urls_found": sitemap_meta.get("urls_found", 0),
               "lastmod_earliest": lastmods[0] if lastmods else None,
               "lastmod_latest": lastmods[-1] if lastmods else None},
              (sitemap_meta.get("docs") or [f"{origin}/sitemap.xml"])[0],
              "sitemap documents + lastmod range", .9)
    r = get(f"{origin}/llms.txt")
    if r:
        final, ctype, body = r
        text = body.decode("utf-8", "replace")
        if text.strip() and "<html" not in text[:200].lower():
            heads = [ln.strip() for ln in text.splitlines()
                     if ln.strip().startswith("#")][:10]
            claim("brand.llms_txt",
                  {"url": final, "chars": len(text), "headings": heads,
                   "links": len(re.findall(r"\]\(https?://", text))},
                  final, heads[0] if heads else "llms.txt present", .85, "visible")
            claim("documents.text_sample",
                  {"url": final, "kind": "llms.txt", "text": text[:800]},
                  final, "llms.txt text sample", .7, "visible")
        else:
            errors.append({"url": final, "error": "llms.txt absent/not-text"})
    for man in list(dict.fromkeys(c.value for c in claims
                                  if c.field == "visual.manifest"))[:2]:
        r = get(man)
        if not r:
            continue
        final, ctype, body = r
        try:
            data = json.loads(body.decode("utf-8", "replace"))
        except Exception:
            errors.append({"url": final, "error": "manifest not JSON"}); continue
        app = {k: data.get(k) for k in ("name", "short_name", "display",
                                        "start_url", "description") if data.get(k)}
        app["icons"] = len(data.get("icons") or [])
        if app:
            claim("visual.manifest_app", app, final, "web app manifest", .9)
        theme = {k: data.get(k) for k in ("theme_color", "background_color")
                 if data.get(k)}
        if theme:
            claim("site.manifest_theme", theme, final, "manifest theme colors", .9)
    return out, {"enrichment_fetched": fetched, "enrichment_errors": errors,
                 "enrichment_claims": len(out)}



def gather(seed, max_pages=12, max_depth=2, delay=None, fetcher=fetch, robots=None):
    """Crawl seed + sitemap + internal links. Returns raw claims + report.
    The CARD is only emitted after this returns (gather-before-card gate)."""
    assert_public_url(seed)
    max_pages = max(1, min(int(max_pages), 50))
    max_depth = max(0, min(int(max_depth), 4))
    if delay is not None:
        delay = max(0.0, min(float(delay), 5.0))
    t0 = time.perf_counter()
    if robots is None:
        robots = Robots(seed)
    if not robots.allows(seed):
        raise SystemExit(f"robots.txt disallows {seed} for {UA} — stopping, no bypass.")
    polite = delay if delay is not None else (robots.delay() or 0.2)
    sitemap_meta = {}
    sitemap_urls, sitemap_docs, sitemap_errors = discover_sitemaps(
        seed, robots, fetcher, meta=sitemap_meta)
    sitemap_meta.update({"docs": sitemap_docs, "urls_found": len(sitemap_urls)})
    # priority queue: (-priority, seq, url, depth, via)
    heap, seq, queued = [], 0, set()

    def enqueue(url, depth, via, priority=None):
        nonlocal seq
        n = normalize_url(url)
        if n in queued or depth > max_depth or not crawlable(url, seed):
            return
        queued.add(n); seq += 1
        heapq.heappush(heap, (-(priority if priority is not None
                                else url_priority(url)), seq, url, depth, via))

    enqueue(seed, 0, "seed", priority=1000)
    for u in sitemap_urls:
        enqueue(u, 1, "sitemap")
    claims, pages, errors, skipped = [], [], [], []
    visited, discovered = set(), set(queued)
    first = True
    while heap and len(pages) + len(errors) < max_pages:
        negp, _, url, depth, via = heapq.heappop(heap)
        n = normalize_url(url)
        if n in visited:
            continue
        visited.add(n)
        if not robots.allows(url):
            skipped.append({"url": url, "reason": "robots-disallowed"})
            continue
        if not first and polite:
            time.sleep(polite)
        first = False
        t = time.perf_counter()
        try:
            final, ctype, body = fetcher(url)
        except Exception as e:
            errors.append({"url": url, "error": type(e).__name__, "via": via})
            continue
        if ctype and "html" not in ctype and "xml" not in ctype:
            skipped.append({"url": url, "reason": f"content-type {ctype}"})
            continue
        if not same_host(final, seed):
            if via == "seed":
                # Canonical host migration (e.g. collette.com -> gocollette.com):
                # adopt final host as effective seed; not a bypass.
                seed = final
                robots = Robots(final)  # honor new host's robots from here on
            else:
                skipped.append({"url": url, "reason": f"redirect off-host to {final}"})
                continue
        visited.add(normalize_url(final))
        page_claims, links = extract_page(final, body.decode("utf-8", "replace"), now())
        claims += page_claims
        pages.append({"url": final, "depth": depth, "via": via,
                      "claims": len(page_claims), "links": len(links),
                      "seconds": round(time.perf_counter() - t, 3)})
        for href in links:
            full = urljoin(final, href)
            if crawlable(full, seed):
                discovered.add(normalize_url(full))
                enqueue(full, depth + 1, "internal-link")
    enrich_claims, enrich_report = enrich_first_scrape(
        seed, claims, robots, fetcher, delay=polite, sitemap_meta=sitemap_meta)
    claims += enrich_claims
    cap_reached = bool(heap) and len(pages) + len(errors) >= max_pages
    report = {
        "seed": seed, "pages_crawled": len(pages), "pages": pages,
        "sitemap_docs": sitemap_docs, "sitemap_urls_found": len(sitemap_urls),
        "sitemap_errors": sitemap_errors,
        "internal_links_discovered": len(discovered),
        "queue_remaining": len(heap), "cap_reached": cap_reached,
        "max_pages": max_pages, "max_depth": max_depth,
        "polite_delay_seconds": polite,
        "errors": errors, "skipped": skipped,
        "enrichment": enrich_report,
        "raw_claims": len(claims),
        "gather_seconds": round(time.perf_counter() - t0, 3),
    }
    return claims, report



# ---------- lane-agent entry ----------

MIN_PUBLIC_CONFIDENCE = 0.70
CLAIM_PAGE_CAP = 40  # claim lane only; schema lane cap stays 12

def claim_visibility(c: dict) -> str:
    """<0.70 (or inferred status) = owner-confirm/private, never public."""
    if float(c.get("confidence", 0)) < MIN_PUBLIC_CONFIDENCE:
        return "confirm"
    if c.get("status") == "inferred":
        return "confirm"
    return "public-eligible"

def summarize_claims(claims: list[dict]) -> dict:
    by_field = Counter(c["field"] for c in claims)
    by_cat = Counter(c["field"].split(".")[0] for c in claims)
    vis = Counter(claim_visibility(c) for c in claims)
    return {"total": len(claims),
            "by_category": dict(by_cat.most_common()),
            "by_field": dict(by_field.most_common()),
            "visibility": dict(vis),
            "sources": len({c["source_url"] for c in claims})}

def run_rich_claims(url: str, max_pages: int = CLAIM_PAGE_CAP,
                    max_depth: int = 2, delay=None) -> dict:
    """Gather -> merge/dedupe -> claims evidence layer. Fail-closed:
    raises on robots-disallowed seed / zero pages; caller (lane agent)
    converts to ok=False, contributes nothing."""
    raw, crawl = gather(url, max_pages=max_pages, max_depth=max_depth,
                        delay=delay)
    if not crawl["pages"]:
        raise RuntimeError(f"no pages gathered from {url}: {crawl['errors'][:3]}")
    claims, deduped = merge_claims(raw)
    conflicts, nulls, questions = fuse(claims)
    dicts = []
    for c in claims:
        d = asdict(c)
        d["lane"] = "rich-claims"
        d["visibility"] = claim_visibility(d)
        dicts.append(d)
    return {"lane": "rich-claims", "ok": True, "url": crawl["seed"],
            "claims": dicts, "summary": summarize_claims(dicts),
            "raw_claims": len(raw), "deduped": deduped,
            "conflicts": conflicts, "nulls": nulls,
            "owner_questions": questions,
            "crawl": {k: crawl[k] for k in
                      ("pages_crawled", "sitemap_urls_found",
                       "internal_links_discovered", "queue_remaining",
                       "cap_reached", "max_pages", "errors", "skipped",
                       "gather_seconds")},
            "pages": crawl["pages"]}

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="rich-claims lane (staging)")
    ap.add_argument("url")
    ap.add_argument("--max-pages", type=int, default=CLAIM_PAGE_CAP)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    res = run_rich_claims(a.url, max_pages=a.max_pages)
    if a.out:
        with open(a.out, "w") as fh:
            json.dump(res, fh, indent=2, default=str)
    print(json.dumps({k: res[k] for k in
                      ("lane", "ok", "url", "summary", "raw_claims",
                       "deduped", "nulls")}, indent=2, default=str))
