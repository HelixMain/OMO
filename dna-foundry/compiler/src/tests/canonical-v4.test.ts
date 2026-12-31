import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { canonicalJson, cardHash } from "../business-md";
import {
  compileCard,
  compileSystemPrompt,
  emitCardMd,
  parseCardMd,
  verifyCardMd,
  actingHash,
  resolveCardIds,
} from "../index";
import {
  loadCanonicalV4,
  toCompilerCard,
  roundTripCard,
  type CanonicalV4Envelope,
} from "../canonical-v4-adapter";

const CANONICAL_V4 =
  process.env.CANONICAL_V4 ??
  "/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/04-card/canonical-v4.json";
const TIER_FIXTURE = path.join(__dirname, "..", "..", "fixtures", "canonical-v4-locked-tiers.json");

const NOW = "2026-12-29T00:00:00.000Z";
const RUNTIME = {
  agentBinaryPath: "/usr/local/bin/zeroclaw",
  holdQueue: null,
  inference: null,
  pocketbase: null,
};

const envelope: CanonicalV4Envelope = loadCanonicalV4(CANONICAL_V4);
const payload = envelope.canonical_payload;
const card = toCompilerCard(payload);
const acting = roundTripCard(card);
const tiers = JSON.parse(fs.readFileSync(TIER_FIXTURE, "utf8")).tiers;

function stripMeta(c: any): any {
  const b: any = {};
  for (const k of Object.keys(c)) {
    if (k === "hash" || k === "acting_hash" || k.startsWith("_")) continue;
    b[k] = c[k];
  }
  return b;
}

test("canonical-v4 envelope parses and the compiler hash matches the file record_hash", () => {
  assert.equal(typeof envelope.canonical_payload, "object");
  assert.equal(cardHash(payload), envelope.record_hash);
  assert.match(envelope.record_hash, /^[0-9a-f]{64}$/);
});

test("adapter maps the canonical envelope to a flat id/version card and preserves Q/B nulls", () => {
  assert.equal(card.id, "NostLink");
  assert.equal(card.version, 4);
  assert.equal(card.previous_version, 3);
  assert.equal(card.status, "draft");

  assert.equal(card.owner_questions.length, 9);
  assert.equal(card.blockers.length, 5);
  assert.deepEqual(card.owner_questions, payload.owner_questions);
  assert.deepEqual(card.blockers, payload.blockers);

  for (const q of card.owner_questions) {
    assert.equal(q.status, "OPEN");
    assert.equal(q.owner_answer, null);
    assert.equal(q.answered_at, null);
    assert.equal(q.resulting_version, null);
  }
  for (const b of card.blockers) {
    assert.equal(b.status, "OPEN");
    assert.equal(b.blocker_value, null);
    assert.equal(b.value_filled, false);
    assert.equal(b.owner_answer, null);
  }

  // Gate 1 stays HOLD: no confirmer, no confirmed version/hash, partial approval.
  assert.equal(payload.prior_verdict, "CARD integrity UNVERIFIED");
  assert.equal(payload.confirmed_version, null);
  assert.equal(payload.confirmed_hash, null);
  assert.equal(payload.confirmed_by, null);
  assert.equal(payload.confirmed_at, null);
  assert.equal(payload.confirmation_evidence, null);
  assert.equal(payload.approval_decision.partial, true);
  assert.equal(payload.approval_decision.confirmer_name, null);
  assert.match(payload.change_summary, /Gate 1 remains HOLD/);
});

test("compiler resolves raw canonical id/version from identity.name/card_version", () => {
  assert.equal(payload.id, undefined);
  assert.equal(payload.version, undefined);
  assert.equal(resolveCardIds(payload).id, "NostLink");
  assert.equal(resolveCardIds(payload).version, 4);
  // Flat fields win when present; no coercion of a string version.
  assert.equal(resolveCardIds({ id: "dna_x", version: 2, card_version: 9 }).id, "dna_x");
  assert.equal(resolveCardIds({ id: "dna_x", version: 2, card_version: 9 }).version, 2);
  assert.equal(resolveCardIds({ id: "dna_x", card_version: 9 }).version, 9);

  const out = compileCard(payload, NOW);
  assert.equal(out.policySeed.card_id, "NostLink");
  assert.equal(out.policySeed.card_version, 4);
  assert.equal(out.toolAllowlist.card_id, "NostLink");
  assert.equal(out.ragManifest.card_id, "NostLink");
  assert.match(out.systemPrompt, /Business DNA card NostLink \(v4\)/);
  assert.match(out.systemPrompt, /You are the AI employee of \*\*NostLink\*\*\./);
});

test("locked tiers: three priced rows match the fixture; Elite is custom and not on the card", () => {
  assert.equal(payload.offers.length, 3);
  assert.deepEqual(payload.offers.map((o: any) => o.name), ["Lean", "Assistant", "Full"]);
  assert.equal(payload.offers.some((o: any) => o.name === "Elite"), false);

  const prices = new Map<string, any>((payload.pricing.prices ?? []).map((p: any) => [p.offer_id, p]));
  const expected = [
    { name: "Lean", offer: "O-001", price: "PR-001", monthly: 299, setup: 750, minutes: 500 },
    { name: "Assistant", offer: "O-002", price: "PR-002", monthly: 500, setup: 1000, minutes: 1000 },
    { name: "Full", offer: "O-003", price: "PR-003", monthly: 1500, setup: 1500, minutes: 2000 },
  ];
  for (const e of expected) {
    const offer = payload.offers.find((o: any) => o.name === e.name);
    const price = prices.get(e.offer);
    assert.ok(offer, `${e.name} offer missing`);
    assert.ok(price, `${e.name} price row missing`);
    assert.equal(offer.price_id, e.price);
    assert.equal(price.monthly, e.monthly);
    assert.equal(price.setup, e.setup);
    assert.equal(price.status, "LOCKED");
    const mapped = card.offerings.find((o: any) => o.name === e.name);
    assert.equal(mapped.price, e.monthly);
    assert.equal(mapped.setup, e.setup);
    assert.equal(mapped.voice_minutes, e.minutes);
  }

  const elite = tiers.find((t: any) => t.name === "Elite");
  assert.ok(elite);
  assert.equal(elite.monthly, null);
  assert.equal(elite.setup, null);
  assert.equal(elite.voice_minutes, null);
  assert.equal(elite.on_card, false);
  assert.equal(elite.billing, "contact-us");
  assert.equal(card.offerings.some((o: any) => o.name === "Elite"), false);
});

test("compiler output is deterministic and binds the canonical card id/version", () => {
  const a = compileCard(card, NOW);
  const b = compileCard(JSON.parse(JSON.stringify(card)), NOW);
  assert.equal(canonicalJson(a), canonicalJson(b));
  assert.equal(a.policySeed.card_id, "NostLink");
  assert.equal(a.policySeed.card_version, 4);
  assert.equal(a.toolAllowlist.card_id, "NostLink");
  assert.equal(a.ragManifest.card_id, "NostLink");
});

test("compiled system prompt and Hugo menu carry the locked tiers and no Elite price", () => {
  const out = compileCard(card, NOW);
  assert.match(out.systemPrompt, /NostLink/);
  assert.match(out.systemPrompt, /Lean/);
  assert.match(out.systemPrompt, /\$299/);
  assert.match(out.systemPrompt, /\$750/);
  assert.match(out.systemPrompt, /500 voice minutes/);
  assert.match(out.systemPrompt, /Assistant/);
  assert.match(out.systemPrompt, /\$500/);
  assert.match(out.systemPrompt, /\$1,?000/);
  assert.match(out.systemPrompt, /1000 voice minutes/);
  assert.match(out.systemPrompt, /Full/);
  assert.match(out.systemPrompt, /\$1,?500/);
  assert.match(out.systemPrompt, /\$1,?500\./);
  assert.match(out.systemPrompt, /2000 voice minutes/);
  assert.doesNotMatch(out.systemPrompt, /Elite/);

  const menu = out.hugoSite["content/menu.md"];
  assert.match(menu, /Lean/);
  assert.match(menu, /\$299/);
  assert.match(menu, /\$750/);
  assert.match(menu, /Assistant/);
  assert.match(menu, /\$500/);
  assert.match(menu, /\$1,?000/);
  assert.match(menu, /Full/);
  assert.match(menu, /\$1,?500/);
  assert.doesNotMatch(menu, /Elite/);
});

test("policy seed maps all five policies and preserves the three null rules", () => {
  const out = compileCard(card, NOW);
  assert.equal(out.policySeed.rules.length, 5);
  assert.equal(out.policySeed.rules.filter((r: any) => r.rule == null).length, 3);
  assert.equal(out.policySeed.rules.filter((r: any) => r.rule != null).length, 2);
  assert.ok(out.policySeed.rules.some((r: any) => r.topic === "support_model"));
  assert.ok(out.policySeed.rules.some((r: any) => r.topic === "no_lock_in"));
});

test("tool allowlist and RAG manifest are faithful with no invented knowledge or channels", () => {
  const out = compileCard(card, NOW);
  assert.ok(out.toolAllowlist.tools.length >= 6);
  assert.ok(out.toolAllowlist.tools.some((t: any) => t.tool === "kb.search"));
  assert.ok(!out.toolAllowlist.tools.some((t: any) => t.tool === "email.send"));
  assert.deepEqual(out.ragManifest.corpora, []);
});

test("CARD.md round-trips the acting layer and both hashes verify", () => {
  const md = emitCardMd(acting, []);
  const v = verifyCardMd(md);
  assert.equal(v.ok, true, v.reason);
  const p = parseCardMd(md);
  assert.equal(canonicalJson(stripMeta(p.card)), canonicalJson(stripMeta(acting)));
  assert.equal(p.frontmatter.acting_hash, "sha256:" + actingHash(acting));
  assert.equal(
    p.frontmatter.hash,
    "sha256:" + cardHash({ ...acting, acting_hash: actingHash(acting) }),
  );
});

test("canonical acting layer round-trips with null identity fields and both hashes verify", () => {
  const patched = { ...payload, id: payload.identity.name, version: payload.card_version };
  const projected = roundTripCard(patched);
  const md = emitCardMd(projected, []);
  const v = verifyCardMd(md);
  assert.equal(v.ok, true, v.reason);
  const p = parseCardMd(md).card;
  assert.deepEqual(p.identity, projected.identity);
  assert.equal(p.identity.one_line_description, null);
  assert.equal(p.identity.business_category, null);
  assert.equal(p.identity.owner_decision_maker, null);
  assert.equal(actingHash(p), actingHash(projected));
  assert.equal(cardHash(p), cardHash({ ...projected, acting_hash: actingHash(projected) }));
});

test("default runtime binds the mapped canonical card to the OpenShell policy", () => {
  const out = compileCard(card, NOW, [], RUNTIME);
  const policy = out.openshellPolicy;
  assert.ok(policy, "expected an OpenShell policy with a runtime");
  assert.equal(policy!.card_id, "NostLink");
  assert.equal(policy!.card_version, 4);
});