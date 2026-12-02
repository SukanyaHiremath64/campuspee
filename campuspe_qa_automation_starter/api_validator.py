import os
import json
import time
import requests

BASE_URL = os.getenv("CAMPUSPE_BASE_URL", "https://preprod-5927.campuspe.com/").rstrip("/")
AUTH_TOKEN = os.getenv("CAMPUSPE_API_TOKEN", "")


def run_api_checks(endpoints: list[dict] | None = None) -> dict:
    """
    Execute non-destructive API checks and record response codes, latency, and payloads.
    Pass a list of dicts: [{"name": "health", "method": "GET", "path": "/api/health", "expected_status": [200, 204]}]
    """
    headers = {"Accept": "application/json"}
    if AUTH_TOKEN:
        headers["Authorization"] = f"Bearer {AUTH_TOKEN}"

    checks = endpoints or [
        {"name": "root_endpoint", "method": "GET", "path": "/", "expected_status": [200, 301, 302]},
        {"name": "unknown_api_route", "method": "GET", "path": "/api/nonexistent-endpoint-check", "expected_status": [400, 401, 403, 404]},
    ]

    results = []
    for item in checks:
        url = f"{BASE_URL}{item['path']}"
        start = time.perf_counter()
        try:
            resp = requests.request(
                method=item.get("method", "GET"),
                url=url,
                headers=headers,
                json=item.get("payload"),
                timeout=15,
            )
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            expected = item.get("expected_status", [200])
            passed = resp.status_code in expected
            results.append({
                "name": item["name"],
                "method": item.get("method", "GET"),
                "url": url,
                "status_code": resp.status_code,
                "expected_status": expected,
                "latency_ms": elapsed_ms,
                "passed": passed,
                "content_type": resp.headers.get("Content-Type", ""),
                "body_snippet": resp.text[:400],
            })
        except Exception as exc:
            elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
            results.append({
                "name": item["name"],
                "method": item.get("method", "GET"),
                "url": url,
                "status_code": None,
                "expected_status": item.get("expected_status", [200]),
                "latency_ms": elapsed_ms,
                "passed": False,
                "error": str(exc),
            })

    summary = {
        "base_url": BASE_URL,
        "total_checks": len(results),
        "passed": sum(1 for r in results if r["passed"]),
        "failed": sum(1 for r in results if not r["passed"]),
        "results": results,
    }
    return summary


if __name__ == "__main__":
    output = run_api_checks()
    print(json.dumps(output, indent=2))
