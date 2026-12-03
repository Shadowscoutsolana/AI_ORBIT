# API & Data Contracts v0.1 — owner: M2, sign-off: M3, M4, M5

Source of truth in code: `backend/app/schemas/` (Pydantic) mirrored in `frontend/src/types/contracts.ts`.
Changes must be versioned and announced before dependent modules update.

| Entity | Fields |
|---|---|
| Founder | id, name, role, linkedin_url, company_id, location, source, source_reference, dedupe_key, review_status, tags, notes, timestamps |
| Company | id, name, canonical_domain, website, sector, stage, location, source, verified_facts[], timestamps |
| ProspectAnalysis | founder_id, summary, relevance_rationale, talking_points[{text, evidence_snippet, source_ref}], confidence, model_prompt_version |
| MessageDraft | founder_id, campaign_id, body, variant, rationale, grounding_check_status, approval_status, reviewer, prompt_version, timestamps |
| Campaign | id, name, audience_rules, status, sequence, limits, co_founder_guard_policy, approval_state, owner |
| Activity | founder_id, campaign_id, event_type, timestamp, channel, dispatch_mode, send_status, message_reference, opt_out_state |

## Endpoints (v1)
```
POST   /api/v1/auth/login
GET    /api/v1/founders?q=&tag=&status=        POST /api/v1/founders      GET/PATCH /api/v1/founders/{id}
POST   /api/v1/founders/import  (CSV)
GET    /api/v1/companies                        POST /api/v1/companies
POST   /api/v1/founders/{id}/analysis           GET  /api/v1/founders/{id}/analysis
POST   /api/v1/founders/{id}/drafts             POST /api/v1/drafts/{id}/approve
GET    /api/v1/campaigns                        POST /api/v1/campaigns     POST /api/v1/campaigns/{id}/transition
GET    /api/v1/dispatch/queue                   POST /api/v1/dispatch/{draft_id}/confirm  (Idempotency-Key header)
GET    /api/v1/activities?founder_id=
POST   /api/v1/suppression                      (opt-out)
GET    /api/v1/dashboard/metrics
```
