#!/usr/bin/env python3
"""NostLink client-instance export/restore (TASK 4d).

Packages ONE company from the existing NostLink layout into a portable,
secret-free tarball, and restores/verifies such a tarball anywhere:

  export  <slug> [--out DIR]     build tarball from /opt/helixmain sources
  restore <tarball> <dest-dir>   extract + full verification (hashes, card,
                                 pages, internal links, local HTTP serve,
                                 agent smoke test)
  verify  <tarball>              restore into a clean temp dir + verify

Allowlist only: files are named explicitly below. *.bak*, *.env*, tokens,
keys and anything not listed can never enter the tarball. A secret-pattern
sweep runs over the staging tree before tarring and aborts on any hit
(file + pattern name only are reported, never matched values).

Layers inside the tarball:
  public/   webroot-safe: landing, DNA book, doors, CARD.md, public card.json, img/
  private/  NEVER webroot: full card.json (w/ proof), claims, client-book, scorecard
  agent/    agent.py + its card.json + agent-config.json (no secrets; npub/phone null)
  manifest.json, README-EXPORT.md, restore.py (copy of this tool)
"""
import argparse, hashlib, io, json, pathlib, re, shutil, subprocess, sys
import tarfile, tempfile, threading, urllib.request
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

EXPORT_FORMAT_VERSION = 1
COMPANIES = pathlib.Path("/opt/helixmain/companies")
DEMO = pathlib.Path("/opt/helixmain/nostlink-site/demo")

# (source-relative-to-company-or-demo, dest-in-tarball, layer, required)
PUBLIC_FILES = ["index.html", "book.html", "caller.html", "phone.html",
                "mesh.html", "tour.html", "scorecard.html", "CARD.md", "card.json"]
PRIVATE_FILES = ["card.json", "claims.json", "client-book.html",
                 "scorecard.html", "scorecard.json"]

SECRET_PATTERNS = {
    "nostr_nsec": r"nsec1[0-9a-z]{20,}",
    "private_key_block": r"BEGIN [A-Z ]*PRIVATE KEY",
    "openai_style_sk": r"\bsk-[A-Za-z0-9_-]{16,}",
    "aws_akia": r"AKIA[0-9A-Z]{16}",
    "github_token": r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}",
    "slack_token": r"xox[baprs]-[A-Za-z0-9-]{10,}",
    "bearer_token": r"Bearer\s+[A-Za-z0-9._-]{20,}",
    "api_key_assign": r"(?i)api[_-]?key\s*[:=]\s*[\"'][^\"']{8,}",
    "password_assign": r"(?i)password\s*[:=]\s*[\"'][^\"']{4,}",
    "secret_token_assign": r"(?i)(secret|token)\s*[:=]\s*[\"'][A-Za-z0-9._-]{16,}",
}
FORBIDDEN_NAMES = re.compile(r"(?i)(\.env($|\.)|\.pem$|\.key$|id_rsa|token$|secret|credential|\.bak)")

def sha256(p): return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

def secret_sweep(root):
    """Return (files_scanned, [(relpath, pattern_name), ...]). Never returns values."""
    hits, scanned = [], 0
    for p in sorted(pathlib.Path(root).rglob("*")):
        if not p.is_file():
            continue
        rel = str(p.relative_to(root))
        if FORBIDDEN_NAMES.search(p.name):
            hits.append((rel, "forbidden_filename")); continue
        if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".gif", ".webp", ".ico"):
            continue
        scanned += 1
        text = p.read_text(errors="ignore")
        for name, pat in SECRET_PATTERNS.items():
            if re.search(pat, text):
                hits.append((rel, name))
    return scanned, hits

def card_version(card_md_text):
    m = re.search(r"(?m)^version:\s*(\S+)", card_md_text)
    return m.group(1) if m else None

README = """# NostLink client instance export — {name} ({slug})

Export format v{fmt}, created {created}. Status: {status} (demo/unclaimed
unless the owner has claimed it — check manifest.json).

## Layout
- `public/`  — webroot-safe: landing (`index.html`), DNA book (`book.html`),
  doors (`caller/phone/mesh/tour.html`), `CARD.md`, public `card.json`, `img/`.
  Serve this directory as the company site root.
- `private/` — NEVER put on a webroot: full `card.json` (with review proof),
  `claims.json`, private `client-book.html`, `scorecard.html/.json`.
  Deliver to the owner through an authenticated channel only.
- `agent/`   — `agent.py` (CARD-grounded, fail-closed demo agent; reads the
  `card.json` beside it) + `agent-config.json`. No secrets, no keys.
- `manifest.json` — every file with sha256 + size + layer, card version/hash,
  external references, secret-sweep result.
- `restore.py` — standalone restore/verify: `python3 restore.py restore <tarball> <dest>`
  or `python3 restore.py verify <tarball>`.

## External references (not in tarball)
Brand assets (`/brand/brand.css`, `menu.js`, favicon), the Directory, and the
caller/mesh hosts are shared NostLink services referenced by absolute URL.
A standalone instance must either keep pointing at them or re-host equivalents
and rewrite those URLs.

## What a real (claimed) client instance still needs — NOT in this export
1. Own hosting: a VPS (or seat on shared infra) + domain/DNS + TLS; deploy
   `public/` to the webroot, keep `private/` off it, run the agent service.
2. OpenBot seat/instance provisioning for the client's agents (model keys are
   the client's own accounts — never pooled, never shipped in an export).
3. Identity mint at claim: fresh mesh npub (keypair generated on the client's
   instance, nsec never exported) replacing the demo npub; phone number
   provisioning (Cartesia/SIP) — `phone` is null until then.
4. Owner confirmation pass: card is draft/unclaimed; prices stay null until
   owner-confirmed; owner questions in `claims.json` must be resolved,
   then card version bump + hash-chain entry.
5. Accounts/integrations the client funds themselves (voice, booking/calendar
   URL in CARD, payments) + authenticated delivery of the private book.
6. Booking is not wired by this export: no calendar/booking endpoint is
   included; add a confirmed booking URL to the CARD at onboarding.
"""

def do_export(slug, out_dir):
    company, demo = COMPANIES / slug, DEMO / slug
    for d in (company, demo):
        if not d.is_dir():
            sys.exit(f"FAIL missing source dir {d}")
    created = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    root_name = f"nostlink-client-{slug}-v{EXPORT_FORMAT_VERSION}-{stamp}"
    staging = pathlib.Path(tempfile.mkdtemp(prefix="nostlink-export-"))
    root = staging / root_name
    try:
        files_meta = []
        def add(src, dest_rel, layer):
            if not src.is_file():
                sys.exit(f"FAIL required source missing: {src}")
            dest = root / dest_rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            files_meta.append({"path": dest_rel, "layer": layer,
                               "sha256": sha256(dest), "size": dest.stat().st_size})
        for f in PUBLIC_FILES:
            add(demo / f, f"public/{f}", "public")
        for img in sorted((demo / "img").glob("*")):
            if img.is_file() and not FORBIDDEN_NAMES.search(img.name):
                add(img, f"public/img/{img.name}", "public")
        for f in PRIVATE_FILES:
            add(company / f, f"private/{f}", "private")
        add(company / "agent.py", "agent/agent.py", "agent")
        add(demo / "card.json", "agent/card.json", "agent")

        pub_card = json.loads((demo / "card.json").read_text())
        full_card = json.loads((company / "card.json").read_text())
        version = card_version((demo / "CARD.md").read_text())
        if not version or not pub_card.get("manifest_hash"):
            sys.exit("FAIL card version/hash missing in source")
        if pub_card["manifest_hash"] != full_card.get("manifest_hash"):
            sys.exit("FAIL public/private card manifest_hash mismatch")

        agent_cfg = {
            "slug": slug, "name": pub_card["identity"]["name"],
            "status": pub_card.get("status"), "card_version": version,
            "card_manifest_hash": pub_card["manifest_hash"],
            "agent": "agent.py (CARD-grounded, fail-closed; reads ./card.json)",
            "doors": pub_card.get("doors"),
            "mesh_npub": None, "phone": None,
            "note": "npub minted and phone provisioned at claim/onboard on the "
                    "client instance; no keys/secrets in this export. Model "
                    "pinned in the client's SID/OpenBot seat config, not here.",
        }
        cfg_path = root / "agent/agent-config.json"
        cfg_path.write_text(json.dumps(agent_cfg, indent=2) + "\n")
        files_meta.append({"path": "agent/agent-config.json", "layer": "agent",
                           "sha256": sha256(cfg_path), "size": cfg_path.stat().st_size})

        # self-contained restore tool + readme
        shutil.copy2(pathlib.Path(__file__).resolve(), root / "restore.py")
        (root / "README-EXPORT.md").write_text(README.format(
            name=pub_card["identity"]["name"], slug=slug, fmt=EXPORT_FORMAT_VERSION,
            created=created, status=pub_card.get("status")))
        for rel in ("restore.py", "README-EXPORT.md"):
            p = root / rel
            files_meta.append({"path": rel, "layer": "meta",
                               "sha256": sha256(p), "size": p.stat().st_size})

        scanned, hits = secret_sweep(root)
        if hits:
            for rel, pat in hits:
                print(f"SECRET-SWEEP HIT {rel} pattern={pat}")
            sys.exit("FAIL secret sweep: export aborted, no tarball written")
        print(f"secret-sweep: clean ({scanned} text files scanned, "
              f"{len(SECRET_PATTERNS)} patterns + forbidden filenames, 0 hits)")

        # external references actually present in public pages
        ext = set()
        for p in sorted((root / "public").glob("*.html")):
            for u in re.findall(r'(?:href|src)="(https?://[^"]+)"', p.read_text(errors="ignore")):
                if "nostlink.duckdns.org" in u:
                    ext.add(u.split("?")[0])
        manifest = {
            "export_format_version": EXPORT_FORMAT_VERSION, "slug": slug,
            "company": pub_card["identity"]["name"], "created_utc": created,
            "card": {"version": version, "manifest_hash": pub_card["manifest_hash"],
                     "status": pub_card.get("status"), "price": pub_card.get("price"),
                     "claims": pub_card.get("claims")},
            "layers": {"public": "webroot-safe", "private": "never webroot",
                       "agent": "no secrets", "meta": "manifest/readme/restore"},
            "files": sorted(files_meta, key=lambda x: x["path"]),
            "external_refs_nostlink": sorted(ext),
            "excluded_by_allowlist": ["*.bak*", "*.env*", "*token*", "*secret*",
                                      "*.pem/*.key/id_rsa*", "provider/API keys",
                                      "npub private keys (nsec)", "phone credentials"],
            "secret_sweep": {"patterns": sorted(SECRET_PATTERNS),
                             "files_scanned": scanned, "hits": 0, "result": "clean"},
        }
        (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

        out_dir = pathlib.Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
        tarball = out_dir / f"{root_name}.tar.gz"
        with tarfile.open(tarball, "w:gz") as tar:
            for p in sorted(root.rglob("*")):
                tar.add(p, arcname=str(p.relative_to(staging)), recursive=False)
        print(f"exported {tarball} ({tarball.stat().st_size} bytes, "
              f"{len(files_meta) + 1} files incl. manifest)")
        print(f"tarball sha256 {sha256(tarball)}")
        return tarball
    finally:
        shutil.rmtree(staging, ignore_errors=True)

def check_links(public_dir, slug):
    """Relative links must resolve locally; absolute demo links map to local
    files; other absolute URLs are external (counted, not fetched)."""
    problems, external, checked = [], 0, 0
    for page in sorted(public_dir.glob("*.html")):
        for u in re.findall(r'(?:href|src)="([^"]+)"', page.read_text(errors="ignore")):
            if u.startswith(("#", "tel:", "mailto:", "data:", "javascript:")):
                continue
            checked += 1
            demo_prefix = f"https://nostlink.duckdns.org/demo/{slug}/"
            if u.startswith(demo_prefix):
                rel = u[len(demo_prefix):].split("?")[0].split("#")[0] or "index.html"
                target = public_dir / rel
            elif u.startswith(("http://", "https://", "//")):
                external += 1; continue
            else:
                rel = u.split("?")[0].split("#")[0]
                target = public_dir / ("index.html" if rel in ("", "./") else rel)
            if not target.is_file():
                problems.append(f"{page.name} -> {u}")
    return checked, external, problems

def do_restore(tarball, dest):
    tarball, dest = pathlib.Path(tarball), pathlib.Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    with tarfile.open(tarball, "r:gz") as tar:
        for m in tar.getmembers():  # path-traversal guard
            if m.name.startswith("/") or ".." in pathlib.PurePosixPath(m.name).parts:
                sys.exit(f"FAIL unsafe path in tarball: {m.name}")
        tar.extractall(dest)
    roots = [p for p in dest.iterdir() if p.is_dir()]
    if len(roots) != 1:
        sys.exit(f"FAIL expected 1 root dir in tarball, got {[r.name for r in roots]}")
    root = roots[0]
    ok = []
    def check(label, cond, detail=""):
        print(f"{'PASS' if cond else 'FAIL'} {label}" + (f" — {detail}" if detail else ""))
        ok.append(bool(cond))

    manifest = json.loads((root / "manifest.json").read_text())
    check("manifest parses", True,
          f"slug={manifest['slug']} format=v{manifest['export_format_version']} "
          f"created={manifest['created_utc']}")
    bad = [f["path"] for f in manifest["files"]
           if not (root / f["path"]).is_file()
           or sha256(root / f["path"]) != f["sha256"]
           or (root / f["path"]).stat().st_size != f["size"]]
    check("manifest hashes+sizes", not bad,
          f"{len(manifest['files'])} files verified" + (f", bad={bad}" if bad else ""))
    scanned, hits = secret_sweep(root)
    check("secret sweep on restored tree", not hits,
          f"{scanned} text files, {len(hits)} hits")

    pub = json.loads((root / "public/card.json").read_text())
    priv = json.loads((root / "private/card.json").read_text())
    version = card_version((root / "public/CARD.md").read_text())
    check("card parses (public+private)", True,
          f"name={pub['identity']['name']} status={pub.get('status')} price={pub.get('price')}")
    check("card version+hash present & consistent",
          bool(version) and pub.get("manifest_hash") == priv.get("manifest_hash")
          == manifest["card"]["manifest_hash"] and version == manifest["card"]["version"],
          f"version={version} manifest_hash={pub.get('manifest_hash')}")
    check("private layer present, separate from public",
          (root / "private/client-book.html").is_file()
          and not (root / "public/client-book.html").exists()
          and not (root / "public/claims.json").exists())

    pages = ["index.html", "book.html", "caller.html", "phone.html",
             "mesh.html", "tour.html", "scorecard.html"]
    missing = [p for p in pages if not (root / "public" / p).is_file()]
    check("landing+doors+book pages exist", not missing, f"missing={missing}")
    checked, external, problems = check_links(root / "public", manifest["slug"])
    check("internal links resolve locally", not problems,
          f"{checked} links checked, {external} external (not fetched), broken={problems}")

    # serve public/ locally and GET every page
    handler = lambda *a, **k: SimpleHTTPRequestHandler(
        *a, directory=str(root / "public"), **k)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        codes = {}
        for p in pages + ["CARD.md", "card.json"]:
            with urllib.request.urlopen(
                    f"http://127.0.0.1:{srv.server_address[1]}/{p}", timeout=5) as r:
                codes[p] = r.status
        check("local HTTP serve of public/", all(c == 200 for c in codes.values()),
              str(codes))
    finally:
        srv.shutdown()

    def agent_ask(q):
        return subprocess.run([sys.executable, str(root / "agent/agent.py")],
                              input=q, capture_output=True, text=True, timeout=10).stdout.strip()
    hello, price = agent_ask("hello"), agent_ask("how much does it cost?")
    check("agent smoke (greeting + null-price refusal)",
          pub["identity"]["name"] in hello and "null" in price.lower(),
          f"hello={hello[:80]!r} price={price[:80]!r}")
    cfg = json.loads((root / "agent/agent-config.json").read_text())
    check("agent config: npub/phone null until claim",
          cfg["mesh_npub"] is None and cfg["phone"] is None)
    print(f"RESTORE {'ALL PASS' if all(ok) else 'FAILURES PRESENT'} "
          f"({sum(ok)}/{len(ok)}) root={root}")
    if not all(ok):
        sys.exit(1)
    return root

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export"); e.add_argument("slug")
    e.add_argument("--out", default="/opt/helixmain/exports")
    r = sub.add_parser("restore"); r.add_argument("tarball"); r.add_argument("dest")
    v = sub.add_parser("verify"); v.add_argument("tarball")
    a = ap.parse_args()
    if a.cmd == "export":
        do_export(a.slug, a.out)
    elif a.cmd == "restore":
        do_restore(a.tarball, a.dest)
    else:
        with tempfile.TemporaryDirectory(prefix="nostlink-verify-") as td:
            do_restore(a.tarball, td)

if __name__ == "__main__":
    main()
