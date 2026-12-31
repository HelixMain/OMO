# TASK 4b — Card Steward conflict proof (2026-12-30)

## Home (justified, no new standalone app)
`~/workspace/dna-extractor/card_steward.py` — dna-extractor already owns the
claims.json schema, `owner_confirm.py` (version+hash-chain minting),
`jev_decision.py` (mock), `diff_report.content_hash`, and extractor
conflict/null rules. `card-protocol/` is the open spec; its README says
company builders consume it and build on top — the steward is that consumer.
Gap filled: extractor detects conflicts at scrape time and owner_confirm
applies answers, but nothing stewarded a new claim against an existing
(owner-confirmed) card. Now: `ingest_claim`, `resolve_question`,
`confirm_card` (task-c liaison/owner-confirmation core), `verify_doc_chain`.

## Rules enforced in code
- Draft untrusted: non-owner apply never promotes card; status
  owner-confirmed only with zero unconfirmed critical nulls, zero open
  questions, critical fields owner-confirmed (else partially-confirmed/draft).
- Null stays null: empty claim rejected; inferred price vs null price held.
- Inferred never overwrites owner-confirmed (any confidence) nor silently
  contradicts an active exact/singleton value: HOLD — version and
  record_hash unchanged, structured `steward_questions[]` record opened
  (+ `owner_questions[]` string for existing consumers), held claim kept in
  `steward_held[]` outside the acting hash.
- Mutations mint version+1, `previous_hash` = prior `record_hash`,
  record_hash recomputed over active claims + previous_hash
  (owner_confirm formula), content_hash recomputed. Superseded/rejected
  history kept, never deleted.
- Jev optional, mock-labelled, suggestion-only; cannot change outcomes.
- `confirm_card` refuses while steward questions are open.

## Evidence (copy only — live demo never mutated)
E2E on a copy of live `conga` claims.json (535 claims, draft, price null):
`steward_proof_e2e.py` → `steward-proof/evidence.json`, result PASS.
Steps: v1 draft → non-conflicting inferred applied draft-only (v2) →
confirm-card critical fields + confirmed nulls (v3, owner-confirmed) →
injected conflicting phone HELD (v3/hash unchanged, question q-… opened,
Jev mock action=blocked) → simulated owner resolution applied (v4,
previous_hash links v3) → inferred $999 vs null price HELD → inferred
name overwrite at conf 1.0 HELD. Chain v1→v4 verifies by recomputation;
tampering a claim value is detected.
Live file hashes before/after identical (claims bab434c8…, card 27ec8083…).

Tests: `tests/test_card_steward.py` 10/10 OK; existing
`test_jev_decision.py` 11/11 and `test_hardening.py` 7/7 still OK
(run via `python3 -m unittest discover -s tests -p <file>`).
Independent QA: fresh E2E rerun — steps/decisions/chain/tamper match.

## Remains (not done, named)
- Not wired into live `agent.py`/directory/HQ liaison surface; pure
  functions, caller persists. No deploy to Contabo, no git push.
- Real owner channel/auth for confirm/resolve (simulated here) — task (c)
  surface work; steward core is ready for it.
- Genesis (extractor v1) hash is linkage-checked only; recomputation
  starts at first steward mint (previous_hash set).
- Steward singleton set is stricter than extractor's (phone/email/address
  held on conflict vs extractor primary-pick) — deliberate for a living
  card, owner can relax per-field later.
- Persistence/concurrency (two stewards, one card) not addressed.
