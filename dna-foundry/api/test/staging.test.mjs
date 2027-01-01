/**
 * Owner staging queue acceptance: extraction job lands unlisted with pipeline
 * status -> approve connects to public directory (approve+publish) -> delete
 * archives CARD data before removing. Temp root only; nothing real published.
 */
import test from "node:test";
import assert from "node:assert/strict";
import { mkdtempSync, existsSync, readdirSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const API_DIR = join(dirname(fileURLToPath(import.meta.url)), "..");
const load = createRequire(join(API_DIR, "test/staging.test.mjs"));
const staging = load(join(API_DIR, "dist/services/staging.js"));
const directory = load(join(API_DIR, "dist/services/directory.js"));

function makeCard(id) {
  return {
    id,
    organizationId: "staging-test",
    version: 1,
    status: "draft",
    created_at: "2027-01-01T08:00:00Z",
    identity: { name: "Staging Test Co", website: "https://staging.example.test" },
  };
}

test("staging: create unlisted, pipeline update, approve lists, delete archives", () => {
  const root = mkdtempSync(join(tmpdir(), "nostlink-staging-"));

  const created = staging.createStagingEntry(
    { card: makeCard("dna_staging_test_co"), source_url: "https://staging.example.test", pipeline: { book: "ready" } },
    { actor: "operator", root, publicBaseUrl: "https://dashboard.example.test" },
  );
  assert.equal(created.ok, true, JSON.stringify(created));
  assert.equal(created.row.listed, false);
  assert.equal(created.row.pipeline.card, "ready");
  assert.equal(created.row.pipeline.book, "ready");
  assert.equal(created.row.pipeline.site, "pending");
  assert.equal(directory.listPublicDirectory(root).length, 0, "staged company must not be public");

  const updated = staging.updateStagingPipeline(created.entry.staging_id, { site: "ready", sid: "running" }, { root });
  assert.equal(updated.ok, true);
  assert.equal(updated.row.pipeline.site, "ready");
  assert.equal(updated.row.pipeline.sid, "running");

  const approved = staging.approveStagingEntry(created.entry.staging_id, {
    actor: "operator", baseUrl: "https://dashboard.example.test", root,
  });
  assert.equal(approved.ok, true, JSON.stringify(approved));
  assert.equal(directory.listPublicDirectory(root).length, 1, "approve must connect to directory");
  const queue = staging.listStagingQueue(root);
  assert.equal(queue[0].listed, true);

  // Listed entries refuse delete.
  const refused = staging.deleteStagingEntry(created.entry.staging_id, { actor: "operator", root });
  assert.equal(refused.ok, false);
  assert.equal(refused.code, "STAGING_LISTED");

  // Second entry: delete archives before removal.
  const second = staging.createStagingEntry(
    { card: makeCard("dna_staging_delete_co") },
    { actor: "operator", root, publicBaseUrl: "https://dashboard.example.test" },
  );
  assert.equal(second.ok, true, JSON.stringify(second));
  const deleted = staging.deleteStagingEntry(second.entry.staging_id, { actor: "operator", root });
  assert.equal(deleted.ok, true, JSON.stringify(deleted));
  assert.ok(existsSync(join(deleted.archived_to, "staging.json")));
  assert.ok(existsSync(join(deleted.archived_to, "submission.json")), "CARD submission archived, not hard-deleted");
  const archivedCard = JSON.parse(readFileSync(join(deleted.archived_to, "submission.json"), "utf8"));
  assert.equal(archivedCard.card.id, "dna_staging_delete_co");
  assert.equal(directory.readDirectorySubmission(second.entry.submission_id, root), null);
  assert.ok(!staging.listStagingQueue(root).some((r) => r.staging_id === second.entry.staging_id));
  assert.ok(readdirSync(join(root, "archive")).length >= 1);
});
