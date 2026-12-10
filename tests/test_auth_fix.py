"""Regression checks for immediate reviewer verification and safe diagnostics."""

import json
import subprocess
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect


def test_verification_is_read_only_and_role_protected(stack):
    before = stack.client.get("/api/audit").json()
    assert stack.client.get("/api/auth/reviewer").status_code == 403
    assert (
        stack.client.get(
            "/api/auth/reviewer", headers={"Authorization": "Bearer wrong"}
        ).status_code
        == 403
    )
    assert (
        stack.client.get(
            "/api/auth/reviewer", headers={"Authorization": "Bearer " + stack.tokens["agent"]}
        ).status_code
        == 403
    )
    result = stack.client.get("/api/auth/reviewer", headers=stack.reviewer)
    assert result.status_code == 200 and result.json()["authenticated"] is True
    assert stack.client.get("/api/orders").json() == []
    assert stack.client.get("/api/audit").json() == before


def test_browser_invalid_key_stays_open_and_correct_trimmed_key_verifies(stack):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        page = browser.new_page()
        page.goto(f"http://127.0.0.1:{stack.base}")
        page.get_by_role("button", name="Unlock reviewer", exact=True).click()
        page.locator("#reviewer-key").fill("saved-password")
        page.locator("#verify-key").click()
        expect(page.locator("#key-error")).to_contain_text("complete generated key")
        expect(page.locator("#key-dialog")).to_be_visible()
        page.locator("#reviewer-key").fill("x" * 43)
        page.locator("#verify-key").click()
        expect(page.locator("#key-error")).to_contain_text("does not match")
        expect(page.locator("#key-dialog")).to_be_visible()
        expect(page.locator("#reviewer-state")).to_contain_text("locked")
        page.locator("#reviewer-key").fill("  " + stack.tokens["reviewer"] + "  ")
        page.locator("#verify-key").click()
        expect(page.locator("#key-dialog")).not_to_be_visible()
        expect(page.locator("#reviewer-state")).to_contain_text("verified by the server")
        assert page.locator("#reviewer-key").input_value() == ""
        assert stack.client.get("/api/orders").json() == []
        page.reload()
        expect(page.locator("#reviewer-state")).to_contain_text("Read-only")
        browser.close()


def test_verification_service_outage_fails_closed(stack):
    stack.stop("inventory")
    result = stack.client.get("/api/auth/reviewer", headers=stack.reviewer)
    assert result.status_code == 503


def test_auth_diagnostic_no_secrets_and_no_write(stack):
    (stack.path / "credentials.json").write_text(json.dumps(stack.tokens))
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-m", "guardian.auth_check"],
        cwd=root,
        env=stack.env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout
    assert "INVENTORY: OK" in result.stdout and "DASHBOARD: OK" in result.stdout
    assert all(value not in result.stdout + result.stderr for value in stack.tokens.values())
    assert stack.client.get("/api/orders").json() == []
    # A stale credential file is diagnosed, not silently regenerated or accepted.
    (stack.path / "credentials.json").write_text(json.dumps({"reviewer": "wrong"}))
    result = subprocess.run(
        [sys.executable, "-m", "guardian.auth_check"],
        cwd=root,
        env=stack.env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1 and "KEY_MISMATCH" in result.stdout
    assert json.loads((stack.path / "credentials.json").read_text())["reviewer"] == "wrong"
