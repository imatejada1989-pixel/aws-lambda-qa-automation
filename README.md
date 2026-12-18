# AWS Lambda QA Automation

An **AWS Lambda** function that runs an automated QA checklist on a batch of AI-generated content drafts and returns pass/fail results, so only drafts that pass move on to a human approver.

> All sample events use **fictional data**. No client data is included.

## The problem

Reviewing AI drafts by hand is slow and easy to get inconsistent. Many checks are mechanical (length limits, leftover placeholders, risky claims, personal data) and can run automatically, which leaves people free to judge tone, accuracy, and brand fit.

## The approach

```
Drafts (direct invoke or API Gateway / Lambda URL)
        │
        ▼
AWS Lambda: checklist per draft
        │
        ├─ PASS ─► "Send to human approver"
        └─ FAIL ─► "Return for revision" (with the failed checks listed)
        │
        ▼
Amazon CloudWatch Logs (summary line per batch)
```

Checklist items: required fields, known platform, caption length for the platform, hashtag count, risky claims, leftover placeholders or AI boilerplate, call to action present, and no personal data (emails or ID-like numbers).

The function uses only the Python standard library, so it can be zipped and uploaded to Lambda without extra dependencies. The same handler runs locally with [`run_local.py`](run_local.py).

## Tools

- AWS Lambda (Python 3 runtime)
- Python 3 standard library (`json`, `re`, `logging`)
- `unittest` for tests

## How to run locally

```bash
python3 run_local.py events/sample_event.json
python3 run_local.py events/api_gateway_event.json
python3 -m unittest discover -s tests -v
```

Example output:

```
HTTP 200
[PASS] L-001 -> Send to human approver
[FAIL] L-002 -> Return for revision
    - no_risky_claims: found: guaranteed, best in the world
    - no_placeholders: matched: \{\{.*?\}\}
    - has_call_to_action: failed
...
Summary: 1 passed, 4 failed, 5 total
```

## How to deploy to AWS Lambda

1. Package the handler:
   ```bash
   python3 -c "import zipfile; z=zipfile.ZipFile('function.zip','w'); z.write('lambda_function.py'); z.close()"
   ```
2. In the AWS Lambda console, create a function with a Python 3 runtime, upload `function.zip`, and set the handler to `lambda_function.lambda_handler`.
3. Test it with the contents of `events/sample_event.json`.
4. Optional: add a Lambda function URL or an API Gateway route so other tools can send drafts for QA.

With the AWS CLI:

```bash
aws lambda create-function --function-name ai-content-qa \
  --runtime python3.12 --handler lambda_function.lambda_handler \
  --zip-file fileb://function.zip --role <YOUR_LAMBDA_EXECUTION_ROLE_ARN>
```

Deploying uses your own AWS account and may incur small usage charges. Delete the function when you're done testing.

## What's in the repo

| File | Purpose |
| --- | --- |
| `lambda_function.py` | Lambda handler and checklist logic |
| `run_local.py` | Local runner that prints a readable report |
| `events/sample_event.json` | Direct-invoke test event with 5 fictional drafts |
| `events/api_gateway_event.json` | API Gateway / Lambda URL style test event |
| `tests/test_lambda_function.py` | 6 unit tests |

## What this shows

- **Serverless automation** on AWS Lambda
- Automating **QA checklists** from operations and compliance work
- Handling more than one input format and returning clear error responses
- **Human-in-the-loop** design: automation screens, a person approves

## License

[MIT](LICENSE)
