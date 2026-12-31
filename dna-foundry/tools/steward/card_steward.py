#!/usr/bin/env python3
"""Card Steward — conflict proof / owner-confirmation core for NostLink CARDs.

Home justification: this lives in dna-extractor/ because that is where the
claims.json schema, owner_confirm.py (version+hash-chain minting),
jev_decision.py (mock scoring), diff_report.content_hash and the extractor's
conflict/null rules already live. card-protocol/ is the open protocol spec
(its README: "Company builders consume this repo and build on top"), so the
company steward is a consumer implementation, not protocol. No new app.

What was missing before this module: dna_extractor.fuse() detects conflicts
at scrape time, owner_confirm.apply_answers() applies owner answers, and
jev_decision suggests — but nothing stewarded a NEW claim arriving against
an EXISTING (possibly owner-confirmed) card. That is this module.

CARD rules enforced here (not just documented):
- draft = untrusted: applying a non-owner claim never promotes card status;
  adding an unconfirmed claim to a confirmed card downgrades it to
  partially-confirmed.
- null stays null: an empty claim changes nothing; an inferred price claim
  against a null price is HELD (owner question), never applied. Only an
  owner-sourced claim may fill a null price.
- inferred never overwrites owner-confirmed (nor silently contradicts any
  active exact/singleton value): differing value -> HOLD, card version and
  record_hash unchanged, structured owner question opened.
- contradictions open owner questions: steward_questions[] records with
  existing vs incoming values; owner_questions[] strings kept in sync for
  existing consumers.
- mutations bump version + hash chain: every applied change mints
  version+1, previous_hash = prior record_hash, record_hash recomputed
  over active claims + previous_hash (owner_confirm.record_hash, the
  existing v2+ chain formula in CARD-PROTOCOL.md §1), content_hash via
  diff_report.content_hash. verify_doc_chain() recomputes every link.
- Jev is optional, mock-labelled, suggestion-only: a score is attached to
  the decision/question and can never change the outcome (jev_decision.guard
  already blocks owner-confirmed/exact-field auto-action).

The steward queue (steward_questions / steward_held / steward_log) lives
outside the acting-layer hash on purpose: opening a question must not
change the card an agent quotes. Only an owner resolution or an applied
non-conflicting claim mints a new version.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
from datetime import datetime, timezone

import owner_confirm as oc
from diff_report import content_hash

CRITICAL = oc.CRITICAL
# Stricter than dna_extractor.SINGLETON: the extractor fuses a scrape (many
# phones can be true, owner picks primary); the steward guards a living
# card, so a differing exact value is a contradiction for the owner.
STEWARD_SINGLETON = {
    "identity.name", "identity.phone", "identity.email", "identity.address",
    "identity.hours", "offers.price_range", "offers.price",
    "visual.theme_color", "visual.logo", "doors.booking", "doors.ordering",
    "policies.allergen",
}
PRICE_FIELDS = {"offers.price", "offers.items.price", "price"}
ACTIVE = ("draft", "inferred", "owner-confirmed")


def _now():
    return datetime.now(timezone.utc).isoformat()


def _norm(field, value):
    if field == "identity.phone":
        digits = re.sub(r"\D", "", str(value))
        return digits[-10:] if len(digits) >= 10 else digits
    if isinstance(value, str):
        return re.sub(r"\s+", " ", value).strip().lower().rstrip(".")
    return json.dumps(value, sort_keys=True, default=str).lower()


def normalize_doc(doc):
    """Deep-copy a claims doc (live demo shape or owner_confirm shape) and
    fill steward defaults. Live demo claims.json has no version/status —
    it is a v1 draft. Never mutates the caller's doc."""
    d = copy.deepcopy(doc)
    d.setdefault("claims", [])
    d.setdefault("nulls", [])
    d.setdefault("conflicts", [])
    d.setdefault("owner_questions", [])
    d.setdefault("version", 1)
    d.setdefault("status", "draft")
    d.setdefault("previous_hash", None)
    d.setdefault("previous_version", None)
    d.setdefault("confirmed_null", [])
    d.setdefault("steward_questions", [])
    d.setdefault("steward_held", [])
    d.setdefault("steward_log", [])
    if not d.get("record_hash"):
        d["record_hash"] = "sha256:" + oc.record_hash(active_claims(d), None)
    if not d.get("content_hash"):
        d["content_hash"] = content_hash(active_claims(d))
    return d


def active_claims(doc):
    return [c for c in doc.get("claims", []) if c.get("status") in ACTIVE]


def _active_for(doc, field):
    return [c for c in active_claims(doc) if c.get("field") == field]


def _is_owner(claim):
    return (claim.get("source_kind") == "owner"
            or claim.get("status") == "owner-confirmed")


def _is_inferred(claim):
    return (claim.get("source_kind") == "inferred"
            or claim.get("status") == "inferred")


def _recompute_status(doc):
    """owner-confirmed only when: no critical nulls (unconfirmed), no open
    steward questions, and every critical field present is owner-confirmed
    or owner-confirmed-null. Anything else with any owner confirmation is
    partially-confirmed; otherwise draft. Draft stays untrusted."""
    open_q = [q for q in doc["steward_questions"] if q["status"] == "open"]
    crit_nulls = [f for f in CRITICAL
                   if not _active_for(doc, f) and f not in doc["confirmed_null"]]
    doc["nulls"] = crit_nulls
    any_owner = any(c.get("status") == "owner-confirmed"
                    for c in active_claims(doc)) or bool(doc["confirmed_null"])
    crit_unconfirmed = [f for f in CRITICAL
                        if _active_for(doc, f) and not any(
                            c.get("status") == "owner-confirmed"
                            for c in _active_for(doc, f))]
    if not crit_nulls and not open_q and not crit_unconfirmed and any_owner:
        doc["status"] = "owner-confirmed"
    elif any_owner:
        doc["status"] = "partially-confirmed"
    else:
        doc["status"] = "draft"
    return doc["status"]


def _mint(doc, action, detail):
    """Mutation -> version+1, previous_hash links prior record_hash,
    record_hash/content_hash recomputed. Returns the history entry."""
    prev_hash, prev_version = doc["record_hash"], int(doc["version"])
    doc["previous_hash"], doc["previous_version"] = prev_hash, prev_version
    doc["version"] = prev_version + 1
    doc["record_hash"] = "sha256:" + oc.record_hash(
        active_claims(doc), prev_hash)
    doc["content_hash"] = content_hash(active_claims(doc))
    _recompute_status(doc)
    entry = {"action": action, "detail": detail, "at": _now(),
             "version": doc["version"], "previous_version": prev_version,
             "previous_hash": prev_hash, "record_hash": doc["record_hash"],
             "status": doc["status"]}
    doc["steward_log"].append(entry)
    return entry


def _open_question(doc, kind, field, existing, incoming, jev=None):
    qid = "q-" + hashlib.sha256(json.dumps(
        {"field": field, "incoming": incoming.get("value"),
         "n": len(doc["steward_questions"])},
        sort_keys=True, default=str).encode()).hexdigest()[:12]
    q = {"id": qid, "kind": kind, "field": field, "status": "open",
         "opened_at": _now(),
         "existing": [{"value": c.get("value"), "status": c.get("status"),
                       "source_kind": c.get("source_kind")} for c in existing],
         "incoming": {k: incoming.get(k) for k in
                      ("value", "status", "source_kind", "evidence",
                       "confidence", "source_url")},
         "question": (f"{field}: existing "
                      f"{[c.get('value') for c in existing]!r} vs incoming "
                      f"{incoming.get('value')!r} — owner picks; "
                      f"held, not applied.")}
    if jev is not None:
        q["jev_mock_suggestion"] = jev  # labelled, suggestion-only
    doc["steward_questions"].append(q)
    doc["owner_questions"].append(q["question"])
    doc["steward_held"].append({**copy.deepcopy(incoming),
                                "held_for_question": qid,
                                "held_status": "held-pending-owner"})
    doc["steward_log"].append({"action": "hold", "kind": kind,
                               "field": field, "question_id": qid,
                               "at": _now(), "version": doc["version"],
                               "record_hash": doc["record_hash"]})
    return q


def _jev_note(adapter, field, existing, incoming):
    """Optional Jev mock scoring. Labelled; never changes the outcome."""
    if adapter is None:
        return None
    import jev_decision as jd
    claims = existing + [incoming]
    r = jd.adjudicate_conflict(adapter, field, claims)
    return {"mock": getattr(adapter, "model", "") == "mock-jev",
            "model": getattr(adapter, "model", jd.MODEL),
            "action": r.action, "reason": r.reason,
            "confidence": r.confidence, "suggestions_only": True}


def ingest_claim(doc, claim, jev_adapter=None):
    """Steward one incoming claim against an existing card copy.
    Returns (new_doc, decision). Input doc is never mutated."""
    d = normalize_doc(doc)
    incoming = copy.deepcopy(claim)
    field, value = incoming.get("field"), incoming.get("value")
    base = {"field": field, "version_before": d["version"],
            "record_hash_before": d["record_hash"]}

    if not field or value in (None, "", [], {}):
        return d, {**base, "outcome": "rejected_null",
                   "reason": "empty/null claim invents nothing; null stays null",
                   "version_after": d["version"],
                   "record_hash_after": d["record_hash"]}

    existing = _active_for(d, field)
    jev = _jev_note(jev_adapter, field, existing, incoming)

    # Null price stays null against inference — only owner may fill it.
    if field in PRICE_FIELDS and not existing and not _is_owner(incoming):
        q = _open_question(d, "null_price", field, existing, incoming, jev)
        return d, {**base, "outcome": "held_null_price",
                   "reason": "null price stays null; inferred/non-owner "
                             "price held for owner, not applied",
                   "question_id": q["id"], "version_after": d["version"],
                   "record_hash_after": d["record_hash"], "jev": jev}

    same = [c for c in existing if _norm(field, c.get("value")) == _norm(field, value)]
    if same:
        d["steward_log"].append({"action": "corroborated", "field": field,
                                 "at": _now(), "version": d["version"]})
        return d, {**base, "outcome": "corroborated",
                   "reason": "same normalized value already active; no duplicate",
                   "version_after": d["version"],
                   "record_hash_after": d["record_hash"], "jev": jev}

    differing = [c for c in existing
                 if _norm(field, c.get("value")) != _norm(field, value)]
    if differing and field in STEWARD_SINGLETON and not _is_owner(incoming):
        owner_held = any(c.get("status") == "owner-confirmed" for c in differing)
        kind = "conflicts_owner_confirmed" if owner_held else "conflict"
        q = _open_question(d, kind, field, differing, incoming, jev)
        return d, {**base, "outcome": "held_conflict",
                   "reason": ("inferred/non-owner claim cannot overwrite "
                              "owner-confirmed value" if owner_held else
                              "contradiction with active value; "
                              "never auto-resolved"),
                   "question_id": q["id"], "version_after": d["version"],
                   "record_hash_after": d["record_hash"], "jev": jev}

    # Non-conflicting: apply to draft only (owner source -> owner-confirmed).
    if _is_owner(incoming):
        incoming["status"] = "owner-confirmed"
        incoming.setdefault("source_kind", "owner")
        incoming["source_rank"] = oc.OWNER_RANK
        incoming["confidence"] = 1.0
        for c in differing:  # owner value supersedes, history kept
            c["status"] = "superseded"
    else:
        incoming["status"] = "inferred" if _is_inferred(incoming) else "draft"
        incoming.setdefault("source_kind",
                            "inferred" if _is_inferred(incoming) else "visible")
        incoming.setdefault("source_rank", 5 if _is_inferred(incoming) else 30)
    incoming.setdefault("fetched_at", _now())
    incoming.setdefault("extractor", "card-steward")
    d["claims"].append(incoming)
    entry = _mint(d, "apply_claim",
                  f"{field} applied as {incoming['status']}")
    return d, {**base, "outcome": "applied", "applied_status": incoming["status"],
               "reason": "non-conflicting; applied without promoting card "
                         "beyond its confirmed state",
               "version_after": d["version"],
               "record_hash_after": d["record_hash"],
               "previous_hash": entry["previous_hash"], "jev": jev}


def resolve_question(doc, question_id, resolution):
    """Simulated/real owner resolution of a held question.
    resolution: {"choice": "accept_incoming"|"keep_existing"|"owner_value",
                 "value": ... (owner_value only), "actor": "owner"}.
    Mints a new version either way; held claim is never silently dropped."""
    d = normalize_doc(doc)
    q = next((x for x in d["steward_questions"] if x["id"] == question_id), None)
    if q is None or q["status"] != "open":
        raise ValueError(f"no open steward question {question_id!r}")
    held = next((h for h in d["steward_held"]
                 if h.get("held_for_question") == question_id), None)
    if held is None:
        raise ValueError(f"held claim missing for {question_id!r}")
    choice = resolution.get("choice")
    field = q["field"]
    base = {"question_id": question_id, "field": field, "choice": choice,
            "version_before": d["version"],
            "record_hash_before": d["record_hash"]}

    if choice == "keep_existing":
        rejected = {k: v for k, v in held.items()
                    if k not in ("held_for_question", "held_status")}
        rejected["status"] = "rejected"
        d["claims"].append(rejected)
    elif choice in ("accept_incoming", "owner_value"):
        value = held.get("value") if choice == "accept_incoming" \
            else resolution.get("value")
        if value in (None, "", [], {}):
            raise ValueError("owner_value resolution needs a non-empty value")
        for c in _active_for(d, field):
            c["status"] = "superseded"  # history kept, never deleted
        d["claims"].append({
            "field": field, "value": value, "source_url": "owner-resolution",
            "fetched_at": _now(), "extractor": "card-steward",
            "extractor_version": "0.1.0",
            "evidence": f"owner resolution of {question_id} ({choice}); "
                        f"held evidence: {held.get('evidence', '')}",
            "confidence": 1.0, "status": "owner-confirmed",
            "source_kind": "owner", "source_rank": oc.OWNER_RANK,
            "sources": ["owner-resolution"]})
    else:
        raise ValueError(f"unknown resolution choice {choice!r}")

    d["steward_held"] = [h for h in d["steward_held"]
                         if h.get("held_for_question") != question_id]
    q["status"] = "resolved"
    q["resolution"] = {"choice": choice, "actor": resolution.get("actor", "owner"),
                       "resolved_at": _now()}
    d["owner_questions"] = [s for s in d["owner_questions"]
                            if s != q["question"]]
    entry = _mint(d, "resolve_question", f"{field} via {choice}")
    return d, {**base, "outcome": "resolved",
               "version_after": d["version"],
               "record_hash_after": d["record_hash"],
               "previous_hash": entry["previous_hash"],
               "status_after": d["status"]}


def confirm_card(doc, fields=None, confirm_nulls=None, actor="owner"):
    """Owner-confirmation / liaison flow core (task c): owner confirms the
    draft (all active claims, or only `fields`) and optionally confirms
    critical nulls as genuinely null. Refuses while steward questions are
    open — a conflict must be resolved, not confirmed over. Status becomes
    owner-confirmed only if no critical nulls remain unconfirmed; else
    partially-confirmed (honest, per CARD-PROTOCOL L2). Mints version+hash."""
    d = normalize_doc(doc)
    open_q = [q for q in d["steward_questions"] if q["status"] == "open"]
    if open_q:
        raise ValueError(
            f"cannot confirm card with {len(open_q)} open steward "
            f"question(s): {[q['id'] for q in open_q]}")
    promoted = 0
    for c in active_claims(d):
        if fields is None or c.get("field") in fields:
            if c.get("status") != "owner-confirmed":
                c["status"] = "owner-confirmed"
                c["confidence"] = 1.0
                promoted += 1
    for f in (confirm_nulls or []):
        if f not in d["confirmed_null"]:
            d["confirmed_null"].append(f)
    base = {"version_before": d["version"],
            "record_hash_before": d["record_hash"]}
    entry = _mint(d, "confirm_card",
                  f"actor={actor} promoted={promoted} "
                  f"confirm_nulls={list(confirm_nulls or [])}")
    return d, {**base, "outcome": "confirmed", "promoted_claims": promoted,
               "confirmed_null": list(d["confirmed_null"]),
               "nulls_remaining": list(d["nulls"]),
               "version_after": d["version"],
               "record_hash_after": d["record_hash"],
               "previous_hash": entry["previous_hash"],
               "status_after": d["status"]}


def verify_doc_chain(docs):
    """Recompute every link: each doc's record_hash must equal
    sha256(owner_confirm.record_hash(active, previous_hash)) — except a
    genesis doc whose hash predates the steward (extractor v1: hash over
    all claims, no previous_hash), which is checked for linkage only —
    and each previous_hash must equal the prior doc's record_hash,
    versions strictly +1. Returns (ok, errors)."""
    errors = []
    docs = [normalize_doc(d) for d in docs]
    for i, d in enumerate(docs):
        if i and d["previous_hash"] != docs[i - 1]["record_hash"]:
            errors.append(f"doc[{i}] previous_hash != doc[{i-1}] record_hash")
        if i and int(d["version"]) != int(docs[i - 1]["version"]) + 1:
            errors.append(f"doc[{i}] version not prior+1")
        if d.get("previous_hash") is not None:
            expect = "sha256:" + oc.record_hash(active_claims(d),
                                                d["previous_hash"])
            if expect != d["record_hash"]:
                errors.append(f"doc[{i}] record_hash recomputation mismatch")
        if d.get("content_hash") != content_hash(active_claims(d)):
            # genesis extractor content_hash covers ALL claims incl. history;
            # only enforce once the steward has minted (previous_hash set)
            if d.get("previous_hash") is not None:
                errors.append(f"doc[{i}] content_hash mismatch")
    return (not errors), errors
