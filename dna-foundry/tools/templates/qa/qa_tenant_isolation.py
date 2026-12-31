#!/usr/bin/env python3
"""QA gate: tenant output must contain ONLY that tenant's identity.

Usage: qa_tenant_isolation.py <slug> <file-or-dir> [...]
Fails (exit 1) if output contains: another tenant's npub/pubkey, the
legacy shared voice npub, NostLink npub/phone in a non-NostLink tenant,
or lacks the tenant's own npub (when checking door/card outputs use
--require-own). Also: qa_tenant_isolation.py --generators <py files...>
fails if generator source hard-codes any tenant npub or a tenant
roster (>=3 demo slugs/names; roster must derive from the registry).
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
import os
_REG_PATH = os.environ.get("NOSTLINK_IDENTITY_REGISTRY") or ("/opt/helixmain/identity/registry-public.json" if pathlib.Path("/opt/helixmain/identity/registry-public.json").exists() else str(ROOT / "identity-registry-public.json"))
REG = json.load(open(_REG_PATH))["agents"]
LEGACY_SHARED = "npub1c3pm7warxh556ljg8lxvylj3gn3lgeransv3w8vk6vwkmp5lcchqczgar9"
NOSTLINK_PHONE = "218-231-0953"

def texts(paths):
    for p in paths:
        p = pathlib.Path(p)
        files = [p] if p.is_file() else [f for f in p.rglob("*") if f.is_file() and f.suffix in (".html", ".json", ".md", ".js", ".py", ".txt")]
        for f in files:
            try: yield f, f.read_text(errors="ignore")
            except Exception: pass

def main(argv):
    fails = []
    if argv and argv[0] == "--generators":
        all_npubs = {a["npub"] for a in REG.values()} | {LEGACY_SHARED}
        # Roster must come from the registry: >=3 distinct demo slugs or
        # demo names in one source file is a hard-coded tenant list.
        demo = {s: a for s, a in REG.items() if s != "nostlink"}
        for f, t in texts(argv[1:]):
            for n in all_npubs:
                if n in t: fails.append(f"{f}: hard-coded tenant npub {n[:18]}…")
            hit_slugs = sorted(s for s in demo if s in t)
            if len(hit_slugs) >= 3:
                fails.append(f"{f}: hard-coded tenant roster ({len(hit_slugs)} demo slugs: {', '.join(hit_slugs)}) — derive from identity registry")
            hit_names = sorted(a["name"] for a in demo.values() if a["name"] in t)
            if len(hit_names) >= 3:
                fails.append(f"{f}: hard-coded tenant roster ({len(hit_names)} demo names) — derive from identity registry")
    else:
        require_own = "--require-own" in argv
        argv = [a for a in argv if a != "--require-own"]
        slug, paths = argv[0], argv[1:]
        own = REG[slug]
        others = {s: a for s, a in REG.items() if s != slug}
        found_own = False
        for f, t in texts(paths):
            if own["npub"] in t: found_own = True
            if LEGACY_SHARED in t and slug != "nostlink":
                fails.append(f"{f}: legacy shared voice npub in {slug} output")
            for s, a in others.items():
                if a["npub"] in t: fails.append(f"{f}: contains {s} npub in {slug} output")
                if a["pubkey_hex"] in t: fails.append(f"{f}: contains {s} pubkey in {slug} output")
            if slug != "nostlink" and NOSTLINK_PHONE in t:
                fails.append(f"{f}: NostLink phone number in {slug} output")
        if require_own and not found_own:
            fails.append(f"{slug}: own npub missing from output")
    if fails:
        print("QA FAIL tenant isolation:"); [print(" -", x) for x in fails]; return 1
    print("QA PASS tenant isolation"); return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
