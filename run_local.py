#!/usr/bin/env python3
"""Run the Lambda handler locally without AWS.

    python3 run_local.py events/sample_event.json
    python3 run_local.py events/api_gateway_event.json
"""
import json
import sys
from pathlib import Path

from lambda_function import lambda_handler


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "events" / "sample_event.json"
    event = json.loads(path.read_text(encoding="utf-8"))
    response = lambda_handler(event, None)
    body = json.loads(response["body"])
    print(f"HTTP {response['statusCode']}")
    if "error" in body:
        print(body["error"])
        return 1
    for item in body["items"]:
        print(f"[{item['qa_result']}] {item['draft_id']} -> {item['next_step']}")
        for c in item["checks"]:
            if not c["passed"]:
                print(f"    - {c['check']}: {c['detail'] or 'failed'}")
    s = body["summary"]
    print(f"\nSummary: {s['passed']} passed, {s['failed']} failed, {s['total']} total")
    return 0


if __name__ == "__main__":
    sys.exit(main())
