# Resume lanes 2026-12-28

ACL check as user openbot, before edits: agent-voice, mesh-voice, Agent-Mesh, and sid-saas are readable, writable, and executable. The two OMO inventory files and the six site layout files are writable.

`/usr/local/bin/bun` is a symlink into `/root/.bun/bin/bun`. `/root` is mode 700, so that command exits 126, Permission denied. A real bun 1.5.0 binary is at `/var/lib/openbot/.local/bin/bun` and is on PATH. Nothing was published, pushed, spent, or restarted.

## OMO MCP

- Edit: `dna_import_draft` consequential entry in `/opt/helixmain/repos/OMO/infra/gen_mcp_tool_inventory.mjs`.
- Command: `node infra/gen_mcp_tool_inventory.mjs --write` wrote `/opt/helixmain/repos/OMO/docs/mcp-tool-inventory.md`.
- Command: `cd /opt/helixmain/repos/OMO/dna-foundry/mcp && npm test` — 57 pass, 0 fail.
- Runbook line updated in `/opt/helixmain/repos/OMO/dna-foundry/RUNBOOK.md`.

## Site templates

Applied the batch 28 plan. Eleven tags added from copy already on the page. Six stay out: five `og:image` tags, because the site folder has no image, and `og:description` on `_default/list.html`, because that template has no sentence.

- `/opt/helixmain/repos/OMO/site/layouts/_default/baseof.html` now calls the head block.
- `/opt/helixmain/repos/OMO/site/layouts/directory/list.html`
- `/opt/helixmain/repos/OMO/site/layouts/for-business/list.html`
- `/opt/helixmain/repos/OMO/site/layouts/_default/list.html`
- `index.html` and `company/single.html` were not given an image tag. Prices were not edited. The pages were not rebuilt or published.

## openbot

The suite uses in-process `node:sqlite` under Vitest. It does not load the Electron `agent-database-host.js`, so that host was not built. Homes stay in temp directories from the test setup. The live OpenBot service was not restarted.

Command, with `/var/lib/openbot/.local/bin` first on `PATH`:

```sh
cd /opt/helixmain/repos/openbot
PATH="/var/lib/openbot/.local/bin:$PATH" bun --bun run test:backend
```

`bun` was `/var/lib/openbot/.local/bin/bun` 1.5.0. `test:backend` is `vitest run src/backend`. Workers were bun.

First run, 2026-12-28T17:41:25Z, exit 1. Test files 4 failed and 51 passed (55). Tests 1524 passed. The four files collected 0 tests. First failing check, verbatim:

```
FAIL  |node| src/backend/openbot-database.test.ts [ src/backend/openbot-database.test.ts ]
TypeError: undefined is not an object (evaluating 'z.string')
 ❯ src/backend/routine-tool-schema.ts:8:27
      8| const routineTimeSchema = z.string().regex(ROUTINE_TIME_PATTERN).descr…
```

Cause: inside Vitest on bun, `import { z } from "zod"` is undefined. The module namespace still has `string` as a function. Direct bun outside Vitest loads the named export. This is a loader mismatch with Zod 4's package entry, not a database failure.

Fix, test runner only: `vitest.config.ts` aliases `zod` to `tools/vitest/zod-named-export.ts`, which exports the namespace as `z`.

Rerun, start 2026-12-28T17:51:00Z, duration 197.76s, exit 0.

- Test files: 55 passed, 0 failed (55)
- Tests: 1637 passed, 0 failed
- Skipped: none listed

Earlier checks in this resume, not the full suite: `bun run test:mcp-many-servers` passed, 7 steps. Database version test 2 passed. Database-host staging script passed.

## Queued

Lead Agent-Voice and Lead SID are queued behind the live cap of 2 turns. Their jobs were not sent twice.
