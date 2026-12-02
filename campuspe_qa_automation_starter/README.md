# CampusPe Pre-Production QA Automation & API Starter Code

## Target Environment
- URL: `https://preprod-5927.campuspe.com/`
- Rules: Use only authorized test accounts and synthetic data. Do not run destructive tests, intrusive scans, unauthorized access attempts, high-volume load tests, or real job applications. Mark unavailable features as `Blocked` with reasons.

## Setup Instructions
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
playwright install chromium
```

## Running the Automated UI + API Tests (7 Scenarios)
```bash
# Optional environment variables for authorized account testing
# export CAMPUSPE_BASE_URL="https://preprod-5927.campuspe.com/"
# export CAMPUSPE_TEST_EMAIL="your_authorized_test_email"
# export CAMPUSPE_TEST_PASSWORD="your_authorized_test_password"

pytest -v --html=execution_report.html --self-contained-html
```

## Running the Standalone API Runner
```bash
# Optional: export CAMPUSPE_API_TOKEN="your_bearer_token"
python api_validator.py > api_results.json
```

## Postman Collection
Import `CampusPe_PreProd_API_Collection.postman_collection.json` into Postman, update `baseUrl` / `authToken` if needed, and run the requests while capturing status codes, headers, and response payloads.
