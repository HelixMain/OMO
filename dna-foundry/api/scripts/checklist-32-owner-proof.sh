#!/bin/sh
# Root only, between jobs. Do not use set -x. Do not print api-keys.json.
# Target is checklist-32-proof only. Expected: 201 then 200, version 1, one hash.
set -eu
export HELIX_CARD_ROOT=/opt/helixmain/companies
cd /opt/helixmain/repos/OMO/dna-foundry/api
node -e 'const {ensureKeys}=require("./dist/services/apiKeys.js"); ensureKeys("checklist-32-proof");'
sleep 11
python3 - << 'PY'
import json, urllib.request, urllib.error
from pathlib import Path
company = "checklist-32-proof"
keys = json.loads(Path(f"/opt/helixmain/companies/{company}/api-keys.json").read_text())
owner = keys["owner"]
body = json.dumps({
  "source_markdown": "# checklist-32-proof CARD DRAFT\nInternal proof only.\n",
  "canonical_payload": {"business_name": "checklist-32-proof", "public_domain": None},
  "field_provenance": {
    "business_name": {"value": "checklist-32-proof", "status": "PROPOSED", "source_ref": "checklist-3.2#proof", "captured_at_utc": "2026-12-27T00:00:00Z", "confidence": 0.5},
    "public_domain": {"value": None, "status": "UNKNOWN", "source_ref": "checklist-3.2#proof", "captured_at_utc": "2026-12-27T00:00:00Z", "confidence": 0},
  },
}).encode()

def post():
    req = urllib.request.Request(
        f"http://127.0.0.1:3101/companies/{company}/card/import-draft",
        data=body, method="POST",
        headers={"content-type": "application/json", "x-api-key": owner, "x-owner-key": owner},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode())

rows = []
for _ in range(2):
    status, payload = post()
    card = payload.get("card") or {}
    rows.append({
        "status": status,
        "ok": payload.get("ok"),
        "unchanged": payload.get("unchanged"),
        "error": payload.get("error"),
        "version": card.get("version"),
        "record_hash": card.get("record_hash"),
    })
print(json.dumps({
    "first": rows[0],
    "second": rows[1],
    "version_match": rows[0].get("version") == rows[1].get("version"),
    "hash_match": rows[0].get("record_hash") == rows[1].get("record_hash") and bool(rows[0].get("record_hash")),
}))
PY
