"""Real browser end-to-end test. The reviewer click is automated test input."""

from playwright.sync_api import sync_playwright, expect


def exercise_browser(stack, output=None, record=False):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        settings = {"viewport": {"width": 1440, "height": 1000}}
        if record:
            settings.update(
                record_video_dir=str(output), record_video_size={"width": 1440, "height": 1000}
            )
        context = browser.new_context(**settings)
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"http://127.0.0.1:{stack.base}")
        expect(page.locator("#health-count")).to_have_text("3 / 3")
        if record:
            page.evaluate(
                """() => {const d=document.createElement('div'); d.id='recording-label'; d.textContent='AUTOMATED ACCEPTANCE RECORDING | Real application + HTTP services | Reviewer clicks simulated by test driver'; d.style='position:fixed;bottom:0;left:0;right:0;background:#162e37;color:white;text-align:center;padding:10px;z-index:99999;font-size:12px';document.body.append(d)}"""
            )

        def pause(seconds=3):
            if record:
                page.wait_for_timeout(seconds * 1000)

        pause(4)
        page.get_by_role("button", name="Stock imbalance / PG-001").click()
        pause(3)
        page.get_by_role("button", name="Investigate & prepare review").click()
        expect(page.locator("#mission-state")).to_have_text("AWAITING_APPROVAL", timeout=20000)
        assert stack.client.get("/api/orders").json() == []
        if output:
            page.screenshot(path=str(output / "dashboard.png"), full_page=True)
        page.locator("#mission-title").scroll_into_view_if_needed()
        pause(8)
        card = page.locator(".proposal").filter(
            has=page.get_by_role("heading", name="TRANSFER · PG-001 A → B")
        )
        expect(card).to_have_count(1)
        card.scroll_into_view_if_needed()
        pause(5)
        card.locator("summary").click()
        pause(6)
        card.locator("summary").click()
        page.get_by_role("button", name="Unlock reviewer", exact=True).click()
        page.locator("#reviewer-key").fill(stack.tokens["reviewer"])
        # Password field masks the ephemeral key; it is never placed in the recording text.
        page.locator("#key-form").get_by_role("button", name="Unlock", exact=True).click()
        card.get_by_role("button", name="Approve administrative order").click()
        pause(4)
        page.locator("#review-reason").fill(
            "Automated test reviewer: verified evidence and synthetic transfer constraints."
        )
        page.locator("#confirm-decision").check()
        pause(4)
        page.get_by_role("button", name="Confirm decision", exact=True).click()
        expect(page.locator("#status")).to_contain_text("Approved order persisted", timeout=15000)
        page.locator('[data-view="orders"]').click()
        expect(page.locator("#orders")).to_contain_text("approved_administrative")
        expect(page.locator("#outbox")).to_contain_text("delivered_local_inbox")
        pause(8)
        if output:
            page.screenshot(path=str(output / "orders.png"), full_page=True)
        page.locator('[data-view="mission"]').click()
        page.get_by_role("button", name="14-day shortage / PG-002").click()
        page.get_by_role("button", name="Investigate & prepare review").click()
        expect(page.locator("#mission-state")).to_have_text("AWAITING_APPROVAL", timeout=15000)
        page.get_by_role("button", name="Reject", exact=True).first.click()
        pause(3)
        page.locator("#review-reason").fill(
            "Automated test reviewer: reject this administrative request."
        )
        page.locator("#confirm-decision").check()
        page.get_by_role("button", name="Confirm decision", exact=True).click()
        expect(page.locator("#status")).to_contain_text("rejected")
        assert len(stack.client.get("/api/orders").json()) == 1
        page.locator('[data-view="audit"]').click()
        expect(page.locator("#audit")).to_contain_text("human_rejected")
        pause(7)
        page.locator('[data-view="mission"]').click()
        page.locator("#goal").fill("Prevent stockouts for Branch C over 30 days.")
        page.get_by_role("button", name="Investigate & prepare review").click()
        expect(page.locator("#status")).to_contain_text("Only Branch A and Branch B")
        pause(4)
        # Responsive smoke check against horizontal overflow.
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
            "Mobile horizontal overflow"
        )
        if output:
            page.screenshot(path=str(output / "mobile.png"), full_page=True)
        assert errors == [], errors
        video_path = page.video.path() if record else None
        context.close()
        browser.close()
        return video_path


def test_real_browser_approval_rejection_and_mobile(stack):
    exercise_browser(stack)
