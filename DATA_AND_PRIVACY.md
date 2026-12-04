# Data, permissions, and privacy notes

## Data the prototype stores

The SQLite database contains founder name, role/title, company name and domain, an optional LinkedIn profile URL, user notes, evidence claims with source label and optional URL, the generated analysis/draft, workflow state, approval time, and activity events. It does not store a copy of uploaded CSV files.

## User responsibilities

- Use only prospect information and source material you are allowed to use.
- Record where each factual statement came from. Keep claims short and specific; distinguish facts from your own fit hypothesis.
- Review the source and the generated draft yourself. Replace the bracketed reason before approval.
- Respect opt-outs and any applicable contact, privacy, and retention requirements for your project.
- Do not use the fictional demo people or companies as real prospects.

## Processing and boundaries

- The app performs no network lookup, LinkedIn scraping, automatic enrichment, AI service call, connection request, or message delivery.
- The saved LinkedIn URL is only a link that a user can open. It is not used to fetch profile details.
- The analysis is a deterministic display of user-provided evidence. It does not independently verify claims or assess a person's suitability.
- Approval confirms a human reviewed the current draft; it does not send a message. If a user edits a draft after approval, approval is cleared and must be repeated.
- The activity log records intake, evidence, analysis, edits, approval, clipboard copy, profile open, and manually entered outcome.

## Local storage and retention

The demo server listens on loopback (`127.0.0.1`) and SQLite data is stored in `instance/prospects.sqlite3`. There is no login, encryption-at-rest feature, automatic expiry, backup, or deletion screen. Keep the folder on a device with appropriate access controls. Stop the app and delete the database file to remove its current records; the next launch seeds fictional samples again unless `FOUNDER_APP_SEED_DEMO=0` is set.

Before sharing data with a team or placing the app on a network, add authentication and authorization, CSRF protection, secure secret management, a reviewed retention/deletion process, backup controls, and an organizational security and privacy review. This document describes prototype behavior, not legal advice or a compliance certification.
