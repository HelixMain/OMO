/**
 * CARD.md — canonical JSON helpers + emitter.
 *
 * canonicalJson / cardHash replicate Python's
 *   json.dumps(obj, sort_keys=True, separators=(",", ":"))
 * so the frontmatter `hash` in CARD.md equals the swarm's card["hash"].
 * Tampering with either view is detectable.
 */
import { createHash } from "crypto";

export function canonicalJson(v: any): string {
  return canonValue(prune(v));
}

function canonValue(v: any): string {
  if (v === null || v === undefined) return "null";
  if (Array.isArray(v)) return "[" + v.map(canonValue).join(",") + "]";
  if (typeof v === "object") {
    const keys = Object.keys(v).sort();
    return "{" + keys.map((k) => canonStr(k) + ":" + canonValue(v[k])).join(",") + "}";
  }
  if (typeof v === "string") return canonStr(v);
  if (typeof v === "number") {
    if (!isFinite(v)) throw new Error("non-finite number in card");
    return JSON.stringify(v);
  }
  return JSON.stringify(v);
}

/** Bottom-up prune, mirroring Python's canonical._prune: empty arrays and
 *  empty objects as object values are identical to a missing key for
 *  identity purposes ("threats": [] === no threats key). */
function prune(v: any): any {
  if (Array.isArray(v)) return v.map(prune);
  if (v !== null && typeof v === "object") {
    const out: any = {};
    for (const k of Object.keys(v)) {
      const pv = prune(v[k]);
      if (Array.isArray(pv) && pv.length === 0) continue;
      if (pv !== null && typeof pv === "object" && Object.keys(pv).length === 0) continue;
      out[k] = pv;
    }
    return out;
  }
  return v;
}

/** JSON string with Python ensure_ascii=False semantics: non-ASCII stays
 *  literal, matching the canonical-v4 record_hash. Built without \u escapes:
 *  take JSON's own inner encoding. */
function canonStr(s: string): string {
  return JSON.stringify(s);
}

/** SHA-256 hex of the canonical JSON, excluding the card's own `hash`
 *  and any `_`-prefixed ephemeral fields. Equals the swarm's card["hash"]. */
export function cardHash(card: any): string {
  const body: any = {};
  for (const k of Object.keys(card)) {
    if (k !== "hash" && k.charAt(0) !== "_") body[k] = card[k];
  }
  return createHash("sha256").update(canonicalJson(body), "utf8").digest("hex");
}

