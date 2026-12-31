/**
 * Resolve the compiler's flat card.id/card.version from the canonical API
 * field names (identity.name / card_version) when the flat fields are absent.
 *
 * The canonical envelope is the API/MCP domain; the compiler card is the flat
 * build domain. Both carry the same identity and version, just under different
 * names. This is a pure read: it never invents an id or version, and it leaves
 * an already-flat card untouched.
 */
export function resolveCardIds(card: any): any {
  if (!card || typeof card !== "object") return card;

  const id =
    typeof card.id === "string" && card.id
      ? card.id
      : typeof card.identity?.name === "string" && card.identity.name
        ? card.identity.name
        : card.id;

  const version = Number.isInteger(card.version)
    ? card.version
    : Number.isInteger(card.card_version)
      ? card.card_version
      : card.version;

  if (id === card.id && version === card.version) return card;
  return { ...card, id, version };
}