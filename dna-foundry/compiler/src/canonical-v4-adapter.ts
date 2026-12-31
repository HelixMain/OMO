/**
 * Internal fixture adapter: canonical-v4 envelope -> compiler card shape.
 *
 * The canonical card is an envelope around canonical_payload with card_version
 * and a flat pricing.prices table. The compiler's card shape uses id/version
 * and offerings with price/setup. This adapter is fixture-only; it does not
 * change the canonical file and does not add Elite (the card does not carry it).
 *
 * Nulls are preserved by copying the canonical arrays/objects. The three priced
 * offers are joined to their price rows; setup and voice_minutes are derived
 * from those rows for the compiler's flat offering shape. Elite remains absent
 * from the card and is asserted as custom/contact-us in the fixture test.
 */
import fs from "fs";

export const DEFAULT_CANONICAL_V4 =
  "/var/lib/openbot/OpenBot/Shared/Library/Clients/NostLink/04-card/canonical-v4.json";

export interface CanonicalV4Envelope {
  canonical_payload: any;
  record_hash: string;
  hash_note?: string;
}

export function loadCanonicalV4(path = DEFAULT_CANONICAL_V4): CanonicalV4Envelope {
  const raw = fs.readFileSync(path, "utf8");
  const envelope = JSON.parse(raw) as CanonicalV4Envelope;
  if (!envelope || typeof envelope.canonical_payload !== "object" || envelope.canonical_payload === null) {
    throw new Error(`canonical-v4 envelope has no canonical_payload: ${path}`);
  }
  if (typeof envelope.record_hash !== "string" || !/^[0-9a-f]{64}$/.test(envelope.record_hash)) {
    throw new Error(`canonical-v4 record_hash is not a sha256 hex digest: ${path}`);
  }
  return envelope;
}

function voiceMinutes(included: string): number | null {
  const m = /(\d+)\s+voice minutes/.exec(included);
  return m ? Number(m[1]) : null;
}

function offerDescription(included: string, setup: number | null): string {
  const setupText = setup === null || setup === undefined ? "" : ` Setup: $${setup}.`;
  return `${included}${setupText}`;
}

/** Map the canonical payload to the compiler's flat card shape. */
export function toCompilerCard(payload: any): any {
  if (!payload || typeof payload !== "object") throw new Error("canonical payload is not an object");
  if (typeof payload.card_version !== "number") throw new Error("canonical payload missing card_version");

  const prices = new Map<string, any>(
    (payload.pricing?.prices ?? []).map((p: any) => [p.price_id, p]),
  );

  const offerings = (payload.offers ?? []).map((o: any) => {
    const price = prices.get(o.price_id);
    if (!price) throw new Error(`no price row for offer ${o.id} / ${o.price_id}`);
    return {
      name: o.name,
      description: offerDescription(o.included ?? "", price.setup ?? null),
      price: price.monthly,
      setup: price.setup,
      voice_minutes: voiceMinutes(o.included ?? ""),
      price_id: price.price_id,
      offer_id: o.id,
      status: o.status,
      prov: o.prov,
    };
  });

  return {
    id: payload.id ?? payload.identity?.name ?? "nostlink",
    organization_id: payload.organization_id ?? "nostlink",
    version: payload.card_version,
    previous_version: payload.previous_version ?? null,
    previous_hash: payload.previous_hash ?? null,
    status: String(payload.status ?? "draft").toLowerCase(),
    created_at: payload.last_mutation_at ?? null,
    updated_at: payload.last_mutation_at ?? null,
    identity: { ...payload.identity },
    offerings,
    operations: { hours: null, channels: [] },
    policies: (payload.policies ?? []).map((p: any) => ({ topic: p.name, rule: p.rule ?? null })),
    knowledge: [],
    field_provenance: {},
    // Preserve the canonical Q/B and gate records exactly; the compiler
    // ignores them in its outputs, but the fixture card must not drop them.
    owner_questions: payload.owner_questions ?? [],
    blockers: payload.blockers ?? [],
    internal_controls: payload.internal_controls ?? [],
    locked_group_approval: payload.locked_group_approval ?? null,
    pricing: payload.pricing ?? null,
    brand: payload.brand ?? null,
    site: payload.site ?? null,
    contact: payload.contact ?? [],
    doors: payload.doors ?? [],
    domain_purchase_status: payload.domain_purchase_status ?? null,
    change_summary: payload.change_summary ?? null,
    prior_verdict: payload.prior_verdict ?? null,
    confirmed_version: payload.confirmed_version ?? null,
    confirmed_hash: payload.confirmed_hash ?? null,
    confirmed_by: payload.confirmed_by ?? null,
    confirmed_at: payload.confirmed_at ?? null,
    confirmation_evidence: payload.confirmation_evidence ?? null,
    approval_decision: payload.approval_decision ?? null,
  };
}

/** The subset of the card the CARD.md emitter/parser round-trips. */
export function actingLayer(card: any): any {
  const out: any = {
    id: card.id,
    version: card.version,
    previous_version: card.previous_version ?? null,
    previous_hash: card.previous_hash ?? null,
    status: card.status,
    created_at: card.created_at ?? null,
    updated_at: card.updated_at ?? null,
    identity: card.identity,
    offerings: card.offerings,
    operations: card.operations,
    policies: card.policies,
  };
  if (card.voice && Object.keys(card.voice).length > 0) out.voice = card.voice;
  if (Array.isArray(card.knowledge) && card.knowledge.length > 0) out.knowledge = card.knowledge;
  if (card.field_provenance && Object.keys(card.field_provenance).length > 0) {
    out.field_provenance = card.field_provenance;
  }
  return out;
}

/**
 * A round-trip-safe projection: the emitter writes non-null string/number
 * identity scalars, machine-anchors null identity leaves, and machine-anchors
 * boolean identity leaves; the parser restores all three. The projection keeps
 * nulls and booleans so the full hash includes them, but still drops objects and
 * arrays that the prose cannot represent. The full card keeps every null; this
 * projection is only for the CARD.md integrity check.
 */
export function roundTripCard(card: any): any {
  const identity: any = {};
  for (const [k, v] of Object.entries(card.identity ?? {})) {
    if (
      v === null ||
      typeof v === "string" ||
      typeof v === "number" ||
      typeof v === "boolean"
    )
      identity[k] = v;
  }
  const out: any = {
    id: card.id,
    organization_id: card.organization_id ?? "nostlink",
    version: card.version,
    previous_version: card.previous_version ?? null,
    previous_hash: card.previous_hash ?? null,
    status: card.status,
    identity,
  };
  // The emitter/parser omit empty or absent collections, so keep the
  // projection identical rather than writing null offerings/policies.
  if (card.offerings != null) out.offerings = card.offerings;
  if (card.policies != null) out.policies = card.policies;
  // The emitter omits the updated timestamp when both timestamps are null, and
  // the parser restores none; keep the projection identical to that output.
  if (card.created_at != null) out.created_at = card.created_at;
  if (card.voice && Object.keys(card.voice).length > 0) out.voice = card.voice;
  if (Array.isArray(card.knowledge) && card.knowledge.length > 0) out.knowledge = card.knowledge;
  if (card.field_provenance && Object.keys(card.field_provenance).length > 0) {
    out.field_provenance = card.field_provenance;
  }
  if (
    card.operations &&
    Object.values(card.operations).some(
      (v: any) => v !== null && !(Array.isArray(v) && v.length === 0),
    )
  ) {
    out.operations = card.operations;
  }
  return out;
}