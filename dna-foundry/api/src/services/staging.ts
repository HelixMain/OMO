/**
 * staging — owner approve/delete queue for extraction jobs.
 *
 * A staging entry wraps a directory submission (the CARD record) with
 * pipeline status (card/book/site/sid). Extraction jobs land here unlisted;
 * nothing is public until the owner approves, which runs the existing
 * review-approve + publish-listing path in one action. Delete archives the
 * staging entry AND its submission under _directory/archive/ before removing
 * them from the live queue — CARD data is never hard-deleted.
 *
 * Storage: <directoryRoot>/staging/<stg_id>.json (0600)
 *          <directoryRoot>/archive/<stg_id>-<ts>/ (staging.json + submission.json)
 * Draft submissions with no staging entry (manual SubmitCard form) are
 * surfaced as implicit staging rows so one queue shows everything awaiting
 * the owner.
 */
import * as crypto from "crypto";
import * as fs from "fs";
import * as path from "path";
import {
  directoryRoot,
  isSubmissionId,
  listDirectorySubmissions,
  listPublicDirectory,
  publishDirectorySubmission,
  readDirectorySubmission,
  reviewDirectorySubmission,
  submitPublicCard,
  type DirectoryError,
  type Ok,
} from "./directory";

export type PipelineStep = "pending" | "running" | "ready" | "failed" | "skipped";
export interface PipelineStatus {
  card: PipelineStep;
  book: PipelineStep;
  site: PipelineStep;
  sid: PipelineStep;
}

export interface StagingEntry {
  staging_id: string;
  submission_id: string;
  source: "extraction" | "manual" | "import";
  source_url: string | null;
  company_id: string | null;
  state: "staged" | "approved" | "listed";
  pipeline: PipelineStatus;
  created_at: string;
  updated_at: string;
  approved_at?: string;
  listing_id?: string;
  pomelli_export?: { file: string; attached_at: string; bytes: number };
}

const STAGING_ID_RE = /^stg_[a-z0-9][a-z0-9_-]{2,63}$/;
const STEPS: PipelineStep[] = ["pending", "running", "ready", "failed", "skipped"];

function fail(status: number, code: string, error: string): DirectoryError {
  return { ok: false, status, code, error };
}
function nowIso(): string {
  return new Date().toISOString();
}
function stagingDir(root: string): string {
  return path.join(root, "staging");
}
function archiveDir(root: string): string {
  return path.join(root, "archive");
}
function writeJsonAtomic(file: string, value: unknown): void {
  fs.mkdirSync(path.dirname(file), { recursive: true, mode: 0o700 });
  const tmp = `${file}.tmp-${process.pid}-${crypto.randomBytes(4).toString("hex")}`;
  fs.writeFileSync(tmp, JSON.stringify(value, null, 2), { mode: 0o600 });
  fs.renameSync(tmp, file);
}
function readJson<T = any>(file: string): T | null {
  try {
    return JSON.parse(fs.readFileSync(file, "utf8")) as T;
  } catch {
    return null;
  }
}
export function isStagingId(v: unknown): v is string {
  return typeof v === "string" && STAGING_ID_RE.test(v);
}
function newStagingId(): string {
  return `stg_${Date.now().toString(36)}${crypto.randomBytes(3).toString("hex")}`;
}
function cleanPipeline(raw: unknown, base?: PipelineStatus): PipelineStatus {
  const out: PipelineStatus = base ?? { card: "ready", book: "pending", site: "pending", sid: "pending" };
  if (raw && typeof raw === "object" && !Array.isArray(raw)) {
    for (const k of ["card", "book", "site", "sid"] as const) {
      const v = (raw as Record<string, unknown>)[k];
      if (typeof v === "string" && STEPS.includes(v as PipelineStep)) out[k] = v as PipelineStep;
    }
  }
  return out;
}

export function readStagingEntry(id: string, root = directoryRoot()): StagingEntry | null {
  if (!isStagingId(id)) return null;
  return readJson<StagingEntry>(path.join(stagingDir(root), `${id}.json`));
}

function listStagingEntries(root: string): StagingEntry[] {
  let names: string[] = [];
  try {
    names = fs.readdirSync(stagingDir(root)).filter((n) => n.endsWith(".json") && !n.includes(".tmp-"));
  } catch {
    return [];
  }
  return names
    .map((n) => readJson<StagingEntry>(path.join(stagingDir(root), n)))
    .filter((e): e is StagingEntry => !!e && isStagingId(e.staging_id))
    .sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)));
}

/** One queue row: staging entry (or implicit manual draft) + its submission. */
export function stagingRow(entry: StagingEntry, root: string): Record<string, any> | null {
  const submission = readDirectorySubmission(entry.submission_id, root);
  if (!submission) return null;
  const listing = listPublicDirectory(root)
    .map((e) => e.listing)
    .find(
      (l: any) =>
        l.card_id === submission.card?.id &&
        Number(l.card_version) === Number(submission.card?.version) &&
        l.card_hash === submission.card?.hash,
    );
  return {
    ...entry,
    listed: Boolean(listing),
    listing_id: listing?.listing_id ?? entry.listing_id ?? null,
    submission_state: submission.state,
    card: {
      id: submission.card?.id ?? null,
      version: submission.card?.version ?? null,
      hash: submission.card?.hash ?? null,
      name: submission.card?.identity?.name ?? null,
      tagline: submission.card?.identity?.tagline ?? null,
      website: submission.card?.identity?.website ?? null,
    },
    doors: submission.doors ?? {},
  };
}

export function listStagingQueue(root = directoryRoot()): Array<Record<string, any>> {
  const entries = listStagingEntries(root);
  const covered = new Set(entries.map((e) => e.submission_id));
  const rows: Array<Record<string, any>> = [];
  for (const entry of entries) {
    const row = stagingRow(entry, root);
    if (row) rows.push(row);
  }
  // Implicit rows: draft/approved submissions nobody staged (manual form).
  for (const s of listDirectorySubmissions(root)) {
    if (covered.has(s.submission_id) || s.state === "rejected") continue;
    const implicit: StagingEntry = {
      staging_id: s.submission_id,
      submission_id: s.submission_id,
      source: "manual",
      source_url: typeof s.card?.identity?.website === "string" ? s.card.identity.website : null,
      company_id: typeof s.card?.organizationId === "string" ? s.card.organizationId : null,
      state: s.state === "approved" ? "approved" : "staged",
      pipeline: { card: "ready", book: "pending", site: "pending", sid: "pending" },
      created_at: String(s.submitted_at ?? ""),
      updated_at: String(s.submitted_at ?? ""),
    };
    const row = stagingRow(implicit, root);
    if (row) rows.push({ ...row, implicit: true });
  }
  return rows.sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)));
}

/**
 * Land an extraction job in staging. Accepts {card, doors?} (server signs the
 * public bundle via the existing intake) or {submission_id} for an existing
 * draft. Owner/operator auth is enforced by the route.
 */
export function createStagingEntry(
  raw: unknown,
  opts: { actor: string; root?: string; publicBaseUrl?: string },
): Ok<{ entry: StagingEntry; row: Record<string, any> }> | DirectoryError {
  const root = opts.root ?? directoryRoot();
  if (!raw || typeof raw !== "object" || Array.isArray(raw))
    return fail(400, "STAGING_INVALID", "staging body must be an object");
  const rec = raw as Record<string, any>;
  let submissionId: string;
  if (typeof rec.submission_id === "string") {
    if (!isSubmissionId(rec.submission_id) || !readDirectorySubmission(rec.submission_id, root))
      return fail(404, "SUBMISSION_NOT_FOUND", "no such submission to stage");
    submissionId = rec.submission_id;
    const dupe = listStagingEntries(root).find((e) => e.submission_id === submissionId);
    if (dupe) return fail(409, "STAGING_DUPLICATE", `already staged as ${dupe.staging_id}`);
  } else if (rec.card && typeof rec.card === "object") {
    const intake = submitPublicCard(
      { card: rec.card, ...(rec.doors ? { doors: rec.doors } : {}) },
      { root, publicBaseUrl: opts.publicBaseUrl },
    );
    if (!intake.ok) return intake;
    submissionId = intake.submission.submission_id;
  } else {
    return fail(400, "STAGING_INVALID", "provide {card, doors?} or {submission_id}");
  }
  const at = nowIso();
  const entry: StagingEntry = {
    staging_id: newStagingId(),
    submission_id: submissionId,
    source: rec.source === "manual" || rec.source === "import" ? rec.source : "extraction",
    source_url: typeof rec.source_url === "string" && rec.source_url.trim() ? rec.source_url.trim() : null,
    company_id: typeof rec.company_id === "string" && rec.company_id.trim() ? rec.company_id.trim() : null,
    state: "staged",
    pipeline: cleanPipeline(rec.pipeline),
    created_at: at,
    updated_at: at,
  };
  writeJsonAtomic(path.join(stagingDir(root), `${entry.staging_id}.json`), entry);
  const row = stagingRow(entry, root);
  return { ok: true, entry, row: row ?? { ...entry } };
}

/** Resolve a queue id (stg_… or implicit sub_…) to entry + submission. */
function resolve(id: string, root: string): { entry: StagingEntry; implicit: boolean } | null {
  const entry = readStagingEntry(id, root);
  if (entry) return { entry, implicit: false };
  if (isSubmissionId(id)) {
    const s = readDirectorySubmission(id, root);
    if (!s) return null;
    const existing = listStagingEntries(root).find((e) => e.submission_id === id);
    if (existing) return { entry: existing, implicit: false };
    return {
      implicit: true,
      entry: {
        staging_id: id,
        submission_id: id,
        source: "manual",
        source_url: null,
        company_id: null,
        state: s.state === "approved" ? "approved" : "staged",
        pipeline: { card: "ready", book: "pending", site: "pending", sid: "pending" },
        created_at: String(s.submitted_at ?? ""),
        updated_at: String(s.submitted_at ?? ""),
      },
    };
  }
  return null;
}

export function updateStagingPipeline(
  id: string,
  raw: unknown,
  opts: { root?: string } = {},
): Ok<{ entry: StagingEntry; row: Record<string, any> }> | DirectoryError {
  const root = opts.root ?? directoryRoot();
  const found = resolve(id, root);
  if (!found) return fail(404, "STAGING_NOT_FOUND", "no such staging entry");
  const entry = found.entry;
  if (found.implicit) entry.staging_id = newStagingId();
  entry.pipeline = cleanPipeline(raw, { ...entry.pipeline });
  entry.updated_at = nowIso();
  writeJsonAtomic(path.join(stagingDir(root), `${entry.staging_id}.json`), entry);
  return { ok: true, entry, row: stagingRow(entry, root) ?? { ...entry } };
}

/**
 * Owner Approve = review-approve (if still draft) + publish listing, one
 * action, reusing the existing directory paths and receipts.
 */
export function approveStagingEntry(
  id: string,
  opts: { actor: string; baseUrl: string; root?: string },
): Ok<{ entry: StagingEntry; listing: any; already_listed: boolean }> | DirectoryError {
  const root = opts.root ?? directoryRoot();
  const found = resolve(id, root);
  if (!found) return fail(404, "STAGING_NOT_FOUND", "no such staging entry");
  const entry = found.entry;
  const submission = readDirectorySubmission(entry.submission_id, root);
  if (!submission) return fail(404, "SUBMISSION_NOT_FOUND", "staging submission is missing");
  if (submission.state === "rejected")
    return fail(409, "STAGING_REJECTED", "a rejected submission cannot be approved from staging");
  if (submission.state === "draft") {
    const reviewed = reviewDirectorySubmission(entry.submission_id, "approved", {
      actor: opts.actor,
      by: opts.actor,
      reason: null,
      root,
    });
    if (!reviewed.ok) return reviewed;
  }
  const published = publishDirectorySubmission(entry.submission_id, {
    baseUrl: opts.baseUrl,
    actor: opts.actor,
    root,
  });
  if (!published.ok) return published;
  if (found.implicit) entry.staging_id = newStagingId();
  entry.state = "listed";
  entry.approved_at = nowIso();
  entry.listing_id = published.listing.listing_id;
  entry.updated_at = entry.approved_at;
  writeJsonAtomic(path.join(stagingDir(root), `${entry.staging_id}.json`), entry);
  return { ok: true, entry, listing: published.listing, already_listed: Boolean(published.already_listed) };
}

/**
 * Owner Delete: archive staging entry + submission first, then remove both
 * from the live queue. Refuses while listed (demote first) so a public
 * listing never points at archived data.
 */
export function deleteStagingEntry(
  id: string,
  opts: { actor: string; root?: string },
): Ok<{ archived_to: string; submission_id: string }> | DirectoryError {
  const root = opts.root ?? directoryRoot();
  const found = resolve(id, root);
  if (!found) return fail(404, "STAGING_NOT_FOUND", "no such staging entry");
  const entry = found.entry;
  const row = stagingRow(entry, root);
  if (row?.listed)
    return fail(409, "STAGING_LISTED", "entry is listed in the public directory; demote it before deleting");
  const submission = readDirectorySubmission(entry.submission_id, root);
  const stamp = nowIso().replace(/[:.]/g, "-");
  const dest = path.join(archiveDir(root), `${entry.staging_id}-${stamp}`);
  fs.mkdirSync(dest, { recursive: true, mode: 0o700 });
  writeJsonAtomic(path.join(dest, "staging.json"), {
    ...entry,
    deleted_at: nowIso(),
    deleted_by: opts.actor,
  });
  if (submission) writeJsonAtomic(path.join(dest, "submission.json"), submission);
  // Archive verified on disk before anything leaves the live queue.
  if (!readJson(path.join(dest, "staging.json")))
    return fail(500, "STAGING_ARCHIVE_FAILED", "archive write could not be verified; nothing removed");
  const submissionFile = path.join(root, "submissions", `${entry.submission_id}.json`);
  if (submission && fs.existsSync(submissionFile)) fs.unlinkSync(submissionFile);
  if (!found.implicit) {
    const entryFile = path.join(stagingDir(root), `${entry.staging_id}.json`);
    if (fs.existsSync(entryFile)) fs.unlinkSync(entryFile);
  }
  return { ok: true, archived_to: dest, submission_id: entry.submission_id };
}

/**
 * Attach an owner-supplied Pomelli export JSON to a staging entry.
 * Stored 0600 beside the entry; extraction reads it via --pomelli-file.
 * Inferred data only: importer caps confidence, confirm/private.
 */
export function attachPomelliExport(
  id: string, raw: unknown, opts: { root?: string } = {},
): Ok<{ entry: StagingEntry; pomelli_file: string }> | DirectoryError {
  const root = opts.root ?? directoryRoot();
  const found = resolve(id, root);
  if (!found) return fail(404, "STAGING_NOT_FOUND", "no such staging entry");
  const rec = (raw && typeof raw === "object" && !Array.isArray(raw))
    ? raw as Record<string, any> : null;
  const exp = rec?.export ?? rec;
  if (!exp || typeof exp !== "object" || Array.isArray(exp) || !Object.keys(exp).length)
    return fail(400, "POMELLI_INVALID", "provide {export: {...}} Pomelli JSON object");
  const entry = found.entry;
  if (found.implicit) entry.staging_id = newStagingId();
  const file = path.join(stagingDir(root), `${entry.staging_id}.pomelli.json`);
  writeJsonAtomic(file, exp);
  entry.pomelli_export = {
    file, attached_at: nowIso(),
    bytes: Buffer.byteLength(JSON.stringify(exp)),
  };
  entry.updated_at = nowIso();
  writeJsonAtomic(path.join(stagingDir(root), `${entry.staging_id}.json`), entry);
  return { ok: true, entry, pomelli_file: file };
}
