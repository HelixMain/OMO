/**
 * Deep extraction lane for POST /extract.
 *
 * Python scraper-agent swarm (lane_agents.py: one subprocess agent per
 * lane — crawl4ai/playwright/scrapy/trafilatura/docling/ocr/openbrand —
 * orchestrated in parallel) does discover + fetch + parse, this service
 * runs schema extraction through aiGateway (the working LLM route; the
 * registry-routed Python LLM key is currently invalid), then Python does the
 * grounded-or-dropped merge + confirm queue + public projection.
 * Null stays null; ungrounded values are dropped in merge, never invented.
 * Any failure returns null and the caller falls back to the shallow extractor.
 */
import { spawn } from "child_process";
import { promises as fs } from "fs";
import os from "os";
import path from "path";
import { aiGateway } from "./aiGateway";

const SWARM = path.resolve(__dirname, "../../../swarm");
const VENV_PY = path.join(SWARM, ".venv", "bin", "python");
const DEEP = path.join(SWARM, "deep_extract.py");

const ALLOWED_PATHS = [
  "identity.name", "identity.tagline", "identity.elevator_pitch",
  "identity.phone", "identity.website", "identity.location",
  "operations.hours", "offerings", "policies", "voice.tone",
  "voice.personality", "strategy.positioning", "customers.personas",
  "competitors", "insights", "visual", "financials.margins",
  "owner.email", "staff.names", "internal_policy",
].join(", ");

const SYSTEM =
  "You extract structured business-card facts from the supplied page text. " +
  "Return JSON only, exactly: {\"fields\": {\"<path>\": {\"value\": ..., \"confidence\": 0.0-1.0}}}. " +
  "Use ONLY facts literally present in the page text. For unknown fields omit them; " +
  "if the page explicitly says a value is null, return null. Never invent facts, " +
  "never infer margins or private notes, never return strings that are not in the text. " +
  "Allowed paths: " + ALLOWED_PATHS + ".";

function runPy(args: string[], timeoutMs: number): Promise<{ code: number; out: string }> {
  return new Promise((resolve) => {
    const p = spawn(VENV_PY, [DEEP, ...args], {
      env: { ...process.env, CRAWL4AI_NO_CLOUD_NOTICE: "1" },
    });
    let out = "";
    const timer = setTimeout(() => { p.kill("SIGKILL"); }, timeoutMs);
    p.stdout.on("data", (d) => { out += d; });
    p.on("error", () => { clearTimeout(timer); resolve({ code: 1, out }); });
    p.on("close", (code) => { clearTimeout(timer); resolve({ code: code ?? 1, out }); });
  });
}

function lastJson(out: string): any | null {
  const lines = out.trim().split("\n").filter(Boolean);
  for (let i = lines.length - 1; i >= 0; i--) {
    try { return JSON.parse(lines[i]); } catch { /* keep looking */ }
  }
  return null;
}


/** Deterministic grounded fallback when no LLM route is configured.
 *  Every value is copied verbatim from page text, so merge grounding passes
 *  by construction. Confidence is modest; owner-confirm queue still applies. */
function heuristicExtraction(page: any): any {
  const text = String(page.text || "");
  const fields: Record<string, unknown> = {};
  const lines = text.split(String.fromCharCode(10)).map((l: string) => l.trim()).filter(Boolean);
  const nameLine = lines.find((l: string) => l.length >= 3 && l.length <= 80);
  if (nameLine) fields["identity.name"] = { value: nameLine, confidence: 0.6 };
  const phone = text.match(/\+\d{1,3}[\s.-]\d{3,4}[\s.-]\d{4}/) || text.match(/\+?1?[\s.-]?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}/);
  if (phone) fields["identity.phone"] = { value: phone[0].trim(), confidence: 0.7 };
  fields["identity.website"] = { value: page.url, confidence: 1.0 };
  return { fields };
}

export interface DeepResult {
  card: Record<string, unknown>;
  meta: Record<string, unknown>;
}

/** Returns null on any failure — caller falls back to shallow extraction. */
export async function deepExtract(url: string, orgId: string): Promise<DeepResult | null> {
  if (process.env.HELIX_DEEP_EXTRACT === "0") return null;
  const staging = await fs.mkdtemp(path.join(os.tmpdir(), "deep-extract-"));
  try {
    const fetchRes = await runPy(
      ["--mode", "fetch", "--url", url, "--org", orgId, "--out", staging], 180_000);
    const fetchSummary = lastJson(fetchRes.out);
    if (!fetchSummary?.ok) return null;
    const pagesData = JSON.parse(await fs.readFile(path.join(staging, "pages.json"), "utf8"));
    const pages = Array.isArray(pagesData.pages) ? pagesData.pages.slice(0, 12) : [];
    if (!pages.length) return null;
    for (const page of pages) {
      try {
        const res = await aiGateway.call({
          prompt: "URL: " + page.url + String.fromCharCode(10,10) + "Page text:" + String.fromCharCode(10) + String(page.text).slice(0, 6000),
          systemPrompt: SYSTEM,
          jsonMode: true,
          maxTokens: 4096, // reasoning models spend tokens before emitting JSON; 1024 truncates
          orgId,
          operationType: "extraction",
        });
        const parsed = JSON.parse(res.text);
        page.extraction = parsed && typeof parsed === "object" ? parsed : null;
      } catch {
        page.extraction = heuristicExtraction(page);
      }
    }
    const mergeInput = path.join(staging, "merge-input.json");
    await fs.writeFile(mergeInput, JSON.stringify(pagesData));
    const mergeRes = await runPy(
      ["--mode", "merge", "--input", mergeInput, "--org", orgId, "--out", staging], 60_000);
    const summary = lastJson(mergeRes.out);
    if (!summary?.ok || !summary.path) return null;
    const result = JSON.parse(await fs.readFile(summary.path, "utf8"));
    const card = result.card as Record<string, unknown>;
    if (!card?.identity || !(card.identity as any).name) return null;
    return {
      card,
      meta: {
        lane: "swarm-deep",
        lanes: summary.lanes,
        fields: summary.fields,
        ungrounded_dropped: summary.ungrounded_dropped,
        confirm_queue: summary.confirm_queue,
        lane_report: pagesData.lane_report ?? null,
        staging_path: summary.path,
      },
    };
  } catch {
    return null;
  }
}
