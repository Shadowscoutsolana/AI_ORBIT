# Local JSON API

These endpoints support a thin prototype integration. They are unauthenticated and intended only while the app is bound to loopback. Do not expose them to a network.

## `GET /api/founders`

Returns an array of prospect summaries with `id`, `full_name`, `title`, `company_name`, `company_domain`, `linkedin_url`, and `workflow_state`.

## `POST /api/founders`

Accepts JSON. Required: `full_name`, `company_name`, and `company_domain`. Optional: `title`, `linkedin_url`, `notes`, `evidence_claim`, `evidence_source`, `evidence_url`.

Returns `201` and `{ "id": ..., "duplicate": null }` on create, `409` with a duplicate match on duplicate, or `400` with an `error` for invalid data.

## `GET /api/founders/<id>`

Returns the founder record, parsed analysis when present, saved evidence, and workflow state. Returns `404` when missing.

## `POST /api/founders/<id>/analyze`

Generates analysis and a draft from saved evidence; it resets a previous approval. Returns the analysis object, or `400` if no evidence is available.

Analysis fields are `observations` (statement + source + URL), `possible_outreach_angle`, and `caveat`. The API does not call an external AI or data service.
