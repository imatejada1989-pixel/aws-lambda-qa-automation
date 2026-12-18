"""Run: python3 -m unittest discover -s tests -v"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lambda_function import lambda_handler  # noqa: E402


def run(drafts):
    resp = lambda_handler({"drafts": drafts}, None)
    return resp["statusCode"], json.loads(resp["body"])


class LambdaQATests(unittest.TestCase):
    def test_clean_draft_passes_and_goes_to_human(self):
        code, body = run([{"draft_id": "1", "platform": "instagram", "caption": "Fresh bowls. Order today."}])
        self.assertEqual(code, 200)
        self.assertEqual(body["items"][0]["qa_result"], "PASS")
        self.assertEqual(body["items"][0]["next_step"], "Send to human approver")

    def test_risky_claim_fails(self):
        _, body = run([{"draft_id": "2", "platform": "facebook", "caption": "Guaranteed results. Call now."}])
        self.assertIn("no_risky_claims", body["items"][0]["failed_checks"])

    def test_email_is_flagged_as_personal_data(self):
        _, body = run([{"draft_id": "3", "platform": "linkedin", "caption": "Email me@example.test to learn more."}])
        self.assertIn("no_personal_data", body["items"][0]["failed_checks"])

    def test_api_gateway_body_is_supported(self):
        event = json.loads((ROOT / "events" / "api_gateway_event.json").read_text())
        body = json.loads(lambda_handler(event, None)["body"])
        self.assertEqual(body["summary"]["total"], 1)

    def test_bad_json_body_returns_400(self):
        resp = lambda_handler({"body": "{not json"}, None)
        self.assertEqual(resp["statusCode"], 400)

    def test_sample_event_summary(self):
        event = json.loads((ROOT / "events" / "sample_event.json").read_text())
        body = json.loads(lambda_handler(event, None)["body"])
        self.assertEqual(body["summary"], {"total": 5, "passed": 1, "failed": 4})


if __name__ == "__main__":
    unittest.main()
