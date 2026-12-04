# Phase 1 and 2 acceptance criteria

## Phase 1 — scope and feasibility

- [x] Target user, product goal, v1 workflow, user stories, success measures, and out-of-scope items are recorded.
- [x] Data sources are classified as manual/CSV, synthetic, or unverified; LinkedIn access is not claimed.
- [x] LinkedIn profile access and messaging are human-assisted only; no scraping or send action exists.
- [x] Duplicate keys are specified: normalized LinkedIn profile slug; normalized company domain + case-insensitive founder name.
- [x] Privacy, local storage, retention limits, activity logging, and the need for a compliance owner are documented.
- [x] Repository structure and working conventions are documented.

## Phase 2 — thin end-to-end prototype

- [x] Add a founder manually and import a CSV with optional source evidence.
- [x] Detect duplicates using both agreed identity rules; report skipped rows without silently merging them.
- [x] Store sourced evidence next to the founder and generate an analysis/draft only from saved evidence.
- [x] Display evidence, source labels/links, and an explicit analysis caveat.
- [x] Let the user edit the draft; save-and-approve includes the latest edit and records who/what happened as a local human action.
- [x] Require evidence before approval; edits after approval reset approval.
- [x] Provide a clipboard action, LinkedIn profile deep-link, and activity log.
- [x] Allow a human to record “sent manually” or “skipped” only after approval; the app never sends.
- [x] Provide a minimal JSON API and automated tests for key behavior.
- [x] Provide a runnable setup and demonstration checklist.

## Verification record

Run `python -m unittest discover -s tests -v` from the project folder. The tests cover manual intake, both duplicate rules, CSV import and duplicate skipping, evidence-grounded analysis, human approval with unsaved edits, clipboard/profile activity, and the JSON API. The demo database is not used by the tests.
