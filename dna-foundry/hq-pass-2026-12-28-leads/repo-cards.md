# Repo cards — roster applied 2026-12-28

**Organizer:** Platform Coder. Live turns still at most 2. Saved turn limit is 4. No restart.

**Roster:** Lead SID owns every `sid*` repo. Lead Agent-Voice owns agent-voice, agent-phone, helix-agent, mesh-voice, and Agent-Mesh. Lead OMO/DNA owns OMO/dna-foundry, minipae, and openbot. Lead Card Protocol owns only card-protocol.

Heavy work on a repo starts only when that lead reaches it. Cards below are the queue, not a second job.

Evidence is a directory listing and the first README lines read at 2026-12-28T13:58Z. Nothing here was tested, installed, or started.

| Repo | Purpose (from files on disk) | Stack | Entrypoints seen | Lead | Status | Next action |
|---|---|---|---|---|---|---|
| agent-phone | Sovereign agent communications. README calls a `.sui` identity the phone number. | Python. `pyproject.toml`, `requirements.txt`, `tests/`, `venv/` | `agent_phone/`, `live_roundtrip.py` | Lead Agent-Voice | Queued behind the agent-voice permission blocker. Readable and writable. | Inventory, tests, staging E2E. Do not place a live call. |
| helix-agent | No README. Top files are `agent.py`, `acp_adapter.py`, `docs/`, `tests/`. | Python | `agent.py` | Lead Agent-Voice | Queued. Readable and writable. | Read `docs/` before any change. |
| minipae | Portable agent memory over Nostr. README names NIP-AE kind 30174. | Python. `pyproject.toml` | `derive.py`, `daemon_adapter.py` | Lead OMO/DNA | Queued after dna-foundry. Readable and writable. | Inventory after the dna-foundry job. |
| openbot | Product named OpenBot. `package.json` name `openbot`. | Node. Scripts include `api:start`, `api:build`. | `package.json` | Lead OMO/DNA | Queued after dna-foundry. Readable and writable. | Do not run `api:deploy`. |
| sid-asset-gateway | No README. Package name `sid-asset-gateway`. Scripts: `typecheck`, `test`. | Node. `src/`, `tests/` | `package.json` | Lead SID | Queued after the sid repo job. Readable and writable. | `npm test` when that lead is free. |
| sid-character-engine | Canonical character genome producer for SID. | Python. `pyproject.toml`, `tests/` | `sid_character_engine/` | Lead SID | Queued. Readable and writable. | Inventory after sid. |
| sid-memory-adapters | Memory-provider interface and minipae adapter for SID. | Python. `pyproject.toml`, `src/`, `tests/` | `src/` | Lead SID | Queued. | Inventory after sid. |
| sid-render-adapters | Renderer translation: genome in, model input out. | Python. `pyproject.toml`, `tests/` | `sid_render_adapters/` | Lead SID | Queued. | Inventory after sid. |
| Agent-Mesh | Not opened. | Unknown | Unknown | Lead Agent-Voice | Blocked at last check. Directory not readable. | Attempt inventory. If still unreadable, record the stat and continue. |
| mesh-voice | Not opened. | Unknown | Unknown | Lead Agent-Voice | Blocked at last check. Directory not readable. | Same as Agent-Mesh. |
| sid-saas | Not opened. Mode was root-only. | Unknown | Unknown | Lead SID | Blocked at last check. Directory not readable. | Attempt inventory. If still unreadable, record the stat and continue with the other five. |

The four active leads are SID, agent-voice, OMO/dna-foundry, and card-protocol. They are not in this queue.
