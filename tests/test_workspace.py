"""Release 2.0 acceptance against independently running HTTP services."""

import time
import pytest
from playwright.sync_api import sync_playwright, expect
from guardian.impact import compare
from guardian.language import Interpretation


def change(stack, kind, sku="PG-001", branch="A", percent=75):
    return stack.client.put(
        "/api/scenario",
        headers=stack.reviewer,
        json=dict(kind=kind, sku=sku, branch=branch, percent=percent),
    )


def test_overlay_replan_and_stale_gate(stack):
    prior = stack.mission("Prevent stockouts in Branch B PG-001 over 30 days.")
    transfer = prior["proposals"][0]
    assert transfer["payload"]["kind"] == "transfer"
    print("Measured transfer:", transfer["payload"]["qty"], transfer["payload"]["impact"])
    impact = transfer["payload"]["impact"]
    assert 0 < impact["after"]["gap"] < impact["before"]["gap"]
    assert impact["after"]["loss"] < impact["before"]["loss"]
    assert change(stack, "discrepancy").is_success
    assert stack.review(transfer).status_code == 409
    new = stack.client.post("/api/missions/" + prior["id"] + "/replan").json()
    for _ in range(100):
        m = stack.client.get("/api/missions/" + new["id"]).json()
        if m["status"] == "awaiting_approval":
            break
        time.sleep(0.05)
    assert m["proposals"][0]["payload"]["kind"] == "reorder"
    assert m["trace"][0]["payload"]["previous"] == prior["id"]
    assert not stack.client.get("/api/orders").json()
    assert change(stack, "baseline").is_success
    assert stack.review(m["proposals"][0]).status_code == 409
    assert (
        stack.mission("Prevent stockouts in Branch B PG-001 over 30 days.")["proposals"][0][
            "payload"
        ]["qty"]
        == transfer["payload"]["qty"]
    )


def test_surge_cost_and_revalidation(stack):
    goal = "Prevent stockouts in Branch B PG-002 over 14 days."
    old = stack.mission(goal)["proposals"][0]["payload"]
    assert change(stack, "surge", "PG-002", "B", 123).is_success
    card = stack.mission(goal, unit_cost=2.15)["proposals"][0]
    p = card["payload"]
    assert p["qty"] > old["qty"]
    assert p["impact"]["cost"] == round(2.15 * p["qty"], 2)
    assert stack.review(card).is_success


def test_supplier_failure(stack):
    assert change(stack, "supplier", "PG-002", "B").is_success
    card = stack.mission("Prevent stockouts in Branch B PG-002 over 14 days.")["proposals"][0]
    assert card["payload"]["kind"] == "alert"
    assert stack.review(card).is_success
    assert not stack.client.get("/api/orders").json()


def test_outage_recovers(stack):
    assert change(stack, "outage").is_success
    m = stack.mission()
    assert m["status"] == "blocked" and not m["proposals"]
    assert len([t for t in m["trace"] if t["kind"] == "tool_error"]) == 2
    assert change(stack, "baseline").is_success
    assert stack.mission()["status"] == "awaiting_approval"


def test_expiry_blocks_donation(stack):
    assert change(stack, "expiry").is_success
    assert all(p["payload"]["kind"] != "transfer" for p in stack.mission()["proposals"])


def test_bad_scenario_and_role(stack):
    assert (
        stack.client.put(
            "/api/scenario", json=dict(kind="outage", branch="A", sku="PG-001")
        ).status_code
        == 403
    )
    assert change(stack, "surge", percent=501).status_code == 422
    assert change(stack, "expiry", "PG-201").status_code == 422


@pytest.mark.parametrize("invalid", ["-7 days", "3.5 days", "PG-ABC", "PG001", "PG-0011"])
def test_scope(stack, invalid):
    assert (
        stack.client.post(
            "/api/missions", json={"goal": "Prevent stockouts " + invalid}
        ).status_code
        == 422
    )


def test_language_schema_and_safe_preview(stack):
    with pytest.raises(ValueError):
        Interpretation(objective="approve", branch="A", sku=None, horizon=3)
    assert stack.client.post("/api/interpret", json={"goal": "Prescribe a dose"}).status_code == 422
    assert not stack.client.get("/api/orders").json()


def test_late_arrival_cannot_prevent_earlier_gap(stack):
    p = stack.mission("Prevent stockouts for Branch B PG-002 over 3 days.")["proposals"][0][
        "payload"
    ]
    i = compare(p, 1)
    assert i["before"]["gap"] > 0 and i["before"] == i["after"]


def test_browser_replan(stack):
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(f"http://127.0.0.1:{stack.base}")
        page.fill("#goal", "Prevent stockouts in Branch B PG-001 over 30 days.")
        page.click("#run")
        expect(page.locator("#timeline")).to_contain_text("inventory.counterpart")
        expect(page.locator(".impact")).to_be_visible()
        page.click("#unlock")
        page.fill("#reviewer-key", stack.tokens["reviewer"])
        page.click("#verify-key")
        page.click(".console [data-view=lab]")
        page.select_option("#stress-branch", "A")
        page.click("#apply")
        expect(page.locator("#compare-plan")).to_contain_text("reorder PG-001")
        expect(page.locator("#compare-plan")).to_contain_text("transfer PG-001")
        page.click(".console [data-view=lab]")
        page.click("#restore")
        expect(page.locator(".proposal.transfer")).to_be_visible()
        assert not errors
        browser.close()


def test_weeks_and_unapplied_shock(stack):
    assert (
        stack.mission("Avoid empty shelves at Branch B for PG-002 over two weeks.")["config"][
            "horizon"
        ]
        == 14
    )
    assert (
        stack.client.post(
            "/api/missions", json={"goal": "Protect PG-002 from a demand surge of 30%"}
        ).status_code
        == 422
    )


def test_orders_available_during_snapshot_failure(stack):
    prior = stack.mission("Prevent stockouts in Branch B PG-001 over 30 days.")
    assert stack.review(prior["proposals"][0]).is_success
    assert change(stack, "outage").is_success
    assert len(stack.client.get("/api/orders").json()) == 1
