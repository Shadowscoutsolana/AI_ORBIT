import io
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app import create_app


class FounderDeskTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        database = Path(self.temp_dir.name) / "test.sqlite3"
        self.app = create_app({
            "TESTING": True,
            "DATABASE": str(database),
            "SEED_DEMO": False,
            "SECRET_KEY": "test-key",
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def create_manual(self, name="Riya Kapoor", company="Bright Labs", domain="bright.example", profile="riya-kapoor"):
        return self.client.post("/founders/new", data={
            "full_name": name,
            "title": "Founder",
            "company_name": company,
            "company_domain": domain,
            "linkedin_url": f"https://www.linkedin.com/in/{profile}/" if profile else "",
            "notes": "Prototype test record",
        }, follow_redirects=True)

    def founder_count(self):
        connection = sqlite3.connect(self.app.config["DATABASE"])
        try:
            return connection.execute("SELECT COUNT(*) FROM founders").fetchone()[0]
        finally:
            connection.close()

    def test_manual_intake_and_duplicate_rules(self):
        response = self.create_manual()
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Founder added", response.data)
        self.assertEqual(self.founder_count(), 1)

        # Same LinkedIn slug is a duplicate even with changed name and company.
        slug_duplicate = self.create_manual("Different Name", "Other Labs", "other.example", "riya-kapoor")
        self.assertIn(b"LinkedIn profile slug", slug_duplicate.data)
        self.assertEqual(self.founder_count(), 1)

        # Same normalized company domain + case-insensitive founder name is a duplicate.
        company_duplicate = self.create_manual("riya kapoor", "Bright Labs LLC", "www.bright.example", "different-profile")
        self.assertIn(b"company domain + founder name", company_duplicate.data)
        self.assertEqual(self.founder_count(), 1)

    def test_evidence_analysis_human_approval_copy_profile_and_outcome(self):
        self.create_manual(profile="riya-kapoor")
        detail = self.client.get("/founders/1")
        self.assertIn(b"No source snippets yet", detail.data)

        self.client.post("/founders/1/evidence", data={
            "claim": "The company is testing a battery recycling process with two pilot partners.",
            "source_label": "Founder interview notes",
            "source_url": "https://example.com/interview",
        })
        analysis = self.client.post("/founders/1/analyze", follow_redirects=True)
        self.assertIn(b"Potential outreach angle", analysis.data)
        self.assertIn(b"battery recycling process", analysis.data)
        self.assertIn(b"not an independent fact check", analysis.data)

        approved_text = "Hi Riya, your pilot caught my attention because I work on circular supply chains. Open to a short chat?"
        approval = self.client.post("/founders/1/approve", data={"draft_body": approved_text}, follow_redirects=True)
        self.assertIn(b"Draft approved", approval.data)
        api_detail = self.client.get("/api/founders/1").get_json()
        self.assertEqual(api_detail["workflow_state"], "approved")
        self.assertEqual(api_detail["draft_body"], approved_text)

        copied = self.client.post("/founders/1/copied")
        self.assertEqual(copied.status_code, 200)
        self.assertTrue(copied.get_json()["ok"])
        profile = self.client.get("/founders/1/profile")
        self.assertEqual(profile.status_code, 302)
        self.assertEqual(profile.headers["Location"], "https://www.linkedin.com/in/riya-kapoor/")

        outcome = self.client.post("/founders/1/outcome", data={"outcome": "skipped", "details": "Demo; no outreach sent."}, follow_redirects=True)
        self.assertIn(b"Outcome recorded", outcome.data)
        self.assertIn(b"Skip", outcome.data)
        api_detail = self.client.get("/api/founders/1").get_json()
        self.assertEqual(api_detail["workflow_state"], "skipped")
        self.assertEqual(api_detail["evidence"][0]["source_label"], "Founder interview notes")
        with self.app.app_context():
            from app import get_db
            events = {row[0] for row in get_db().execute("SELECT event_type FROM activities WHERE founder_id=1")}
        self.assertTrue({"evidence_added", "analysis_generated", "draft_approved", "clipboard_copied", "profile_opened", "outcome_skipped"}.issubset(events))

    def test_editing_after_approval_clears_approval(self):
        self.create_manual()
        self.client.post("/founders/1/evidence", data={"claim": "A sourced claim.", "source_label": "Notes"})
        self.client.post("/founders/1/analyze")
        self.client.post("/founders/1/approve")
        before = self.client.get("/api/founders/1").get_json()
        self.assertEqual(before["workflow_state"], "approved")
        self.client.post("/founders/1/draft", data={"draft_body": "A revised human-written draft."})
        after = self.client.get("/api/founders/1").get_json()
        self.assertEqual(after["workflow_state"], "draft")
        self.assertIsNone(after["approved_at"])

    def test_copying_unsaved_edit_saves_it_and_clears_approval(self):
        self.create_manual()
        self.client.post("/founders/1/evidence", data={"claim": "A sourced claim.", "source_label": "Notes"})
        self.client.post("/founders/1/analyze")
        self.client.post("/founders/1/approve")
        copied = self.client.post("/founders/1/copied", json={"draft_body": "Edited immediately before copying."})
        self.assertEqual(copied.status_code, 200)
        self.assertTrue(copied.get_json()["approval_cleared"])
        detail = self.client.get("/api/founders/1").get_json()
        self.assertEqual(detail["workflow_state"], "draft")
        self.assertEqual(detail["draft_body"], "Edited immediately before copying.")

    def test_adding_evidence_invalidates_analysis_and_approval(self):
        self.create_manual()
        self.client.post("/founders/1/evidence", data={"claim": "First fact.", "source_label": "Notes"})
        self.client.post("/founders/1/analyze")
        self.client.post("/founders/1/approve")
        self.client.post("/founders/1/evidence", data={"claim": "A later source adds context.", "source_label": "Second source"})
        detail = self.client.get("/api/founders/1").get_json()
        self.assertEqual(detail["workflow_state"], "draft")
        self.assertIsNone(detail["analysis"])
        self.assertIsNone(detail["approved_at"])

    def test_csv_import_and_invalid_row_rollback(self):
        csv_content = (
            "full_name,company_name,company_domain,linkedin_url,evidence_claim,evidence_source,evidence_url\n"
            "Nora Lee,Maple Works,maple.example,https://www.linkedin.com/in/nora-lee/,A product pilot began.,Company update,https://example.com/maple\n"
            "Nora Lee,Maple Works LLC,www.maple.example,https://www.linkedin.com/in/nora-alt/,A duplicate row.,Company update,https://example.com/maple\n"
            "Bad Row,Bad Co,bad.example,https://www.linkedin.com/in/bad-row/,Bad evidence,Invalid source,ftp://bad.example/file\n"
        )
        response = self.client.post("/founders/import", data={
            "file": (io.BytesIO(csv_content.encode("utf-8")), "prospects.csv")
        }, content_type="multipart/form-data", follow_redirects=True)
        self.assertIn(b"Imported 1 founder(s)", response.data)
        self.assertIn(b"Skipped 1 duplicate(s)", response.data)
        self.assertIn(b"invalid row(s)", response.data)
        self.assertEqual(self.founder_count(), 1)

    def test_json_api_create_duplicate_and_analysis(self):
        payload = {
            "full_name": "Asha Nair",
            "company_name": "Cedar Systems",
            "company_domain": "cedar.example",
            "linkedin_url": "https://www.linkedin.com/in/asha-nair/",
            "evidence_claim": "The team published a pilot result.",
            "evidence_source": "Company release",
            "evidence_url": "https://example.com/cedar",
        }
        created = self.client.post("/api/founders", json=payload)
        self.assertEqual(created.status_code, 201)
        founder_id = created.get_json()["id"]
        duplicate = self.client.post("/api/founders", json=payload)
        self.assertEqual(duplicate.status_code, 409)
        analyzed = self.client.post(f"/api/founders/{founder_id}/analyze")
        self.assertEqual(analyzed.status_code, 200)
        self.assertIn("published a pilot result", analyzed.get_json()["possible_outreach_angle"])
        detail = self.client.get(f"/api/founders/{founder_id}").get_json()
        self.assertEqual(detail["evidence"][0]["source_label"], "Company release")


if __name__ == "__main__":
    unittest.main()
