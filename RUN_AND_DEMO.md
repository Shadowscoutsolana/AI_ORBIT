# Run and demo checklist

## A. Start the app

- [ ] Install Python 3.10 or newer.
- [ ] In File Explorer, right-click the downloaded ZIP and choose **Extract All**.
- [ ] Open the extracted `founder-prospecting-prototype` folder. If there are two folders with that name, open the inner one.
- [ ] Check that this folder contains both `app.py` and `requirements.txt`.
- [ ] Click File Explorer's address bar, type `powershell`, and press Enter to open PowerShell in that folder.
- [ ] Confirm the files are visible: `Get-ChildItem app.py, requirements.txt`.
- [ ] Create a virtual environment: `py -m venv .venv`
- [ ] Install Flask into it: `& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt`
- [ ] Start the app: `& ".\.venv\Scripts\python.exe" app.py`
- [ ] Open `http://127.0.0.1:5000` in your browser.

## B. Walk through the end-to-end workflow

- [ ] Open the fictional **Maya Sen** demo record.
- [ ] Point out the saved evidence statement and its clearly fictional source.
- [ ] Point out that the analysis repeats the supplied evidence and says it has not independently verified it.
- [ ] Read the generated message and replace `[Add your specific reason for reaching out.]` with a reason supported by your own context.
- [ ] Click **Approve draft**. The approval event should appear in the activity log.
- [ ] Click **Copy to clipboard**. The copy event should appear in the log.
- [ ] Open the saved profile link to show the deep-link behavior. The demo slug is fictional and may not resolve to a real person; do not send to it.
- [ ] Click **Skip outreach** to record a safe demo outcome. Use **Log sent manually** only after personally sending a message from an approved account and approved record.
- [ ] Review the activity log for the edit, approval, copy, profile-open, and outcome entries.

## C. Demonstrate intake and duplicate prevention

- [ ] Use **Add founder** to enter a fictional or approved prospect.
- [ ] Try saving the same LinkedIn profile slug under a different name, or the same normalized company domain + name, to see the duplicate warning.
- [ ] On the dashboard, download the sample CSV and import it. Because the same fictional rows are preloaded, the app should skip them as duplicates.
- [ ] To show a newly imported row, make a copy of the CSV, change a row to a new fictional name, company, domain, and LinkedIn slug, then import that copy.
- [ ] Open the newly imported row, add a source name, evidence statement, and source URL, then refresh analysis.

## D. Finish

- [ ] Stop the app with `Ctrl+C` in the PowerShell window.
- [ ] Keep the project folder and its `instance/prospects.sqlite3` file if you want to preserve the demo. Delete the database file after stopping the app to reset it; it will be recreated with fictional demo data next launch.
- [ ] Do not put real personal data in screenshots or presentations without permission.

## If you need to start over

Run these commands from the folder containing both `app.py` and `requirements.txt`:

```powershell
py -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r requirements.txt
& ".\.venv\Scripts\python.exe" app.py
```
