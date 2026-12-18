"""AWS Lambda example: automated QA checklist for AI-generated content drafts.

The same handler runs in AWS Lambda and locally. It takes a batch of drafts,
runs a QA checklist on each one, and returns a pass/fail result per draft plus
a summary. Drafts that fail are never marked ready; they go back for revision
or human review.

Standard library only, so it can be zipped and uploaded to Lambda as-is.
All sample data is fictional.
"""
from __future__ import annotations

import json
import logging
import re

logger = logging.getLogger()
logger.setLevel(logging.INFO)

MAX_CAPTION_CHARS = {"instagram": 2200, "facebook": 2000, "tiktok": 2200, "linkedin": 3000}
MAX_HASHTAGS = 8
RISKY_CLAIMS = ["guaranteed", "cure", "best in the world", "miracle", "100% safe", "risk-free"]
PLACEHOLDER_PATTERNS = [r"\{\{.*?\}\}", r"\[insert.*?\]", r"lorem ipsum", r"\bTODO\b", r"as an ai language model"]
CTA_WORDS = ["order", "reserve", "book", "visit", "call", "stop by", "schedule", "dm us", "link in bio", "learn more"]
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
SSN_LIKE_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")


def checklist(draft: dict) -> list[dict]:
    """Return one result per checklist item: {check, passed, detail}."""
    caption = str(draft.get("caption", ""))
    lower = caption.lower()
    platform = str(draft.get("platform", "")).lower()
    results = []

    def add(name, passed, detail=""):
        results.append({"check": name, "passed": bool(passed), "detail": detail})

    missing = [k for k in ("draft_id", "platform", "caption") if not str(draft.get(k, "")).strip()]
    add("required_fields", not missing, f"missing: {', '.join(missing)}" if missing else "")

    limit = MAX_CAPTION_CHARS.get(platform)
    add("known_platform", limit is not None, "" if limit else f"unknown platform '{platform}'")
    if limit is not None:
        add("caption_length", len(caption) <= limit, f"{len(caption)}/{limit} chars")

    tags = draft.get("hashtags", []) or []
    add("hashtag_count", len(tags) <= MAX_HASHTAGS, f"{len(tags)} hashtags")

    hits = [w for w in RISKY_CLAIMS if w in lower]
    add("no_risky_claims", not hits, f"found: {', '.join(hits)}" if hits else "")

    ph = [p for p in PLACEHOLDER_PATTERNS if re.search(p, caption, flags=re.IGNORECASE)]
    add("no_placeholders", not ph, f"matched: {', '.join(ph)}" if ph else "")

    add("has_call_to_action", any(w in lower for w in CTA_WORDS), "")

    pii = bool(EMAIL_RE.search(caption) or SSN_LIKE_RE.search(caption))
    add("no_personal_data", not pii, "email or ID-like number found" if pii else "")

    return results


def review_batch(drafts: list[dict]) -> dict:
    items = []
    for d in drafts:
        checks = checklist(d)
        failed = [c["check"] for c in checks if not c["passed"]]
        items.append({
            "draft_id": d.get("draft_id"),
            "qa_result": "PASS" if not failed else "FAIL",
            "next_step": "Send to human approver" if not failed else "Return for revision",
            "failed_checks": failed,
            "checks": checks,
        })
    passed = sum(1 for i in items if i["qa_result"] == "PASS")
    return {"summary": {"total": len(items), "passed": passed, "failed": len(items) - passed}, "items": items}


def _extract_drafts(event: dict) -> list[dict]:
    """Accept a direct invoke ({"drafts": [...]}) or an API Gateway / Lambda URL request ({"body": "..."})."""
    if "body" in event and event["body"] is not None:
        body = event["body"]
        if isinstance(body, str):
            body = json.loads(body or "{}")
        return body.get("drafts", [])
    return event.get("drafts", [])


def lambda_handler(event, context=None):
    try:
        drafts = _extract_drafts(event or {})
    except (json.JSONDecodeError, AttributeError):
        return {"statusCode": 400, "headers": {"Content-Type": "application/json"},
                "body": json.dumps({"error": "Request body must be JSON with a 'drafts' list."})}
    if not isinstance(drafts, list):
        return {"statusCode": 400, "headers": {"Content-Type": "application/json"},
                "body": json.dumps({"error": "'drafts' must be a list."})}

    result = review_batch(drafts)
    logger.info("QA batch complete: %s", json.dumps(result["summary"]))
    return {"statusCode": 200, "headers": {"Content-Type": "application/json"}, "body": json.dumps(result)}
