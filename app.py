"""Local, human-in-the-loop founder prospecting prototype."""

from __future__ import annotations

import csv
import io
import json
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from flask import (
    Flask,
    abort,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
    send_file,
)


PROJECT_DIR = Path(__file__).resolve().parent
SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS founders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT '',
    company_name TEXT NOT NULL,
    company_domain TEXT NOT NULL,
    linkedin_url TEXT NOT NULL DEFAULT '',
    linkedin_slug TEXT,
    notes TEXT NOT NULL DEFAULT '',
    analysis_json TEXT NOT NULL DEFAULT '',
    draft_body TEXT NOT NULL DEFAULT '',
    workflow_state TEXT NOT NULL DEFAULT 'draft',
    approved_at TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_founders_linkedin_slug
    ON founders(linkedin_slug) WHERE linkedin_slug IS NOT NULL AND linkedin_slug != '';
CREATE UNIQUE INDEX IF NOT EXISTS uq_founders_company_name
    ON founders(company_domain, full_name COLLATE NOCASE);
CREATE TABLE IF NOT EXISTS evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    founder_id INTEGER NOT NULL REFERENCES founders(id) ON DELETE CASCADE,
    claim TEXT NOT NULL,
    source_label TEXT NOT NULL,
    source_url TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    founder_id INTEGER NOT NULL REFERENCES founders(id) ON DELETE CASCADE,
    event_type TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        db_path = str(current_app.config["DATABASE"])
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.db = connection
    return g.db


def close_db(_error: BaseException | None = None) -> None:
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db(app: Flask) -> None:
    with app.app_context():
        db = get_db()
        db.executescript(SCHEMA)
        db.commit()
        if app.config["SEED_DEMO"] and db.execute("SELECT COUNT(*) FROM founders").fetchone()[0] == 0:
            seed_demo_data(db)
        db.commit()


def seed_demo_data(db: sqlite3.Connection) -> None:
    samples = [
        {
            "full_name": "Maya Sen",
            "title": "Co-founder",
            "company_name": "Northstar Materials (demo)",
            "company_domain": "northstar-materials.example",
            "linkedin_url": "https://www.linkedin.com/in/demo-maya-sen/",
            "notes": "Fictional record for demonstrating the workflow. Replace with approved data.",
            "evidence_claim": "The team is piloting a low-temperature process for recycled packaging materials.",
            "evidence_source": "Fictional company update",
            "evidence_url": "https://example.com/northstar-materials-demo",
        },
        {
            "full_name": "Arjun Mehta",
            "title": "Founder",
            "company_name": "Fieldnote Health (demo)",
            "company_domain": "fieldnote-health.example",
            "linkedin_url": "https://www.linkedin.com/in/demo-arjun-mehta/",
            "notes": "Fictional record for demonstrating the workflow. Replace with approved data.",
            "evidence_claim": "The company is testing a clinician workflow tool with two community clinics.",
            "evidence_source": "Fictional founder interview summary",
            "evidence_url": "https://example.com/fieldnote-health-demo",
        },
    ]
    for sample in samples:
        founder_id, _ = create_founder(db, sample, source="demo_seed")
        generate_analysis(db, founder_id)


def normalize_domain(value: str) -> str:
    raw = (value or "").strip().lower()
    if not raw:
        raise ValueError("Company domain is required.")
    parts = urlsplit(raw if "://" in raw else f"https://{raw}")
    domain = (parts.hostname or "").lower().rstrip(".")
    if domain.startswith("www."):
        domain = domain[4:]
    if not domain or any(char.isspace() for char in domain) or "." not in domain:
        raise ValueError("Enter a company domain such as example.org.")
    return domain


def parse_linkedin_profile(value: str) -> tuple[str, str]:
    raw = (value or "").strip()
    if not raw:
        return "", ""
    parts = urlsplit(raw)
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or host not in {"linkedin.com", "www.linkedin.com"}:
        raise ValueError("LinkedIn profile URL must use https://www.linkedin.com.")
    match = re.fullmatch(r"/in/([^/]+)/?", parts.path, flags=re.IGNORECASE)
    if not match:
        raise ValueError("Use a LinkedIn member profile URL in the form /in/profile-slug/.")
    slug = match.group(1).strip().lower()
    if not slug or not re.fullmatch(r"[a-z0-9-]+", slug):
        raise ValueError("The LinkedIn profile URL does not contain a valid profile slug.")
    return f"https://www.linkedin.com/in/{slug}/", slug


def prepare_founder(data: dict) -> dict:
    full_name = (data.get("full_name") or "").strip()
    company_name = (data.get("company_name") or "").strip()
    if not full_name:
        raise ValueError("Founder name is required.")
    if not company_name:
        raise ValueError("Company name is required.")
    if len(full_name) > 160 or len(company_name) > 200:
        raise ValueError("Founder or company name is too long.")
    profile_url, slug = parse_linkedin_profile(data.get("linkedin_url", ""))
    return {
        "full_name": full_name,
        "title": (data.get("title") or "").strip()[:160],
        "company_name": company_name,
        "company_domain": normalize_domain(data.get("company_domain", "")),
        "linkedin_url": profile_url,
        "linkedin_slug": slug or None,
        "notes": (data.get("notes") or "").strip()[:4000],
    }


def add_activity(db: sqlite3.Connection, founder_id: int, event_type: str, details: str = "") -> None:
    db.execute(
        "INSERT INTO activities(founder_id, event_type, details, created_at) VALUES (?, ?, ?, ?)",
        (founder_id, event_type, details[:2000], utc_now()),
    )


def add_evidence(db: sqlite3.Connection, founder_id: int, claim: str, source_label: str, source_url: str = "") -> None:
    claim, source_label, source_url = claim.strip(), source_label.strip(), source_url.strip()
    if not claim or not source_label:
        raise ValueError("Add an evidence statement and its source name.")
    if len(claim) > 2000 or len(source_label) > 200:
        raise ValueError("Evidence statement or source name is too long.")
    if source_url:
        parsed = urlsplit(source_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("Evidence source URL must start with http:// or https://.")
    db.execute(
        "INSERT INTO evidence(founder_id, claim, source_label, source_url, created_at) VALUES (?, ?, ?, ?, ?)",
        (founder_id, claim, source_label, source_url, utc_now()),
    )


def find_duplicate(db: sqlite3.Connection, prepared: dict):
    if prepared["linkedin_slug"]:
        row = db.execute("SELECT * FROM founders WHERE linkedin_slug = ?", (prepared["linkedin_slug"],)).fetchone()
        if row:
            return row, "LinkedIn profile slug"
    row = db.execute(
        "SELECT * FROM founders WHERE company_domain = ? AND full_name = ? COLLATE NOCASE",
        (prepared["company_domain"], prepared["full_name"]),
    ).fetchone()
    if row:
        return row, "company domain + founder name"
    return None, ""


def create_founder(db: sqlite3.Connection, raw: dict, source: str = "manual") -> tuple[int, dict | None]:
    prepared = prepare_founder(raw)
    existing, match_rule = find_duplicate(db, prepared)
    if existing:
        return int(existing["id"]), {"id": int(existing["id"]), "name": existing["full_name"], "match_rule": match_rule}
    now = utc_now()
    cursor = db.execute(
        """INSERT INTO founders(full_name, title, company_name, company_domain, linkedin_url, linkedin_slug,
             notes, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (prepared["full_name"], prepared["title"], prepared["company_name"], prepared["company_domain"],
         prepared["linkedin_url"], prepared["linkedin_slug"], prepared["notes"], now, now),
    )
    founder_id = int(cursor.lastrowid)
    if (raw.get("evidence_claim") or "").strip():
        add_evidence(db, founder_id, raw["evidence_claim"], raw.get("evidence_source", "User-provided source"), raw.get("evidence_url", ""))
    add_activity(db, founder_id, "founder_added", f"Intake: {source}")
    return founder_id, None


def evidence_for(db: sqlite3.Connection, founder_id: int) -> list[sqlite3.Row]:
    return db.execute("SELECT * FROM evidence WHERE founder_id = ? ORDER BY id", (founder_id,)).fetchall()


def analysis_payload(items: list[sqlite3.Row]) -> dict:
    if not items:
        return {
            "observations": [],
            "possible_outreach_angle": "No angle generated: add at least one sourced evidence statement first.",
            "caveat": "No evidence has been added. This app does not search the web or LinkedIn.",
        }
    return {
        "observations": [
            {"statement": item["claim"], "source": item["source_label"], "url": item["source_url"]}
            for item in items
        ],
        "possible_outreach_angle": items[0]["claim"],
        "caveat": "This is a structured summary of user-entered source snippets, not an independent fact check. Verify the source and fit before outreach.",
    }


def draft_for(founder: sqlite3.Row, items: list[sqlite3.Row]) -> str:
    first_name = founder["full_name"].split()[0]
    if not items:
        return (
            f"Hi {first_name}, I came across {founder['company_name']} and would like to learn more about your work. "
            "[Add a verified, specific reason for reaching out before approval.] Would you be open to a brief conversation?"
        )
    claim = items[0]["claim"].strip().rstrip(". ")
    return (
        f"Hi {first_name}, I came across {founder['company_name']} and noticed this: “{claim}.” "
        "[Add your specific reason for reaching out.] Would you be open to a brief conversation?"
    )


def generate_analysis(db: sqlite3.Connection, founder_id: int) -> dict:
    founder = db.execute("SELECT * FROM founders WHERE id = ?", (founder_id,)).fetchone()
    if founder is None:
        raise LookupError("Founder not found.")
    items = evidence_for(db, founder_id)
    if not items:
        raise ValueError("Add at least one sourced evidence statement before generating an analysis.")
    payload = analysis_payload(items)
    now = utc_now()
    db.execute(
        "UPDATE founders SET analysis_json = ?, draft_body = ?, workflow_state = 'draft', approved_at = NULL, updated_at = ? WHERE id = ?",
        (json.dumps(payload, ensure_ascii=False), draft_for(founder, items), now, founder_id),
    )
    add_activity(db, founder_id, "analysis_generated", f"Generated from {len(items)} evidence item(s); draft reset to unapproved.")
    return payload


def get_founder_or_404(founder_id: int):
    row = get_db().execute("SELECT * FROM founders WHERE id = ?", (founder_id,)).fetchone()
    if row is None:
        abort(404)
    return row


def founder_view(db: sqlite3.Connection, row: sqlite3.Row) -> dict:
    payload = None
    if row["analysis_json"]:
        try:
            payload = json.loads(row["analysis_json"])
        except json.JSONDecodeError:
            payload = None
    return {**dict(row), "analysis": payload, "evidence": [dict(item) for item in evidence_for(db, row["id"])]}


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("FOUNDER_APP_SECRET", "local-demo-key-change-before-sharing"),
        DATABASE=str(PROJECT_DIR / "instance" / "prospects.sqlite3"),
        SEED_DEMO=os.environ.get("FOUNDER_APP_SEED_DEMO", "1") != "0",
        MAX_CONTENT_LENGTH=1_000_000,
    )
    if test_config:
        app.config.update(test_config)
    app.teardown_appcontext(close_db)
    init_db(app)

    @app.get("/")
    def index():
        db = get_db()
        query = (request.args.get("q") or "").strip()
        if query:
            like = f"%{query}%"
            rows = db.execute(
                "SELECT * FROM founders WHERE full_name LIKE ? OR company_name LIKE ? ORDER BY id DESC",
                (like, like),
            ).fetchall()
        else:
            rows = db.execute("SELECT * FROM founders ORDER BY id DESC").fetchall()
        total = db.execute("SELECT COUNT(*) FROM founders").fetchone()[0]
        pending = db.execute("SELECT COUNT(*) FROM founders WHERE workflow_state = 'draft'").fetchone()[0]
        approved = db.execute("SELECT COUNT(*) FROM founders WHERE workflow_state = 'approved'").fetchone()[0]
        return render_template("index.html", founders=rows, query=query, total=total, pending=pending, approved=approved)

    @app.get("/sample.csv")
    def sample_csv():
        return send_file(PROJECT_DIR / "data" / "sample_founders.csv", as_attachment=True, download_name="sample_founders.csv", mimetype="text/csv")

    @app.route("/founders/new", methods=["GET", "POST"])
    def new_founder():
        if request.method == "GET":
            return render_template("new_founder.html")
        db = get_db()
        try:
            founder_id, duplicate = create_founder(db, request.form, "manual")
            db.commit()
        except ValueError as exc:
            flash(str(exc), "error")
            return render_template("new_founder.html", values=request.form), 400
        if duplicate:
            flash(f"Duplicate skipped: matched {duplicate['name']} by {duplicate['match_rule']}.", "warning")
            return redirect(url_for("founder_detail", founder_id=founder_id))
        flash("Founder added. Add evidence and generate an analysis before approving a draft.", "success")
        return redirect(url_for("founder_detail", founder_id=founder_id))

    @app.post("/founders/import")
    def import_csv():
        upload = request.files.get("file")
        if not upload or not upload.filename:
            flash("Choose a CSV file to import.", "error")
            return redirect(url_for("index"))
        try:
            text = upload.stream.read().decode("utf-8-sig")
            reader = csv.DictReader(io.StringIO(text))
            required = {"full_name", "company_name", "company_domain"}
            if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
                raise ValueError("CSV must include full_name, company_name, and company_domain columns.")
            db = get_db()
            imported, duplicates, errors = 0, [], []
            for line_no, row in enumerate(reader, start=2):
                db.execute(f"SAVEPOINT csv_row_{line_no}")
                try:
                    founder_id, duplicate = create_founder(db, row, "csv")
                    if duplicate:
                        duplicates.append(f"row {line_no}: {duplicate['name']} ({duplicate['match_rule']})")
                        db.execute(f"ROLLBACK TO csv_row_{line_no}")
                        db.execute(f"RELEASE csv_row_{line_no}")
                        continue
                    imported += 1
                    db.execute(f"RELEASE csv_row_{line_no}")
                except ValueError as exc:
                    db.execute(f"ROLLBACK TO csv_row_{line_no}")
                    db.execute(f"RELEASE csv_row_{line_no}")
                    errors.append(f"row {line_no}: {exc}")
            db.commit()
        except (UnicodeDecodeError, csv.Error, ValueError) as exc:
            flash(str(exc), "error")
            return redirect(url_for("index"))
        message = f"Imported {imported} founder(s). Skipped {len(duplicates)} duplicate(s); {len(errors)} invalid row(s)."
        flash(message, "success" if not errors else "warning")
        for detail in (duplicates + errors)[:8]:
            flash(detail, "warning" if detail in duplicates else "error")
        return redirect(url_for("index"))

    @app.get("/founders/<int:founder_id>")
    def founder_detail(founder_id: int):
        db = get_db()
        row = get_founder_or_404(founder_id)
        activity = db.execute("SELECT * FROM activities WHERE founder_id = ? ORDER BY id DESC LIMIT 30", (founder_id,)).fetchall()
        return render_template("founder_detail.html", founder=founder_view(db, row), activity=activity)

    @app.post("/founders/<int:founder_id>/evidence")
    def founder_add_evidence(founder_id: int):
        db = get_db()
        get_founder_or_404(founder_id)
        try:
            add_evidence(db, founder_id, request.form.get("claim", ""), request.form.get("source_label", ""), request.form.get("source_url", ""))
            db.execute("UPDATE founders SET analysis_json = '', workflow_state = 'draft', approved_at = NULL, updated_at = ? WHERE id = ?", (utc_now(), founder_id))
            add_activity(db, founder_id, "evidence_added", request.form.get("source_label", "").strip())
            db.commit()
            flash("Evidence added. Refresh the analysis to include it.", "success")
        except ValueError as exc:
            flash(str(exc), "error")
        return redirect(url_for("founder_detail", founder_id=founder_id))

    @app.post("/founders/<int:founder_id>/analyze")
    def founder_analyze(founder_id: int):
        db = get_db()
        try:
            generate_analysis(db, founder_id)
            db.commit()
            flash("Analysis and editable draft refreshed from the saved evidence.", "success")
        except ValueError as exc:
            flash(str(exc), "error")
        return redirect(url_for("founder_detail", founder_id=founder_id))

    @app.post("/founders/<int:founder_id>/draft")
    def founder_save_draft(founder_id: int):
        db = get_db()
        row = get_founder_or_404(founder_id)
        body = (request.form.get("draft_body") or "").strip()
        if not body:
            flash("Draft cannot be empty.", "error")
        elif len(body) > 5000:
            flash("Draft is too long (5,000 character maximum).", "error")
        else:
            was_approved = row["workflow_state"] != "draft"
            db.execute(
                "UPDATE founders SET draft_body = ?, workflow_state = 'draft', approved_at = NULL, updated_at = ? WHERE id = ?",
                (body, utc_now(), founder_id),
            )
            add_activity(db, founder_id, "draft_edited", "Saved by user; approval cleared." if was_approved else "Saved by user.")
            db.commit()
            flash("Draft saved. Review and approve it again before recording an outcome.", "success")
        return redirect(url_for("founder_detail", founder_id=founder_id))

    @app.post("/founders/<int:founder_id>/approve")
    def founder_approve(founder_id: int):
        db = get_db()
        row = get_founder_or_404(founder_id)
        submitted_body = (request.form.get("draft_body") or row["draft_body"]).strip()
        if not submitted_body:
            flash("Generate or write a draft before approval.", "error")
        elif not evidence_for(db, founder_id):
            flash("Add at least one sourced evidence statement before approval.", "error")
        else:
            now = utc_now()
            if len(submitted_body) > 5000:
                flash("Draft is too long (5,000 character maximum).", "error")
                return redirect(url_for("founder_detail", founder_id=founder_id))
            if submitted_body != row["draft_body"]:
                db.execute("UPDATE founders SET draft_body = ?, updated_at = ? WHERE id = ?", (submitted_body, now, founder_id))
                add_activity(db, founder_id, "draft_edited", "Edits saved as part of approval.")
            db.execute("UPDATE founders SET workflow_state = 'approved', approved_at = ?, updated_at = ? WHERE id = ?", (now, now, founder_id))
            add_activity(db, founder_id, "draft_approved", "Approved by a human user.")
            db.commit()
            flash("Draft approved. Sending remains a manual action.", "success")
        return redirect(url_for("founder_detail", founder_id=founder_id))

    @app.post("/founders/<int:founder_id>/outcome")
    def founder_outcome(founder_id: int):
        db = get_db()
        row = get_founder_or_404(founder_id)
        outcome = request.form.get("outcome")
        if row["workflow_state"] != "approved":
            flash("Approve the current draft before recording an outreach outcome.", "error")
        elif outcome not in {"sent_manually", "skipped"}:
            flash("Choose a valid manual outcome.", "error")
        else:
            detail = (request.form.get("details") or "").strip()[:1000]
            db.execute("UPDATE founders SET workflow_state = ?, updated_at = ? WHERE id = ?", (outcome, utc_now(), founder_id))
            add_activity(db, founder_id, f"outcome_{outcome}", detail or ("Recorded by user." if outcome == "sent_manually" else "No outreach recorded."))
            db.commit()
            flash("Outcome recorded in the local activity log.", "success")
        return redirect(url_for("founder_detail", founder_id=founder_id))

    @app.post("/founders/<int:founder_id>/copied")
    def founder_copied(founder_id: int):
        db = get_db()
        row = get_founder_or_404(founder_id)
        payload = request.get_json(silent=True) or {}
        body = (payload.get("draft_body") or row["draft_body"]).strip()
        if not body:
            return jsonify({"error": "There is no draft to copy."}), 400
        if len(body) > 5000:
            return jsonify({"error": "Draft is too long."}), 400
        changed = body != row["draft_body"]
        if changed:
            db.execute("UPDATE founders SET draft_body = ?, workflow_state = 'draft', approved_at = NULL, updated_at = ? WHERE id = ?", (body, utc_now(), founder_id))
            add_activity(db, founder_id, "draft_edited", "Saved from clipboard action; previous approval cleared.")
        add_activity(db, founder_id, "clipboard_copied", "User copied the current draft to the clipboard.")
        db.commit()
        return jsonify({"ok": True, "approval_cleared": changed})

    @app.get("/founders/<int:founder_id>/profile")
    def founder_profile(founder_id: int):
        db = get_db()
        row = get_founder_or_404(founder_id)
        if not row["linkedin_url"]:
            abort(404)
        add_activity(db, founder_id, "profile_opened", "Opened the saved LinkedIn profile link.")
        db.commit()
        return redirect(row["linkedin_url"], code=302)

    # Minimal JSON API for intake, listing, detail, and analysis.
    @app.get("/api/founders")
    def api_founders():
        rows = get_db().execute("SELECT id, full_name, title, company_name, company_domain, linkedin_url, workflow_state FROM founders ORDER BY id DESC").fetchall()
        return jsonify([dict(row) for row in rows])

    @app.post("/api/founders")
    def api_create_founder():
        payload = request.get_json(silent=True) or {}
        db = get_db()
        try:
            founder_id, duplicate = create_founder(db, payload, "api")
            db.commit()
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        if duplicate:
            return jsonify({"id": founder_id, "duplicate": duplicate}), 409
        return jsonify({"id": founder_id, "duplicate": None}), 201

    @app.get("/api/founders/<int:founder_id>")
    def api_founder_detail(founder_id: int):
        row = get_founder_or_404(founder_id)
        return jsonify(founder_view(get_db(), row))

    @app.post("/api/founders/<int:founder_id>/analyze")
    def api_founder_analyze(founder_id: int):
        db = get_db()
        get_founder_or_404(founder_id)
        try:
            payload = generate_analysis(db, founder_id)
            db.commit()
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return jsonify(payload)

    @app.errorhandler(413)
    def too_large(_error):
        flash("CSV upload is too large. The maximum file size is 1 MB.", "error")
        return redirect(url_for("index"))

    return app


app = create_app()


if __name__ == "__main__":
    # Bind to loopback only. No network-accessible deployment is configured.
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)
