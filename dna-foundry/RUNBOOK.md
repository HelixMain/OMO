# dna-foundry local staging runbook — 2026-12-28

This runbook matches what was run for the dna-foundry job. It is local and
staging-only. It does not publish, deploy, restart the live API on 3101, push, or
commit the root-owned OMO git directory.

## Build

```sh
cd /opt/helixmain/repos/OMO/dna-foundry/api && npm run build
cd /opt/helixmain/repos/OMO/dna-foundry/compiler && npm run build
```

Both exit 0 on 2026-12-28.

## Test

```sh
cd /opt/helixmain/repos/OMO/dna-foundry/api && npm test
cd /opt/helixmain/repos/OMO/dna-foundry/compiler && npm test
cd /opt/helixmain/repos/OMO/dna-foundry/mcp && npm test
```

Recorded results on 2026-12-28:

| suite | command | result |
| --- | --- | --- |
| API | `cd api && npm test` | 180 pass, 0 fail |
| compiler | `cd compiler && npm test` | 75 pass, 0 fail |
| MCP | `cd mcp && npm test` | 57 pass, 0 fail (2026-12-28 resume) |

`dna_import_draft` is classified consequential in
`/opt/helixmain/repos/OMO/infra/gen_mcp_tool_inventory.mjs`. The page was
regenerated with `node infra/gen_mcp_tool_inventory.mjs --write`. The earlier
three inventory failures are closed. API and compiler counts above were not
re-run in that resume.

## Staging smoke

Use a free loopback port, never 3101, and a throwaway card root.

```sh
cd /opt/helixmain/repos/OMO/dna-foundry/api
HELIX_ENVIRONMENT=staging \
HELIX_CARD_ROOT=/var/lib/openbot/.hermes/cache/scratch/dna-staging-20261228T141858Z/companies \
HELIX_PORT=3211 \
HELIX_PUBLIC_BASE_URL=http://127.0.0.1:3211 \
node dist/index.js
```

Then, in another shell:

```sh
curl -sS -o /tmp/health.json -w '%{http_code}\n' http://127.0.0.1:3211/health
curl -sS -o /tmp/directory.json -w '%{http_code}\n' http://127.0.0.1:3211/directory
```

Observed on 2026-12-28:

- `/health` -> HTTP 200, body `{"ok":true,"service":"dna-foundry"}`
- `/directory` -> HTTP 200, body `{"ok":true,"format":"card-listing-index/0.2","cards":[],"count":0}`
- API log: `Server listening at http://127.0.0.1:3211`
- Stop: killed only the PID listening on 3211; port closed at 2026-12-28T14:22:10Z.
- Live API on 3101 was not started, stopped, or restarted.

## Owner-only items

These stay TBD-owner with the reason; they are not done by this runbook:

- Publishing or deploying: owner approval and DNS/host approval are still open.
- Secrets, live provider keys, and live restarts: not read, changed, or used.
- Push or commit in the root-owned OMO git directory: not permitted.
- MCP inventory classification: needs write access to the root-owned
  `/opt/helixmain/repos/OMO/infra` and `/opt/helixmain/repos/OMO/docs`.