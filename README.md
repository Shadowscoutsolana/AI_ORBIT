# Founder Desk — founder prospecting prototype

Founder Desk is a small local web app for organizing founder prospects, recording source evidence, preparing an editable outreach draft, and keeping a human-reviewed activity trail. It uses Python, Flask, and SQLite.

## What is included

- Manual founder intake and CSV upload.
- Duplicate checks by normalized LinkedIn profile slug and by company domain + founder name.
- Evidence snippets with source names and optional source links.
- A transparent, deterministic analysis and draft generated only from the saved evidence. It does not call an AI service or look up profiles.
- Editable drafts, human approval, clipboard copy, a profile deep-link, and manual outcome logging.
- A small JSON API, fictional demo records, project decisions, acceptance criteria, and automated tests.

This is a local demonstration prototype, not a production CRM. The included demo people and companies are fictional. Replace them only with data you are authorized to use.

## Run it on Windows

1. Install Python 3.10 or newer.
2. In File Explorer, right-click the downloaded ZIP and choose **Extract All**.
3. Open the extracted `founder-prospecting-prototype` folder. If there are two folders with that name, open the inner one. You are in the correct folder when you can see both `app.py` and `requirements.txt`.
4. Click File Explorer's address bar, type `powershell`, and press Enter. This opens PowerShell in the project folder. Confirm with:

   ```powershell
   Get-ChildItem app.py, requirements.txt
   ```

   Both files should be listed. If PowerShell says either file is missing, return to File Explorer and open the folder that contains them.

5. Create the virtual environment and install Flask into it:

   ```powershell
   py -m venv .venv
   & ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
   ```

6. Start the app using that same Python:

   ```powershell
   & ".\.venv\Scripts\python.exe" app.py
   ```

7. Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser. Keep the PowerShell window open while using the app; press `Ctrl+C` there to stop it.

On macOS or Linux, open a terminal in the extracted folder (the one containing `app.py` and `requirements.txt`), then run `python3 -m venv .venv`, `./.venv/bin/python -m pip install -r requirements.txt`, and `./.venv/bin/python app.py`.

The first start creates `instance/prospects.sqlite3` and inserts two clearly fictional demo prospects. The database stays on this computer. To start over, stop the app and delete that SQLite file; the demo data will be recreated next time. For a blank database, set `FOUNDER_APP_SEED_DEMO=0` before starting.

## Run and demonstrate the prototype

Follow the printable [run and demo checklist](RUN_AND_DEMO.md). A short version:

1. Open Maya Sen (demo) and inspect the source snippet, analysis caveat, and generated draft.
2. Replace the bracketed reason in the message with a real reason you can support, then approve it.
3. Copy the draft and open the saved profile link. These demo profile links are illustrative; do not send a message to them.
4. Log **Skip outreach** to show a human outcome in the activity log. If you use your own approved test record, record **Sent manually** only after you actually sent it yourself.
5. Add a founder manually, or import a CSV. The included CSV repeats the seeded sample rows, so it demonstrates duplicate skipping; edit a row to create a new fictional prospect if you want to demonstrate a successful CSV import too.

## CSV format

Required headers: `full_name`, `company_name`, `company_domain`. Optional headers: `title`, `linkedin_url`, `notes`, `evidence_claim`, `evidence_source`, `evidence_url`. The project includes `data/sample_founders.csv`.

CSV files are read in memory and are not saved as uploads. Invalid rows are reported; duplicate rows are skipped. Domain normalization removes a leading `www.` and profile matching uses the `/in/<slug>/` portion of a LinkedIn URL.

## Tests

From the project folder, run:

```powershell
& ".\.venv\Scripts\python.exe" -m unittest discover -s tests -v
```

The tests use temporary SQLite databases and do not modify the demo database.

## JSON API

See [docs/API.md](docs/API.md) for the small local API. It is intended for prototype integrations only; it has no authentication and should not be exposed to a network.

## Local privacy and safe use

- The development server binds to `127.0.0.1` only; it is not configured for public deployment.
- No LinkedIn scraping, profile lookup, automated messaging, or send API exists in this project.
- Evidence must be entered by the user; generated analysis and drafts quote those saved snippets and clearly state their limits.
- Approval is a human review record. A user must copy and dispatch a message manually in their own account.
- The app has no login or automatic retention/deletion policy. Treat the local database as sensitive, use approved data, and delete it when no longer needed.
- Before any shared or public deployment, add authentication, authorization, CSRF protection, secure secret management, backups and retention controls, and a security/compliance review.

See [docs/PHASE_1_SCOPE.md](docs/PHASE_1_SCOPE.md), [docs/DATA_AND_PRIVACY.md](docs/DATA_AND_PRIVACY.md), and [docs/ACCEPTANCE_CRITERIA.md](docs/ACCEPTANCE_CRITERIA.md) for the completed Phase 1 decisions.
