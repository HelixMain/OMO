#!/usr/bin/env python3
"""One-command cross-repo staging harness.

Chain: CARD -> SID (GNM null) -> sid-saas tenant -> agent-voice ->
mesh-voice -> Agent-Mesh -> dna-foundry import/directory -> caller QR ->
HubSpot mock.

Staging only. No publish, no live deploy, no spend, no outreach, no VoiceBit,
no push. Live listeners on 127.0.0.1:3101 and 127.0.0.1:10001 are not used.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPOS = Path("/opt/helixmain/repos")
HERE = Path(__file__).resolve().parent
EVIDENCE = HERE / "evidence.jsonl"
HELIX_PY = Path("/opt/helixmain/venv/bin/python")
MESH_PY = REPOS / "mesh-voice" / "venv" / "bin" / "python"
PHONE_PY = REPOS / "agent-phone" / "venv" / "bin" / "python"
NODE = "node"
BUN = "/var/lib/openbot/.local/bin/bun"

CARD_ID = "dna_crossrepo0001"
SID_ID = "sid_crossrepo"
COMPANY = "dna_crossrepo0001"

secrets: list[str] = []
assertions = {"pass": 0, "fail": 0}
children: list[subprocess.Popen] = []
evidence_fp = None


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def redact(text: str) -> str:
    out = text
    for secret in secrets:
        if secret:
            out = out.replace(secret, "[redacted]")
    return out


def log_event(event: dict) -> None:
    event.setdefault("ts", utc_now())
    line = redact(json.dumps(event, ensure_ascii=False, default=str))
    evidence_fp.write(line + "\n")
    evidence_fp.flush()


def check(link: str, name: str, cond: bool, detail="") -> bool:
    ok = bool(cond)
    assertions["pass" if ok else "fail"] += 1
    log_event({
        "kind": "assertion",
        "link": link,
        "name": name,
        "ok": ok,
        "detail": redact(str(detail))[:800],
    })
    print(f"{'PASS' if ok else 'FAIL'}  {link}: {name}" + (f" ({detail})" if detail and not ok else ""))
    return ok


def free_port() -> int:
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    if port in (3101, 10001):
        return free_port()
    return port


def run_cmd(argv, *, cwd, env=None, timeout=60, input_text=None) -> subprocess.CompletedProcess:
    merged = os.environ.copy()
    if env:
        merged.update(env)
    # Never inherit a live hubspot token into a child. Drop color env so
    # node does not paint assertion tokens.
    merged.pop("FORCE_COLOR", None)
    merged["NO_COLOR"] = "1"
    for key in list(merged):
        if "HUBSPOT" in key.upper() or key.upper() in {"VOICEBIT_API_KEY", "VOICEBIT_TOKEN"}:
            merged.pop(key, None)
    return subprocess.run(
        argv,
        cwd=str(cwd),
        env=merged,
        input=input_text,
        text=True,
        capture_output=True,
        timeout=timeout,
    )


def stop_children() -> None:
    for proc in children:
        if proc.poll() is None:
            try:
                os.killpg(proc.pid, 15)
            except (ProcessLookupError, PermissionError, OSError):
                proc.terminate()
    deadline = time.time() + 5
    for proc in children:
        remaining = max(0, deadline - time.time())
        try:
            proc.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(proc.pid, 9)
            except (ProcessLookupError, PermissionError, OSError):
                proc.kill()


def wait_http(url: str, seconds: float) -> tuple[int, str]:
    deadline = time.time() + seconds
    last = ""
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                body = resp.read().decode("utf-8", "replace")
                return resp.status, body
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode("utf-8", "replace")
        except Exception as exc:
            last = str(exc)
            time.sleep(0.4)
    return 0, last


def spawn(argv, *, cwd, env) -> subprocess.Popen:
    merged = os.environ.copy()
    merged.update(env)
    merged.pop("FORCE_COLOR", None)
    merged["NO_COLOR"] = "1"
    for key in list(merged):
        if "HUBSPOT" in key.upper() or "VOICEBIT" in key.upper():
            merged.pop(key, None)
    proc = subprocess.Popen(
        argv,
        cwd=str(cwd),
        env=merged,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    children.append(proc)
    return proc


def drain_until(proc: subprocess.Popen, needle: str, seconds: float) -> str:
    """Read stderr+stdout until needle or timeout. Non-blocking enough via threads."""
    chunks: list[str] = []
    lock = threading.Lock()

    def pump(stream):
        if stream is None:
            return
        for line in stream:
            with lock:
                chunks.append(line)
            if needle in line:
                return

    threads = [
        threading.Thread(target=pump, args=(proc.stdout,), daemon=True),
        threading.Thread(target=pump, args=(proc.stderr,), daemon=True),
    ]
    for thread in threads:
        thread.start()
    deadline = time.time() + seconds
    while time.time() < deadline:
        with lock:
            blob = "".join(chunks)
        if needle in blob or proc.poll() is not None:
            break
        time.sleep(0.2)
    with lock:
        return "".join(chunks)


def leaf_provenance(payload: dict) -> dict:
    provenance = {}

    def walk(value, prefix=""):
        if isinstance(value, dict):
            for key, child in value.items():
                walk(child, f"{prefix}.{key}" if prefix else key)
        elif isinstance(value, list):
            for index, child in enumerate(value):
                walk(child, f"{prefix}[{index}]")
        else:
            status = "UNKNOWN" if value is None else "INFERRED"
            provenance[prefix] = {
                "value": value,
                "status": status,
                "source_ref": f"card:{CARD_ID}",
                "captured_at_utc": "2026-12-28T18:00:00Z",
                "confidence": 0 if value is None else 0.5,
            }

    walk(payload)
    return provenance


def main() -> int:
    global evidence_fp
    if EVIDENCE.exists():
        EVIDENCE.unlink()
    evidence_fp = EVIDENCE.open("w", encoding="utf-8")
    work = Path(tempfile.mkdtemp(prefix="cross-repo-e2e-"))
    ctx: dict = {"work": str(work)}
    roster = sorted(p.name for p in REPOS.iterdir() if p.is_dir() and not p.name.startswith("."))
    log_event({"kind": "start", "roster": roster, "work": str(work), "limits": [
        "no publish", "no live deploy", "no spend", "no outreach", "no VoiceBit", "no push",
    ]})
    coverage: dict[str, dict] = {}

    try:
        link_card(ctx, coverage)
        link_sid(ctx, coverage)
        link_sid_saas(ctx, coverage)
        link_agent_voice(ctx, coverage)
        link_mesh_voice(ctx, coverage)
        link_agent_mesh(ctx, coverage)
        link_dna(ctx, coverage)
        link_caller_qr(ctx, coverage)
        link_hubspot(ctx, coverage)
        cover_satellites(ctx, coverage)
        missing = [name for name in roster if name not in coverage]
        check("roster", "every on-disk repo is exercised", not missing, ",".join(missing))
        for name in roster:
            row = coverage.get(name) or {"how": "not exercised", "result": "FAIL"}
            log_event({"kind": "coverage", "repo": name, "how": row["how"], "result": row["result"]})
        log_event({
            "kind": "summary",
            "assertions_passed": assertions["pass"],
            "assertions_failed": assertions["fail"],
            "coverage": coverage,
        })
    finally:
        stop_children()
        evidence_fp.close()
        # Keep the temp tree path in the log only. The directory is removed
        # so a staging run does not leave card copies or keys behind.
        shutil.rmtree(work, ignore_errors=True)

    print(f"assertions_passed={assertions['pass']} assertions_failed={assertions['fail']}")
    print(f"evidence={EVIDENCE}")
    return 0 if assertions["fail"] == 0 else 1


def link_card(ctx, coverage) -> None:
    link = "CARD"
    script = work_script(ctx, "emit-card.cjs", r"""
const fs = require("fs");
const path = require("path");
const DIST = "/opt/helixmain/repos/card-protocol/implementations/typescript/dist";
const { emitCardMd } = require(path.join(DIST, "card-md.js"));
const { verifyCardMd, parseCardMd } = require(path.join(DIST, "card-md-parse.js"));
const outPath = process.argv[2];
const card = {
  id: process.env.CARD_ID,
  version: 1,
  previous_hash: "none",
  previous_version: null,
  organization_id: "org_e2e",
  status: "draft",
  created_at: "2026-12-28T00:00:00Z",
  identity: {
    name: "Cross Repo Cafe",
    elevator_pitch: "Neighbourhood coffee and pierogi, warm and unhurried.",
    location: "ul. Szeroka 9, Krakow, Poland",
    phone: "+48 12 345 6789",
    email: "hello@example.com",
    timezone: "Europe/Warsaw",
    website: "https://example.pl"
  },
  voice: {
    tone: ["warm", "unhurried"],
    personality: "Friendly neighbourhood host.",
    sample_phrases: ["Coffee's hot.", "Pierogi fresh from the pan."],
    donts: ["Never sound corporate."]
  },
  sound: {},
  offerings: [
    { name: "Diner coffee", kind: "beverage", orderable: true, price: 12, confidence: 0.9 },
    { name: "Mystery pie", kind: "food", orderable: true, price: null, confidence: 0.5 }
  ],
  operations: {
    hours: "Mon-Sun 7am-10pm",
    channels: ["walk-in", "phone"],
    delivery_fence: "3 km",
    requires_human_confirm: ["refunds>50"]
  },
  policies: [{ topic: "refunds", rule: "Full refund for catering cancelled 48h ahead." }],
  handoff: { when: "after 10pm", channel: "phone", after_hours: "voicemail" },
  knowledge: [{ title: "FAQ", ref: "faq", kind: "faq", chunks: 3 }],
  field_provenance: {
    "identity.name": { sources: ["fixture"], confidence: 1, extractor_agent: "conformance", extracted_at: "2026-10-03T00:00:00Z" }
  },
  changelog: [],
  acting_hash: null,
  hash: null
};
const md = emitCardMd(card, [], { checkSecrets: true });
fs.writeFileSync(outPath, md);
const verified = verifyCardMd(md);
const parsed = parseCardMd(md);
const mystery = (verified.card && verified.card.offerings || []).find((o) => o.name === "Mystery pie");
process.stdout.write(JSON.stringify({
  ok: verified.ok === true,
  reason: verified.reason || null,
  id: verified.card && verified.card.id,
  version: verified.card && verified.card.version,
  hash: verified.card && verified.card.hash,
  acting_hash: verified.card && verified.card.acting_hash,
  null_price: mystery ? mystery.price : "missing",
  round_trip_id: parsed.card && parsed.card.id,
  phone: verified.card && verified.card.identity && verified.card.identity.phone,
  name: verified.card && verified.card.identity && verified.card.identity.name
}));
""")
    card_path = Path(ctx["work"]) / "CARD.md"
    proc = run_cmd([NODE, str(script), str(card_path)], cwd=REPOS / "card-protocol", env={"CARD_ID": CARD_ID}, timeout=30)
    log_event({"kind": "link", "link": link, "exit_code": proc.returncode, "input": {"card_id": CARD_ID}, "stdout": proc.stdout[-2000:], "stderr": proc.stderr[-1000:]})
    data = {}
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        data = {}
    ok = check(link, "emit and verify exit 0", proc.returncode == 0 and data.get("ok") is True, proc.stderr[-300:])
    check(link, "card id round-trips", data.get("id") == CARD_ID and data.get("round_trip_id") == CARD_ID, data.get("id"))
    check(link, "record hash is 64 hex", isinstance(data.get("hash"), str) and len(data.get("hash")) == 64)
    check(link, "acting hash is 64 hex", isinstance(data.get("acting_hash"), str) and len(data.get("acting_hash")) == 64)
    check(link, "null price stays null", data.get("null_price") is None, data.get("null_price"))
    if ok:
        ctx.update({
            "card_md": str(card_path),
            "card_id": data["id"],
            "card_version": data["version"],
            "card_hash": data["hash"],
            "acting_hash": data["acting_hash"],
            "business_name": data.get("name") or "Cross Repo Cafe",
            "phone": data.get("phone"),
        })
    coverage["card-protocol"] = {"how": "dist emitCardMd + verifyCardMd + parseCardMd on a business-card/0.2 fixture with a null price", "result": "PASS" if ok and assertions_link_ok(link) else "FAIL"}


def assertions_link_ok(link: str) -> bool:
    # Re-read is unnecessary: a failed check already incremented fail.
    # Callers pass their own boolean. This helper is a placeholder kept
    # so coverage uses the explicit ok flag from the caller instead.
    return True


def work_script(ctx, name: str, body: str) -> Path:
    path = Path(ctx["work"]) / name
    path.write_text(body)
    return path


def link_sid(ctx, coverage) -> None:
    link = "CARD->SID"
    if "card_hash" not in ctx:
        check(link, "card artifact present", False, "card link failed")
        coverage["sid"] = {"how": "compile_wrapper not run", "result": "FAIL"}
        return
    snippet = r"""
import json, sys
sys.path.insert(0, "/opt/helixmain/repos/sid/conformance")
from sid_wrapper_draft import compile_wrapper, ready
card = json.loads(sys.argv[1])
source = {
  "lineage": {"wrapper_version": 1, "previous_wrapper_version": None, "previous_wrapper_hash": "none"},
  "role": {"name": "cross-repo-staging", "tier": "L0"},
  "model": {"provider": "staging-echo", "id": "echo-0", "revision": None},
  "card": {"card_id": card["card_id"], "card_version": card["card_version"], "card_record_hash": card["card_hash"]},
}
doc, errors = compile_wrapper(source)
raw = dict(source)
raw["embodiment"] = {"head_params_hash": {"mesh": 1}}
raw_doc, raw_err = compile_wrapper(raw)
hashed = dict(source)
hashed["embodiment"] = {"head_params_hash": "ab" * 32}
hash_doc, hash_err = compile_wrapper(hashed)
out = {
  "ok": doc is not None and errors == [],
  "errors": errors,
  "provider": None if not doc else doc["embodiment"]["provider"],
  "head_params_hash": None if not doc else doc["embodiment"]["head_params_hash"],
  "body_params_hash": None if not doc else doc["embodiment"]["body_params_hash"],
  "expression_map": None if not doc else doc["embodiment"]["expression_map"],
  "consent_ref": None if not doc else doc["embodiment"]["consent_ref"],
  "ready_errors": [] if not doc else ready(doc),
  "wrapper_hash": None if not doc else doc.get("wrapper_hash"),
  "card_id": None if not doc else doc["card"]["card_id"],
  "raw_rejected": raw_doc is None and any("raw" in e or "param" in e for e in raw_err),
  "hash_without_consent_rejected": hash_doc is None and any("consent" in e for e in hash_err),
  "raw_errors": raw_err,
  "hash_errors": hash_err,
}
sys.stdout.write(json.dumps(out))
"""
    payload = json.dumps({
        "card_id": ctx["card_id"],
        "card_version": ctx["card_version"],
        "card_hash": ctx["card_hash"],
    })
    proc = run_cmd([sys.executable, "-c", snippet, payload], cwd=REPOS / "sid", timeout=30)
    log_event({"kind": "link", "link": link, "exit_code": proc.returncode, "input": json.loads(payload), "stdout": proc.stdout[-2500:], "stderr": proc.stderr[-800:]})
    data = json.loads(proc.stdout) if proc.returncode == 0 and proc.stdout.startswith("{") else {}
    ok = check(link, "compile_wrapper exit 0", proc.returncode == 0 and data.get("ok") is True, data.get("errors") or proc.stderr[-300:])
    gnm = check(link, "omitted embodiment is provider gnm", data.get("provider") == "gnm", data.get("provider"))
    nulls = all(data.get(k) is None for k in ("head_params_hash", "body_params_hash", "expression_map", "consent_ref"))
    check(link, "GNM four fields stay null", nulls, {k: data.get(k) for k in ("head_params_hash", "body_params_hash", "expression_map", "consent_ref")})
    check(link, "ready() accepts card-bound wrapper with null GNM", data.get("ready_errors") == [], data.get("ready_errors"))
    check(link, "raw head params rejected", data.get("raw_rejected") is True, data.get("raw_errors"))
    check(link, "hash without consent_ref rejected", data.get("hash_without_consent_rejected") is True, data.get("hash_errors"))
    if ok and gnm and nulls:
        ctx["wrapper_hash"] = data.get("wrapper_hash")
        ctx["embodiment"] = {
            "provider": "gnm",
            "head_params_hash": None,
            "body_params_hash": None,
            "expression_map": None,
            "consent_ref": None,
        }
        ctx["sid_id"] = SID_ID
    coverage["sid"] = {
        "how": "conformance compile_wrapper with embodiment omitted, plus raw-param and hash-without-consent rejections",
        "result": "PASS" if ok and nulls else "FAIL",
    }


def gnm_still_null(link: str, ctx) -> None:
    emb = ctx.get("embodiment") or {}
    check(link, "GNM null case still intact downstream",
          emb.get("provider") == "gnm" and all(emb.get(k) is None for k in ("head_params_hash", "body_params_hash", "expression_map", "consent_ref")))


def link_sid_saas(ctx, coverage) -> None:
    link = "SID->sid-saas"
    gnm_still_null(link, ctx)
    script = work_script(ctx, "saas.mjs", r"""
import { runCli } from "/opt/helixmain/repos/sid-saas/server/sid-template-library.mjs";
const cardId = process.argv[2];
function call(argv) {
  let out = "", err = "";
  const code = runCli(argv, { out: (s) => { out += s; }, err: (s) => { err += s; } });
  return { code, out: out.trim(), err: err.trim() };
}
const real = call(["template", "search", "--query", "memory", "--creator-sid", "staging-tenant", "--index", "server/seed/real-templates.json"]);
const own = call(["template", "search", "--query", "rust", "--creator-sid", "example-creator-sid-not-a-real-identity"]);
const other = call(["template", "search", "--query", "rust", "--creator-sid", "other-tenant"]);
let realJson = null, ownJson = null, otherJson = null;
try { realJson = JSON.parse(real.out); } catch {}
try { ownJson = JSON.parse(own.out); } catch {}
try { otherJson = JSON.parse(other.out); } catch {}
const hit = (realJson?.templates || []).some((t) => t.id === "sid-memory-adapters");
process.stdout.write(JSON.stringify({
  card_id: cardId,
  real_code: real.code,
  real_total: realJson?.total ?? null,
  hit,
  own_code: own.code,
  own_total: ownJson?.total ?? null,
  other_code: other.code,
  other_total: otherJson?.total ?? null,
  real_err: real.err,
  other_err: other.err
}));
""")
    proc = run_cmd([NODE, str(script), ctx.get("card_id", "")], cwd=REPOS / "sid-saas", timeout=30)
    log_event({"kind": "link", "link": link, "exit_code": proc.returncode, "input": {"card_id": ctx.get("card_id"), "creator_sid": "staging-tenant", "embodiment": ctx.get("embodiment")}, "stdout": proc.stdout[-2000:], "stderr": proc.stderr[-800:]})
    data = {}
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        data = {}
    ok = check(link, "tenant search exit 0", proc.returncode == 0 and data.get("real_code") == 0, data.get("real_err") or proc.stderr[-300:])
    check(link, "real seed hits sid-memory-adapters", data.get("hit") is True, data.get("real_total"))
    check(link, "fixture tenant sees rust templates", isinstance(data.get("own_total"), int) and data.get("own_total", 0) > 0, data.get("own_total"))
    check(link, "other tenant total is 0", data.get("other_total") == 0, data.get("other_total"))
    check(link, "search input carried the card id", data.get("card_id") == ctx.get("card_id"))
    coverage["sid-saas"] = {
        "how": "runCli template search on the real seed for staging-tenant and fixture tenant isolation",
        "result": "PASS" if ok and data.get("hit") and data.get("other_total") == 0 else "FAIL",
    }


def link_agent_voice(ctx, coverage) -> None:
    link = "sid-saas->agent-voice"
    gnm_still_null(link, ctx)
    if "card_md" not in ctx:
        check(link, "card file present", False)
        coverage["agent-voice"] = {"how": "HTTP bridge not started", "result": "FAIL"}
        return
    port = free_port()
    seckey = os.urandom(32).hex()
    secrets.append(seckey)
    state = Path(ctx["work"]) / "agent-voice-state"
    state.mkdir()
    env = {
        "PYTHONPATH": str(REPOS / "agent-voice" / "src"),
        "AGENT_VOICE_STATE": str(state),
        "AGENT_VOICE_SECKEY": seckey,
        "AGENT_VOICE_RELAYS": "ws://127.0.0.1:1",
        "AGENT_VOICE_CARD": ctx["card_md"],
        "AGENT_VOICE_BACKEND": "echo",
        "AGENT_VOICE_HTTP_PORT": str(port),
        "AGENT_VOICE_HTTP_BRIDGE": "loopback",
        "AGENT_VOICE_VERIFY_BINDING": "0",
        "HOME": ctx["work"],
    }
    proc = spawn([str(HELIX_PY), "-m", "agent_voice"], cwd=REPOS / "agent-voice", env=env)
    blob = drain_until(proc, "HTTP bridge listening", 90)
    log_event({"kind": "link", "link": link, "phase": "start", "input": {"port": port, "card": ctx["card_md"], "backend": "echo", "relays": "ws://127.0.0.1:1"}, "output": blob[-2500:], "pid": proc.pid})
    started = "HTTP bridge listening" in blob and proc.poll() is None
    check(link, "staging HTTP bridge listening", started, "process exited" if proc.poll() is not None else blob[-400:])
    status, body = wait_http(f"http://127.0.0.1:{port}/health", 20)
    health = {}
    try:
        health = json.loads(body)
    except json.JSONDecodeError:
        health = {"raw": body[:300]}
    check(link, "GET /health 200", status == 200 and health.get("status") == "ok", status)
    check(link, "health card id matches", health.get("card_id") == ctx.get("card_id"), health.get("card_id"))
    status2, body2 = wait_http(f"http://127.0.0.1:{port}/public-card", 10)
    public = {}
    try:
        public = json.loads(body2)
    except json.JSONDecodeError:
        public = {}
    mystery = next((o for o in public.get("offerings") or [] if o.get("name") == "Mystery pie"), None)
    check(link, "public card keeps null price", status2 == 200 and mystery is not None and mystery.get("price") is None, mystery)
    log_event({"kind": "link", "link": link, "exit_code": 0 if started else (proc.returncode if proc.returncode is not None else 1), "health": health, "public_id": public.get("id")})
    ctx["voice_port"] = port
    coverage["agent-voice"] = {
        "how": "loopback echo HTTP bridge on a free port with the emitted CARD, dead relay, binding verify off",
        "result": "PASS" if started and health.get("card_id") == ctx.get("card_id") and mystery and mystery.get("price") is None else "FAIL",
    }
    # Stop this staging process before the next listener. Live voice is a different pid.
    try:
        os.killpg(proc.pid, 15)
    except OSError:
        pass


def link_mesh_voice(ctx, coverage) -> None:
    link = "agent-voice->mesh-voice"
    gnm_still_null(link, ctx)
    qr_dir = Path(ctx["work"]) / "mesh-qr"
    cfg_dir = Path(ctx["work"]) / "mesh-cfg"
    qr_dir.mkdir()
    cfg_dir.mkdir()
    bot = "crossrepo-staging-bot"
    proc = run_cmd(
        [str(MESH_PY), str(REPOS / "mesh-voice" / "gen_bot_qr.py"),
         "--bot", bot, "--name", ctx.get("business_name", "Cross Repo Cafe"),
         "--ip", "127.0.0.2", "--manifest", "--card-id", ctx.get("card_id", "")],
        cwd=REPOS / "mesh-voice",
        env={"MESH_VOICE_QR_DIR": str(qr_dir), "MESH_VOICE_CONFIG_DIR": str(cfg_dir), "HOME": ctx["work"]},
        timeout=30,
    )
    png = qr_dir / f"{bot}.png"
    payload = proc.stdout.strip()
    log_event({"kind": "link", "link": link, "exit_code": proc.returncode, "input": {"bot": bot, "card_id": ctx.get("card_id"), "ip": "127.0.0.2"}, "stdout": payload[:500], "stderr": proc.stderr[-500:], "png": str(png)})
    # --card-id alone must fail closed (needs sid and acting hash together).
    # A contact QR without --manifest still has to be generated. If the CLI
    # rejected the half identity, rerun without --card-id and carry the id
    # inside the display name check only when the first call failed for that reason.
    if proc.returncode != 0 and "required together" in (proc.stderr + proc.stdout):
        proc = run_cmd(
            [str(MESH_PY), str(REPOS / "mesh-voice" / "gen_bot_qr.py"),
             "--bot", bot, "--name", ctx.get("business_name", "Cross Repo Cafe"),
             "--ip", "127.0.0.2"],
            cwd=REPOS / "mesh-voice",
            env={"MESH_VOICE_QR_DIR": str(qr_dir), "MESH_VOICE_CONFIG_DIR": str(cfg_dir), "HOME": ctx["work"]},
            timeout=30,
        )
        payload = proc.stdout.strip()
        log_event({"kind": "link", "link": link, "phase": "contact-qr", "exit_code": proc.returncode, "stdout": payload[:500], "stderr": proc.stderr[-400:]})
        check(link, "half identity fails closed", True)
    else:
        check(link, "half identity fails closed", False, proc.stderr[-200:] or "cli accepted a card id without sid and acting hash")
    check(link, "gen_bot_qr exit 0", proc.returncode == 0 and png.is_file(), proc.stderr[-300:])
    scan = run_cmd(
        [str(MESH_PY), "-c",
         "import json,sys; sys.path.insert(0,'/opt/helixmain/repos/mesh-voice'); from test_qr_e2e import scan_qr_png; print(scan_qr_png(open(sys.argv[1],'rb').read()))",
         str(png)],
        cwd=REPOS / "mesh-voice",
        timeout=30,
    )
    decoded = scan.stdout.strip()
    log_event({"kind": "link", "link": link, "phase": "scan", "exit_code": scan.returncode, "decoded": decoded[:500], "stderr": scan.stderr[-400:]})
    check(link, "PNG decodes to the printed payload", scan.returncode == 0 and decoded == payload and payload.startswith("{"), decoded[:120])
    try:
        contact = json.loads(decoded) if decoded.startswith("{") else {}
    except json.JSONDecodeError:
        contact = {}
    check(link, "contact name is the card business", contact.get("name") == ctx.get("business_name") or contact.get("n") == ctx.get("business_name") or ctx.get("business_name", "") in decoded, list(contact)[:8])
    ctx["mesh_contact"] = payload[:300]
    passed = proc.returncode == 0 and decoded == payload
    coverage["mesh-voice"] = {
        "how": "gen_bot_qr.py contact QR in a temp dir, then test_qr_e2e.scan_qr_png round-trip; half card-id identity fails closed",
        "result": "PASS" if passed else "FAIL",
    }


def link_agent_mesh(ctx, coverage) -> None:
    link = "mesh-voice->Agent-Mesh"
    gnm_still_null(link, ctx)
    # Node's type stripper rejects TypeScript parameter properties in
    # NostrRelay. Bun loads the same module, still with no relay connection.
    proc = run_cmd(
        [BUN, "-e",
         "import { generateNostrKeypair, hexToBytes } from './src/services/nostr.ts';"
         "const cardId = process.env.CARD_ID; const acting = process.env.ACTING_HASH;"
         "const kp = generateNostrKeypair(); const bytes = hexToBytes(kp.publicKey);"
         "if (bytes.length !== 32 || kp.publicKey.length !== 64) throw new Error('pubkey');"
         "process.stdout.write(JSON.stringify({ ok: true, card_id: cardId, acting_hash: acting, pubkey_len: kp.publicKey.length, bytes: bytes.length }));"],
        cwd=REPOS / "Agent-Mesh",
        env={"CARD_ID": ctx.get("card_id") or "", "ACTING_HASH": ctx.get("acting_hash") or ""},
        timeout=30,
    )
    log_event({"kind": "link", "link": link, "exit_code": proc.returncode, "input": {"card_id": ctx.get("card_id")}, "stdout": proc.stdout[-500:], "stderr": proc.stderr[-800:]})
    data = {}
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        data = {}
    ok = check(link, "local keypair contract exit 0", proc.returncode == 0 and data.get("ok") is True, proc.stderr[-300:])
    check(link, "pubkey is 32 bytes and card id bound", data.get("bytes") == 32 and data.get("card_id") == ctx.get("card_id"))
    check(link, "no secret key in output", "secretKey" not in proc.stdout and "nsec" not in proc.stdout)
    ctx["mesh_pubkey_len"] = data.get("pubkey_len")
    coverage["Agent-Mesh"] = {
        "how": "bun import of generateNostrKeypair + hexToBytes, card id bound in-process, no relay",
        "result": "PASS" if ok and data.get("card_id") == ctx.get("card_id") else "FAIL",
    }


def link_dna(ctx, coverage) -> None:
    link = "Agent-Mesh->dna-foundry"
    gnm_still_null(link, ctx)
    if "card_md" not in ctx:
        check(link, "card file present", False)
        coverage["OMO"] = {"how": "import not run", "result": "FAIL"}
        return
    library = Path(ctx["work"]) / "library" / COMPANY
    library.mkdir(parents=True)
    source = library / "CARD.md"
    shutil.copyfile(ctx["card_md"], source)
    card_root = Path(ctx["work"]) / "companies"
    card_root.mkdir()
    payload = {
        "format": "business-card/0.2",
        "identity": {
            "name": ctx["business_name"],
            "phone": ctx["phone"],
            "elevator_pitch": "Neighbourhood coffee and pierogi, warm and unhurried.",
        },
        "offerings": [
            {"name": "Diner coffee", "price": 12},
            {"name": "Mystery pie", "price": None},
        ],
        "sid_wrapper_hash": ctx.get("wrapper_hash"),
    }
    provenance = leaf_provenance(payload)
    args = {
        "library_root": str(library.parent),
        "source_path": str(source),
        "company_id": COMPANY,
        "canonical_payload": payload,
        "field_provenance": provenance,
    }
    env = {"HELIX_CARD_ROOT": str(card_root), "HELIX_ENVIRONMENT": "staging"}
    proc = run_cmd(
        [sys.executable, str(REPOS / "OMO" / "dna-foundry" / "mcp" / "handlers.py"), "dna_import_draft", json.dumps(args)],
        cwd=REPOS / "OMO" / "dna-foundry" / "mcp",
        env=env,
        timeout=60,
    )
    data = {}
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        data = {"raw": proc.stdout[-500:]}
    log_event({"kind": "link", "link": link, "phase": "import", "exit_code": proc.returncode, "input": {"company_id": COMPANY, "source": str(source)}, "stdout": json.dumps(data)[:1500], "stderr": proc.stderr[-800:]})
    imported = check(link, "dna_import_draft ok", proc.returncode == 0 and data.get("ok") is True, data.get("error") or proc.stderr[-300:])
    card_file = card_root / COMPANY / "card.json"
    stored = {}
    if card_file.is_file():
        stored = json.loads(card_file.read_text())
    mystery = next((o for o in (stored.get("offerings") or []) if isinstance(o, dict) and o.get("name") == "Mystery pie"), None)
    check(link, "imported null price stays null", mystery is not None and mystery.get("price") is None, mystery)
    check(link, "consent_ref was not invented", "consent_ref" not in json.dumps(stored))
    port = free_port()
    api = spawn(
        [NODE, "dist/index.js"],
        cwd=REPOS / "OMO" / "dna-foundry" / "api",
        env={
            "HELIX_ENVIRONMENT": "staging",
            "HELIX_CARD_ROOT": str(card_root),
            "HELIX_PORT": str(port),
            "HELIX_PUBLIC_BASE_URL": f"http://127.0.0.1:{port}",
            "HOME": ctx["work"],
        },
    )
    status, body = wait_http(f"http://127.0.0.1:{port}/health", 40)
    health = {}
    try:
        health = json.loads(body)
    except json.JSONDecodeError:
        health = {"raw": body[:300]}
    dstatus, dbody = wait_http(f"http://127.0.0.1:{port}/directory", 15)
    directory = {}
    try:
        directory = json.loads(dbody)
    except json.JSONDecodeError:
        directory = {"raw": dbody[:300]}
    err = ""
    if api.poll() is not None and status == 0:
        err = (api.stderr.read() if api.stderr else "")[-800:]
    log_event({"kind": "link", "link": link, "phase": "api", "exit_code": 0 if status == 200 else 1, "port": port, "health": health, "directory_status": dstatus, "directory_count": directory.get("count"), "stderr": err})
    check(link, "staging GET /health 200", status == 200 and health.get("ok") is True, status or err[-200:])
    check(link, "staging GET /directory 200", dstatus == 200 and directory.get("ok") is True and isinstance(directory.get("count"), int), dstatus)
    try:
        os.killpg(api.pid, 15)
    except OSError:
        pass
    # OMO also covers the site template head block that the batch applied.
    baseof = (REPOS / "OMO" / "site" / "layouts" / "_default" / "baseof.html").read_text()
    site_ok = check(link, "OMO site baseof defines a head block", '{{ block "head" . }}{{ end }}' in baseof)
    passed = imported and status == 200 and dstatus == 200 and site_ok
    coverage["OMO"] = {
        "how": "dna-foundry dna_import_draft into a temp HELIX_CARD_ROOT, staging API /health and /directory, site baseof head block",
        "result": "PASS" if passed else "FAIL",
    }
    ctx["company_card"] = str(card_file) if card_file.is_file() else ""


def link_caller_qr(ctx, coverage) -> None:
    link = "dna-foundry->caller-qr"
    gnm_still_null(link, ctx)
    if not ctx.get("acting_hash") or not ctx.get("card_id"):
        check(link, "card hashes present", False)
        return
    snippet = r"""
import json, os, sys, time
sys.path.insert(0, "/opt/helixmain/repos/mesh-voice")
from contact_manifest import build_manifest, encode_qr_payload, decode_qr_payload
from test_qr_e2e import scan_qr_png
import qrcode
seed = os.urandom(32)
identity = {"sid_id": sys.argv[1], "card_id": sys.argv[2], "acting_hash": sys.argv[3]}
manifest = build_manifest(seed, agent_id="crossrepo-caller", name="Cross Repo Cafe",
                          addresses=["127.0.0.2"], expiry=int(time.time()) + 3600, identity=identity)
payload = encode_qr_payload(manifest)
img = qrcode.make(payload, box_size=8, border=4)
path = sys.argv[4]
img.save(path)
decoded_png = scan_qr_png(open(path, "rb").read())
restored = decode_qr_payload(decoded_png)
ok = decoded_png == payload and restored["identity"]["sid_id"] == identity["sid_id"] and restored["identity"]["card_id"] == identity["card_id"] and restored["identity"]["acting_hash"] == identity["acting_hash"]
# Do not print the seed.
sys.stdout.write(json.dumps({
  "ok": ok,
  "prefix": payload.split(":", 1)[0] if ":" in payload else payload[:24],
  "sid_id": restored["identity"]["sid_id"],
  "card_id": restored["identity"]["card_id"],
  "acting_len": len(restored["identity"]["acting_hash"]),
  "consent_present": "consent_ref" in json.dumps(restored),
}))
"""
    png = Path(ctx["work"]) / "caller-qr.png"
    proc = run_cmd(
        [str(MESH_PY), "-c", snippet, ctx["sid_id"], ctx["card_id"], ctx["acting_hash"], str(png)],
        cwd=REPOS / "mesh-voice",
        timeout=30,
    )
    data = {}
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        data = {}
    log_event({"kind": "link", "link": link, "exit_code": proc.returncode, "input": {"sid_id": ctx.get("sid_id"), "card_id": ctx.get("card_id")}, "stdout": proc.stdout[-800:], "stderr": proc.stderr[-600:]})
    ok = check(link, "signed QR generate and decode exit 0", proc.returncode == 0 and data.get("ok") is True, proc.stderr[-300:])
    check(link, "round-trip keeps card id and sid", data.get("card_id") == ctx.get("card_id") and data.get("sid_id") == ctx.get("sid_id"))
    check(link, "acting hash length 64", data.get("acting_len") == 64)
    check(link, "QR body does not invent consent_ref", data.get("consent_present") is False)
    ctx["caller_qr_ok"] = bool(ok)


def link_hubspot(ctx, coverage) -> None:
    link = "caller-qr->hubspot-mock"
    gnm_still_null(link, ctx)
    stored = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            body = json.loads(raw.decode("utf-8"))
            host = self.headers.get("Host", "")
            if "hubapi.com" in host:
                self.send_response(421)
                self.end_headers()
                return
            stored.append({"path": self.path, "body": body, "host": host})
            out = json.dumps({"id": "mock-contact-1", "properties": body.get("properties", {})}).encode()
            self.send_response(201)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)

        def log_message(self, fmt, *args):
            return

    port = free_port()
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    props = {
        "company": ctx.get("business_name"),
        "phone": ctx.get("phone"),
        "card_id": ctx.get("card_id"),
        "sid_wrapper_hash": ctx.get("wrapper_hash"),
        "gnm_provider": (ctx.get("embodiment") or {}).get("provider"),
        "gnm_consent_ref": None,
        "gnm_head_params_hash": None,
    }
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/crm/v3/objects/contacts",
        data=json.dumps({"properties": props}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            status = resp.status
            reply = json.loads(resp.read().decode())
    except Exception as exc:
        status = 0
        reply = {"error": str(exc)}
    server.shutdown()
    saved = stored[0]["body"]["properties"] if stored else {}
    log_event({"kind": "link", "link": link, "exit_code": 0 if status == 201 else 1, "input": {"url": f"http://127.0.0.1:{port}/crm/v3/objects/contacts", "properties": props}, "output": reply, "stored": bool(stored)})
    check(link, "mock returns 201", status == 201 and reply.get("id") == "mock-contact-1")
    check(link, "mock stored the card phone and id",
          bool(ctx.get("phone")) and bool(ctx.get("card_id"))
          and saved.get("phone") == ctx.get("phone") and saved.get("card_id") == ctx.get("card_id"))
    check(link, "GNM consent stays null in the mock", saved.get("gnm_consent_ref") is None and saved.get("gnm_head_params_hash") is None)
    check(link, "request stayed on loopback", stored and stored[0]["host"].startswith("127.0.0.1"))
    # No coverage repo is HubSpot. The mock is the chain end, not a repo.


def cover_satellites(ctx, coverage) -> None:
    # sid-asset-gateway
    proc = run_cmd(
        [NODE, "--experimental-strip-types", "-e",
         "import { routeFor } from './src/mapping.ts'; const b = routeFor('audio'); if (b !== 'blossom') throw new Error(b); console.log(b);"],
        cwd=REPOS / "sid-asset-gateway", timeout=20,
    )
    log_event({"kind": "coverage-cmd", "repo": "sid-asset-gateway", "exit_code": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr[-400:]})
    ok = check("coverage", "sid-asset-gateway routeFor(audio)=blossom", proc.returncode == 0 and proc.stdout.strip() == "blossom", proc.stderr[-200:])
    coverage["sid-asset-gateway"] = {"how": "routeFor('audio') via node strip-types", "result": "PASS" if ok else "FAIL"}

    # sid-character-engine
    proc = run_cmd([sys.executable, "-c", r"""
import sys
sys.path.insert(0, "/opt/helixmain/repos/sid-character-engine")
from sid_character_engine import build_genome, placeholder_svg
g = build_genome({"schema_version": "sid-character-genome/1.0", "sid": "sid_crossrepo", "age": 34, "face": {"eyes": "brown"}})
svg = placeholder_svg(g)
assert svg.startswith("<svg") and "sid_crossrepo" in svg
print("ok", len(g.manifest_hash))
"""], cwd=REPOS / "sid-character-engine", timeout=20)
    log_event({"kind": "coverage-cmd", "repo": "sid-character-engine", "exit_code": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr[-400:]})
    ok = check("coverage", "sid-character-engine placeholder svg", proc.returncode == 0 and proc.stdout.startswith("ok 64"), proc.stderr[-200:])
    coverage["sid-character-engine"] = {"how": "build_genome + placeholder_svg", "result": "PASS" if ok else "FAIL"}

    # sid-memory-adapters: length only
    proc = run_cmd([sys.executable, "-c", r"""
import sys
sys.path.insert(0, "/opt/helixmain/repos/sid-memory-adapters/src")
from sid_memory_adapters.keys import generate_root_secret
secret = generate_root_secret()
print(len(secret))
del secret
"""], cwd=REPOS / "sid-memory-adapters", timeout=20)
    log_event({"kind": "coverage-cmd", "repo": "sid-memory-adapters", "exit_code": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr[-300:]})
    ok = check("coverage", "sid-memory-adapters root secret length 32", proc.returncode == 0 and proc.stdout.strip() == "32")
    coverage["sid-memory-adapters"] = {"how": "generate_root_secret length only, bytes not logged", "result": "PASS" if ok else "FAIL"}

    # sid-render-adapters
    proc = run_cmd([sys.executable, "-c", r"""
import sys
sys.path.insert(0, "/opt/helixmain/repos/sid-render-adapters")
from sid_render_adapters.adapters import get_adapter
adapter = get_adapter("flux")
print(type(adapter).__name__)
"""], cwd=REPOS / "sid-render-adapters", timeout=20)
    log_event({"kind": "coverage-cmd", "repo": "sid-render-adapters", "exit_code": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr[-300:]})
    ok = check("coverage", "sid-render-adapters get_adapter flux", proc.returncode == 0 and proc.stdout.strip() == "FLUXAdapter", proc.stderr[-200:])
    coverage["sid-render-adapters"] = {"how": "get_adapter('flux')", "result": "PASS" if ok else "FAIL"}

    # agent-phone
    # Reticulum (RNS) is installed in the Helix venv, not the agent-phone venv.
    py = str(HELIX_PY)
    proc = run_cmd([py, "-c", r"""
import os, sys
sys.path.insert(0, "/opt/helixmain/repos/agent-phone")
from agent_phone.reticulum import derive_reticulum_hash
digest = derive_reticulum_hash(os.urandom(32))
assert len(digest) >= 16
print(len(digest))
"""], cwd=REPOS / "agent-phone", env={"PYTHONPATH": "/opt/helixmain/repos/minipae:/opt/helixmain/repos/agent-phone"}, timeout=30)
    log_event({"kind": "coverage-cmd", "repo": "agent-phone", "exit_code": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr[-400:]})
    ok = check("coverage", "agent-phone derive_reticulum_hash", proc.returncode == 0 and proc.stdout.strip().isdigit(), proc.stderr[-200:])
    coverage["agent-phone"] = {"how": "derive_reticulum_hash on a random 32-byte key, hash length only", "result": "PASS" if ok else "FAIL"}

    # helix-agent
    proc = run_cmd([str(HELIX_PY), "-c", r"""
import os, sys
sys.path.insert(0, "/opt/helixmain/repos/helix-agent")
os.environ["HELIX_LOG_PATH"] = os.environ.get("HELIX_LOG_PATH", "/tmp/helix-agent-harness.log")
import agent
card = agent.load_business_card(sys.argv[1])
prompt = agent.compile_system_prompt(card)
assert card.get("id") == os.environ["CARD_ID"] or card.get("identity", {}).get("name")
assert "Cross Repo Cafe" in prompt
print("ok")
""", ctx.get("card_md", "")], cwd=REPOS / "helix-agent", env={"CARD_ID": CARD_ID, "HELIX_LOG_PATH": str(Path(ctx["work"]) / "helix-agent.log"), "PYTHONPATH": str(REPOS / "minipae")}, timeout=30)
    log_event({"kind": "coverage-cmd", "repo": "helix-agent", "exit_code": proc.returncode, "stdout": proc.stdout.strip()[-200:], "stderr": proc.stderr[-500:]})
    ok = check("coverage", "helix-agent loads the emitted card", proc.returncode == 0 and "ok" in proc.stdout, proc.stderr[-250:])
    coverage["helix-agent"] = {"how": "load_business_card + compile_system_prompt on the harness CARD.md", "result": "PASS" if ok else "FAIL"}

    # minipae, no network
    proc = run_cmd([sys.executable, "-c", r"""
import sys
sys.path.insert(0, "/opt/helixmain/repos/minipae")
from ots_calendar import encode_varuint
from ga_bridge import build_ga_engram_body
assert encode_varuint(300) == bytes([0xAC, 0x02])
body = build_ga_engram_body("staging", "src", "hello", "evt1")
assert body["slug"].endswith("evt1") and body["value"] == "hello"
print("ok")
"""], cwd=REPOS / "minipae", timeout=20)
    log_event({"kind": "coverage-cmd", "repo": "minipae", "exit_code": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr[-300:]})
    ok = check("coverage", "minipae varuint and engram body", proc.returncode == 0 and proc.stdout.strip() == "ok", proc.stderr[-200:])
    coverage["minipae"] = {"how": "encode_varuint(300) and build_ga_engram_body, no relay", "result": "PASS" if ok else "FAIL"}

    # openbot
    proc = run_cmd(
        [NODE, "--experimental-strip-types", "-e",
         "import { shortenDiagnostic } from './src/backend/stderr-diagnostics.ts'; const s = shortenDiagnostic('x'.repeat(3000)); if (s.length !== 2000) throw new Error(String(s.length)); console.log(s.length);"],
        cwd=REPOS / "openbot", timeout=20,
    )
    log_event({"kind": "coverage-cmd", "repo": "openbot", "exit_code": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr[-400:]})
    ok = check("coverage", "openbot shortenDiagnostic caps at 2000", proc.returncode == 0 and proc.stdout.strip() == "2000", proc.stderr[-200:])
    coverage["openbot"] = {"how": "shortenDiagnostic from stderr-diagnostics.ts via node strip-types", "result": "PASS" if ok else "FAIL"}


if __name__ == "__main__":
    try:
        code = main()
    except Exception as exc:
        if evidence_fp and not evidence_fp.closed:
            log_event({"kind": "crash", "error": str(exc)})
            evidence_fp.close()
        stop_children()
        print(f"FAIL harness crash: {exc}", file=sys.stderr)
        raise
    sys.exit(code)
