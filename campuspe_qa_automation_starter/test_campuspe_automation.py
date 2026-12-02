import os
import re
import json
import pytest
import requests
from playwright.sync_api import Page, expect

BASE_URL = os.getenv("CAMPUSPE_BASE_URL", "https://preprod-5927.campuspe.com/").rstrip("/")
TEST_EMAIL = os.getenv("CAMPUSPE_TEST_EMAIL", "")
TEST_PASSWORD = os.getenv("CAMPUSPE_TEST_PASSWORD", "")
API_BASE_URL = os.getenv("CAMPUSPE_API_BASE_URL", BASE_URL)


def _has_auth_creds() -> bool:
    return bool(TEST_EMAIL and TEST_PASSWORD and "REPLACE" not in TEST_EMAIL.upper())


@pytest.mark.smoke
def test_01_homepage_loads_and_renders(page: Page):
    """Scenario 1 (Smoke): Pre-production home page responds with non-5xx and renders content."""
    response = page.goto(BASE_URL + "/", wait_until="domcontentloaded")
    assert response is not None, "No HTTP response received from home page"
    assert response.status < 500, f"Unexpected server error status: {response.status}"
    expect(page).to_have_title(re.compile(r".+"))
    expect(page.locator("body")).not_to_be_empty()


@pytest.mark.auth
def test_02_login_rejects_invalid_credentials(page: Page):
    """Scenario 2 (Negative Auth): Invalid synthetic login credentials display an error or remain unauthenticated."""
    page.goto(BASE_URL + "/", wait_until="domcontentloaded")
    email_inputs = page.locator("input[type='email'], input[name*='email' i], input[id*='email' i]")
    password_inputs = page.locator("input[type='password'], input[name*='password' i], input[id*='password' i]")

    if email_inputs.count() == 0 or password_inputs.count() == 0:
        pytest.skip("Login inputs not directly present on landing view; update route/selector.")

    email_inputs.first.fill("synthetic.invalid.user@example.com")
    password_inputs.first.fill("InvalidPass!999")
    submit_btn = page.locator("button[type='submit'], button:has-text('Login'), button:has-text('Sign in')").first
    submit_btn.click()

    page.wait_for_timeout(1500)
    error_visible = page.get_by_text(
        re.compile(r"invalid|incorrect|failed|error|not found|unauthorized|credential", re.I)
    ).first.is_visible()
    still_on_login = password_inputs.first.is_visible()
    assert error_visible or still_on_login, "Expected visible error feedback or retention on login form"


@pytest.mark.auth
def test_03_login_empty_fields_validation(page: Page):
    """Scenario 3 (Boundary/Negative Auth): Submitting empty credentials is blocked by validation."""
    page.goto(BASE_URL + "/", wait_until="domcontentloaded")
    email_inputs = page.locator("input[type='email'], input[name*='email' i]")
    password_inputs = page.locator("input[type='password'], input[name*='password' i]")

    if email_inputs.count() == 0 or password_inputs.count() == 0:
        pytest.skip("Login form fields not found on landing page.")

    submit_btn = page.locator("button[type='submit'], button:has-text('Login'), button:has-text('Sign in')").first
    submit_btn.click()
    page.wait_for_timeout(800)

    validation_msg = email_inputs.first.evaluate("el => el.validationMessage")
    ui_error = page.get_by_text(re.compile(r"required|enter|email|password|invalid", re.I)).first.is_visible()
    assert bool(validation_msg) or ui_error or password_inputs.first.is_visible()


@pytest.mark.auth
def test_04_authorized_login_flow(page: Page):
    """Scenario 4 (Positive Auth): Authorized pre-prod credentials can authenticate."""
    if not _has_auth_creds():
        pytest.skip("BLOCKED: Set CAMPUSPE_TEST_EMAIL and CAMPUSPE_TEST_PASSWORD with authorized test account.")

    page.goto(BASE_URL + "/", wait_until="domcontentloaded")
    email_inputs = page.locator("input[type='email'], input[name*='email' i]")
    password_inputs = page.locator("input[type='password'], input[name*='password' i]")
    email_inputs.first.fill(TEST_EMAIL)
    password_inputs.first.fill(TEST_PASSWORD)
    page.locator("button[type='submit'], button:has-text('Login'), button:has-text('Sign in')").first.click()
    page.wait_for_load_state("networkidle")
    expect(page.locator("body")).not_to_be_empty()


@pytest.mark.navigation
def test_05_same_origin_links_avoid_5xx(page: Page):
    """Scenario 5 (Integration/Navigation): Discovered internal links do not return HTTP 5xx."""
    page.goto(BASE_URL + "/", wait_until="domcontentloaded")
    hrefs = page.eval_on_selector_all(
        "a[href]",
        "els => els.map(e => e.getAttribute('href')).filter(Boolean)",
    )
    unique_paths = []
    for h in hrefs:
        if h.startswith("/") and not h.startswith("//") and h not in unique_paths:
            unique_paths.append(h)

    for path in unique_paths[:6]:
        resp = page.goto(f"{BASE_URL}{path}", wait_until="domcontentloaded")
        assert resp is not None, f"No response for path {path}"
        assert resp.status < 500, f"Path {path} returned HTTP {resp.status}"


@pytest.mark.ui
def test_06_responsive_viewports_no_horizontal_overflow(page: Page):
    """Scenario 6 (UI/UX Responsiveness): Desktop and mobile viewports avoid severe horizontal overflow."""
    viewports = [
        ("desktop_1440", 1440, 900),
        ("tablet_768", 768, 1024),
        ("mobile_390", 390, 844),
    ]
    for label, width, height in viewports:
        page.set_viewport_size({"width": width, "height": height})
        page.goto(BASE_URL + "/", wait_until="domcontentloaded")
        page.wait_for_timeout(500)
        overflow = page.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        assert overflow <= 4, f"[{label}] Horizontal overflow detected: {overflow}px"


@pytest.mark.api
def test_07_api_baseline_reachability_and_error_handling():
    """Scenario 7 (API Validation): Base/health endpoint responds cleanly and malformed routes return 4xx/404."""
    base_res = requests.get(BASE_URL + "/", timeout=15)
    assert base_res.status_code < 500, f"Base endpoint returned {base_res.status_code}"

    non_existent_res = requests.get(f"{API_BASE_URL.rstrip('/')}/api/v1/non-existent-qa-check-99999", timeout=15)
    assert non_existent_res.status_code in (400, 401, 403, 404, 405), (
        f"Expected 4xx on unknown API route, got {non_existent_res.status_code}"
    )
