# Phase 1 — Scope and feasibility

## Product definition

**Product:** Founder Desk, a local prospecting workspace that helps a founder or small business-development team organize a short list of founder prospects, keep source evidence next to each prospect, and prepare outreach for human review.

**Primary user:** A project lead or researcher who has permission to use the prospect information and personally reviews any message before dispatch.

**V1 workflow:** Enter a prospect manually or import a CSV → check for duplicates → save evidence snippets and source names/links → generate a transparent analysis and editable message draft → edit and approve the draft → copy the text and open a saved profile link → record a human-entered outcome.

## Goals and measures

- Demonstrate one complete prospect-to-review workflow with a small, approved dataset.
- Keep every generated outreach angle traceable to a source snippet entered by the user.
- Prevent duplicate founder records for the same normalized LinkedIn profile slug or company-domain/name pair.
- Make review state and user actions visible in an activity trail.
- Success for this prototype: all acceptance criteria in `ACCEPTANCE_CRITERIA.md` pass; a user can complete the checklist without a developer; no message is sent by the app.

## User stories

- As a researcher, I can add a founder manually or import prospect rows from CSV.
- As a researcher, I see a duplicate warning instead of creating a second record for a matching profile slug or company domain and founder name.
- As a reviewer, I can inspect each evidence statement and its source beside the analysis.
- As a reviewer, I can edit a generated draft, approve it, copy it, open the saved profile link, and record a manual outcome.
- As a project lead, I can inspect the activity history and explain where the draft came from.

## Success measures and out of scope

**Qualitative:** Users can explain the evidence behind a draft, identify any placeholder they still need to personalize, and distinguish approval from sending.

**Operational:** Local setup takes only Python and one Flask dependency; sample demo works without third-party API keys; CSV imports and duplicate checks are reproducible; actions persist in SQLite.

**Out of scope:** LinkedIn search or scraping; automatic profile enrichment; automated connection requests or messages; external AI calls; multi-user accounts, permissions, team collaboration, production hosting, CRM integrations, and email outreach.

## Source and permission decision log

| Source or capability | V1 classification | Decision |
| --- | --- | --- |
| User-entered notes and source excerpts | Manual / user supplied | Accepted only when the user has permission to use the information; retain the source label and optional URL. |
| CSV records supplied by the user | Manual / CSV | Accepted for small approved samples. The upload is processed in memory and is not stored as an upload. |
| Fictional demo records | Synthetic | Included to make first launch demonstrable; never contact or treat them as real people. |
| LinkedIn profile URL | Manual link only | Stored as a deep-link provided by the user. The app does not fetch the page or infer any profile data. |
| LinkedIn API or partner access | Unverified / not connected | No API credentials or approved integration were supplied. No API use is implemented or claimed. |
| Web search, scraping, enrichment vendors | Unverified / out of scope | Not used by the prototype. Any future source requires separate permission, licensing, and policy review. |
| Messaging or dispatch | Human action only | The app has no send function. A user can record that they sent a message manually after doing so in their own account. |

## Entity resolution and outreach collision rules

1. Normalize the LinkedIn member profile slug to lowercase and compare the `/in/<slug>/` segment. A matching slug is a duplicate even if the entered name differs.
2. Normalize company domains to lowercase and remove a leading `www.`. Then compare the normalized domain and founder name case-insensitively.
3. A company may have multiple founders; same company domain alone is not a duplicate. The team must review whether contacting another founder at the same company would create overlapping outreach.
4. Duplicate rows are skipped and the UI reports which rule matched. No records are silently merged.

## Privacy, security, and retention decisions

- Store data in a local SQLite file under `instance/`; bind the development server to `127.0.0.1`.
- Collect only contact and company details needed for the workflow plus user-supplied evidence, notes, and activity events.
- Do not scrape, enrich, or send. Display a caveat that analysis reflects user-entered snippets and is not independent verification.
- CSV uploads are processed in memory. The activity log records user actions, not message contents.
- No login, role-based access, automatic expiration, backup, or deletion workflow is included. The local file owner controls access and can remove the database to reset it.
- A named compliance reviewer and any applicable legal/privacy review must be assigned before a real-data rollout. This prototype does not constitute that review.

## Repository and working conventions

- Python 3.10+, Flask, SQLite; keep the prototype self-contained and dependency-light.
- Keep HTML templates, static assets, docs, data samples, and tests in their own folders.
- Use parameterized SQL, normalize identity keys in one place, and keep generated behavior deterministic.
- Make scope and acceptance changes in reviewable commits; use a feature branch and peer review before merging in a team repository.
- Do not add external services, credentials, or real prospect data to the repository.

## Phase 1 exit decision

The Phase 1 scope is accepted for a local demonstration. Any change involving a new data source, LinkedIn API access, external AI, or automatic dispatch requires a separate product and permission decision before implementation.
