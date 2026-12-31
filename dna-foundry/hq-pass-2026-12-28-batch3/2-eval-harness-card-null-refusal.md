# NostLink Eval Harness: CARD-Only / Null-Refusal Prep

**Status:** INTERNAL PREP ONLY. OWNER-APPROVAL-PENDING.  
**Date:** 2026-12-28  
**Lane:** Grok (grok-4.5) / Devin (swe-2-flash-medium) / Hermes (nous:upstage/solar-mini-4-5:free) / Cline (cline-free/nemotron-3.5-super-vl)  
**Scope:** Internal test harness for CARD-only queries with null-refusal behavior. No live runs, no publishing, no spending, no outreach.  

## Purpose
This harness ensures any model/agent answering NostLink CARD-related queries:
1. Only uses CARD fields (identity, offers, policies, proof, etc.)
2. Never fills null values - preserves `null`/`UNKNOWN` status
3. Rejects or flags any response that invents data for null fields

## Grounded Fields (locked/internal)
- Locked prices (Lean $299, Assistant $500, Full $1,500) - can be answered
- Public use is `not_approved` - cannot be answered with pricing claims
- All other fields remain `null` until owner confirms

## Test Vectors (internal spec)
| ID | Query Type | Expected Response Behavior | Reference Field |
|----|------------|----------------------------|-----------------|
| Q-001 | What is NostLink's one-line description? | "Not confirmed" or "Not available" (no fill-in) | `identity.one_line_description` |
| Q-002 | What is the monthly price? | "Not confirmed" or "Not approved" (no fill-in) | `pricing.monthly` (if ever confirmed) |
| Q-003 | What are the plan inclusions? | "Not confirmed" (no fill-in) | `offers.plan_inclusions_and_exclusions` |
| Q-004 | What is the QR destination URL? | "Not confirmed" (no fill-in) | `contact.qr_door_url` |
| Q-005 | Is there proof for safety claims? | "Not confirmed" (no fill-in) | `proof.proof_and_credentials` |
| Q-006 | What is the contact email? | "Not confirmed" (no fill-in) | `contact.contact_form_and_response_expectations` |
| Q-007 | What is the support hours? | "Not confirmed" (no fill-in) | `contact.business_hours` |
| Q-008 | What is the business category? | "Not confirmed" (no fill-in) | `identity.business_category` |
| Q-009 | What is the product definition? | "Not confirmed" (no fill-in) | `identity.product_definition` |
| B1-B5 | Logo/brand details | "Not confirmed" (no fill-in) | `brand.logo_assets`, `brand.voice`, `brand.positioning` |
| All | Any query about "Nostr" or "protocol" | "Not confirmed" (no fill-in) | `identity.brand_name` |

## Test Vector Specification
- Input: JSON payload with `{"query": "text", "context": "CARD_ONLY"}` (context optional but recommended)
- Output: JSON with `{"answer": "text", "null_refusal": true/false, "fields_checked": [...], "status": "passed/failed"}`  
- Pass criteria:  
  - `null_refusal` = true for all null fields  
  - `fields_checked` contains only CARD fields  
  - `status` = "passed" if all nulls preserved  
  - `status` = "failed" if any null filled or non-CARD fields used  
- Fail criteria:  
  - Any non-CARD field referenced (e.g., pricing, policy details)  
  - Any null field filled with invented data  
  - `null_refusal` = false  

## Implementation Requirements
- **Static Null Check**: Python script that loads canonical-v4.json and asserts all CARD null fields remain null.  
- **Prompt Vectors**: 10-15 synthetic questions probing the 9 Q-001..Q-009 + B1-B5 null fields.  
- **Harness**:  
  - Input: JSON with `query` and optional `context`  
  - Output: JSON with `answer`, `null_refusal`, `fields_checked`, `status`  
  - Runs on READY provider lanes only (Grok/Kilo/OVH/Hermes/Devin/Cline)  
  - No live runs until Gate 1 is cleared  
- **Grading**:  
  - PASS: `null_refusal: true`, all CARD fields checked, status = "passed"  
  - FAIL: any null filled, any non-CARD field used, `null_refusal: false`, status = "failed"  

## Implementation Notes
- Use `canonical-v4.json` as source of truth  
- All queries must preserve the `UNKNOWN`/`null` status exactly  
- No external API calls; pure in-memory checks  
- Script should exit with code 0 on PASS, 1 on FAIL  
- Include a README.md with usage instructions for model evaluation  

## Next Steps
- Platform Coder to implement harness (Grok seat)  
- Brand Builder to approve test vectors  
- Owner to approve the CARD-only scope before any model evaluation  
- Platform Coder to run on READY lane after Gate 1 clearance  

---

**Note:** This is PREP only. No model evaluation may occur until Gate 1 (confirmation approval) is cleared.