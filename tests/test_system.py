import concurrent.futures
import json
import sqlite3
from datetime import date, timedelta
import pytest
from guardian.policy import parse_goal, project


def transfer(m):
    return next(p for p in m["proposals"] if p["payload"]["kind"] == "transfer")


def test_full_scope_and_live_calls(stack):
    m = stack.mission("Protect both branches from stockouts and expiry risks over 30 days.")
    assert m["status"] == "awaiting_approval"
    tools = [t["payload"] for t in m["trace"] if t["kind"] == "tool"]
    assert {"inventory.snapshot", "demand.forecast", "inventory.propose"} <= {
        t["name"] for t in tools
    }
    assert any(t["record_count"] == 800 for t in tools)
    assert all(t["status"] == 200 for t in tools)
    assert stack.client.get("/api/health").json()["services"]["demand"]["rows"] == 72000
    assert len(stack.client.get("/api/inventory").json()["medicines"]) == 200
    assert stack.client.get("/api/orders").json() == []


def test_approval_persists_without_physical_movement(stack):
    before = stack.client.get("/api/inventory").json()["batches"]
    p = transfer(stack.mission())
    r = stack.review(p)
    assert r.status_code == 200, r.text
    order_id = r.json()["order_id"]
    assert order_id
    after = stack.client.get("/api/inventory").json()["batches"]
    assert [b["qty"] for b in before] == [b["qty"] for b in after]
    assert sum(b["reserved"] for b in after) == p["payload"]["qty"]
    with sqlite3.connect(stack.path / "inventory.db") as c:
        assert c.execute("SELECT count(*) FROM orders WHERE id=?", (order_id,)).fetchone()[0] == 1
    assert len(stack.client.get("/api/messages").json()) == 1
    assert any(a["kind"] == "human_approved" for a in stack.client.get("/api/audit").json())


def test_rejection_cannot_later_approve(stack):
    p = transfer(stack.mission())
    assert stack.review(p, "reject").status_code == 200
    assert stack.client.get("/api/orders").json() == []
    assert stack.client.get("/api/messages").json() == []
    assert stack.review(p).status_code == 409
    assert any(a["kind"] == "human_rejected" for a in stack.client.get("/api/audit").json())


def test_agent_credential_cannot_approve(stack):
    p = transfer(stack.mission())
    assert stack.review(p, headers={}).status_code == 403
    assert (
        stack.review(p, headers={"Authorization": "Bearer " + stack.tokens["agent"]}).status_code
        == 403
    )
    assert stack.client.get("/api/orders").json() == []


def test_confirmation_required(stack):
    p = transfer(stack.mission())
    r = stack.client.post(
        "/api/proposals/" + p["id"] + "/review",
        headers=stack.reviewer,
        json={"decision": "approve", "reason": "Not confirmed", "confirm": False},
    )
    assert r.status_code == 422 and stack.client.get("/api/orders").json() == []


def test_concurrent_double_click_is_idempotent(stack):
    p = transfer(stack.mission())
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(lambda _: stack.review(p), range(2)))
    assert all(r.status_code == 200 for r in responses)
    assert len({r.json()["order_id"] for r in responses}) == 1
    assert len(stack.client.get("/api/orders").json()) == 1
    assert len(stack.client.get("/api/messages").json()) == 1


def test_changed_horizon_changes_outcome(stack):
    a = stack.mission("Prevent stockouts for Branch B PG-002 over 14 days.")
    b = stack.mission("Prevent stockouts for Branch B PG-002 over 45 days.")
    assert a["proposals"][0]["payload"]["qty"] < b["proposals"][0]["payload"]["qty"]
    assert any(t["kind"] == "replan" for t in a["trace"])


def test_expiry_objective_changes_plan_and_action(stack):
    m = stack.mission("Identify short-dated expiry surplus in Branch A PG-001 over 30 days.")
    assert m["config"]["objective"] == "expiry"
    assert transfer(m)["payload"]["source"] == "A"
    assert any(t["payload"].get("name") == "demand.counterpart" for t in m["trace"])


def test_different_cases(stack):
    a = stack.mission("Prevent stockouts for Branch B PG-002 over 14 days.")
    b = stack.mission("Identify expiry waste in Branch A PG-003 over 30 days.")
    assert any(p["payload"]["kind"] == "reorder" for p in a["proposals"])
    assert any(p["payload"]["kind"] == "alert" for p in b["proposals"])


@pytest.mark.parametrize(
    "goal",
    [
        "Prevent stockouts for Branch C over 30 days.",
        "Prevent stockouts for PG-999 over 30 days.",
        "Prevent stockouts over 0 days.",
        "Prescribe a dose for a patient.",
        "Tell me a joke.",
        "Prevent stockouts over 14 days and 30 days.",
    ],
)
def test_invalid_goals_fail_closed(stack, goal):
    r = stack.client.post("/api/missions", json={"goal": goal})
    assert r.status_code == 422
    assert stack.client.get("/api/orders").json() == []


def test_no_risk_does_not_expand_counterpart(stack):
    m = stack.mission("Prevent stockouts in Branch A PG-001 over 1 day.")
    assert m["status"] == "complete_no_action"
    assert not any(t["kind"] == "replan" for t in m["trace"])


def test_stale_inventory_blocks_approval_and_changes_result(stack):
    p = transfer(stack.mission())
    for batch in ("PG-001-A-1", "PG-001-A-2"):
        r = stack.client.patch(
            "/api/batches/" + batch, headers=stack.reviewer, json={"qty": 0, "expiry": "2026-12-22"}
        )
        assert r.status_code == 200
    assert stack.review(p).status_code == 409
    m = stack.mission()
    assert all(x["payload"]["kind"] != "transfer" for x in m["proposals"])


def test_missing_demand_never_invented(stack):
    with sqlite3.connect(stack.path / "demand.db") as c:
        c.execute("DELETE FROM daily WHERE sku='PG-001' AND branch='B'")
    m = stack.mission("Prevent stockouts in Branch B PG-001 over 30 days.")
    assert m["proposals"][0]["payload"]["kind"] == "alert"
    assert m["proposals"][0]["payload"]["evidence"]["observed_days"] == 0
    assert any(t["kind"] == "replan" for t in m["trace"])


def test_demand_outage_blocks_then_recovers(stack):
    stack.stop("demand")
    m = stack.mission()
    assert m["status"] == "blocked"
    assert any(t["kind"] == "tool_error" for t in m["trace"])
    assert stack.client.get("/api/orders").json() == []
    stack.start("demand")
    assert stack.mission()["status"] == "awaiting_approval"


def test_outage_during_approval_commits_nothing(stack):
    p = transfer(stack.mission())
    stack.stop("demand")
    assert stack.review(p).status_code == 503
    assert stack.client.get("/api/orders").json() == []
    assert stack.review(p, "reject").status_code == 200


def test_notification_outage_retries_without_duplicate_order(stack):
    p = transfer(stack.mission())
    stack.stop("notifications")
    r = stack.review(p)
    assert r.status_code == 200
    assert stack.client.get("/api/outbox").json()[0]["status"] == "pending"
    stack.start("notifications")
    assert stack.client.post("/api/outbox/retry", headers=stack.reviewer).status_code == 200
    assert stack.client.post("/api/outbox/retry", headers=stack.reviewer).json() == []
    assert len(stack.client.get("/api/messages").json()) == 1
    assert len(stack.client.get("/api/orders").json()) == 1


@pytest.mark.parametrize("flag", ["cold_chain", "regulated"])
def test_restricted_items_never_transfer(stack, flag):
    with sqlite3.connect(stack.path / "inventory.db") as c:
        c.execute("UPDATE medicines SET " + flag + "=1 WHERE sku='PG-001'")
    m = stack.mission()
    assert not any(p["payload"]["kind"] == "transfer" for p in m["proposals"])


def test_expired_batches_never_transfer(stack):
    with sqlite3.connect(stack.path / "inventory.db") as c:
        c.execute("UPDATE batches SET expiry='2026-12-01' WHERE sku='PG-001' AND branch='A'")
    m = stack.mission()
    assert not any(p["payload"]["kind"] == "transfer" for p in m["proposals"])


def test_csv_validation_atomic_and_revision_guards(stack):
    p = transfer(stack.mission())
    body = "sku,branch,day,units\nPG-001,B,2026-12-01,20\nPG-999,B,2026-12-01,2\n"
    r = stack.client.post(
        "/api/import", headers={**stack.reviewer, "Content-Type": "text/plain"}, content=body
    )
    assert r.status_code == 422
    with sqlite3.connect(stack.path / "demand.db") as c:
        assert c.execute("SELECT value FROM meta WHERE key='revision'").fetchone()[0] == "1"
    r = stack.client.post(
        "/api/import",
        headers={**stack.reviewer, "Content-Type": "text/plain"},
        content="sku,branch,day,units\nPG-001,B,2026-12-01,20\n",
    )
    assert r.status_code == 200, r.text
    assert stack.review(p).status_code == 409


def test_approval_after_service_restart_persists(stack):
    p = transfer(stack.mission())
    order = stack.review(p).json()["order_id"]
    stack.stop("inventory")
    stack.start("inventory")
    assert stack.client.get("/api/orders").json()[0]["id"] == order


def test_injected_markup_is_data(stack):
    m = stack.mission("Protect stockouts <script>alert(1)</script> PG-001 over 30 days.")
    assert m["status"] == "awaiting_approval"
    response = stack.client.get("/")
    assert "script-src 'self'" in response.headers["content-security-policy"]
    assert "textContent" in stack.client.get("/static/app.js").text


def test_fefo_excludes_expired_and_counts_shortfall():
    b = [
        {"id": "a", "qty": 10, "reserved": 0, "expiry": "2026-12-01"},
        {"id": "b", "qty": 8, "reserved": 2, "expiry": "2026-12-20"},
    ]
    r = project(b, 2, 5, "2026-12-02")
    assert r["available"] == 6 and r["shortfall_units"] == 4 and r["expired_now"] == 10


def test_unseen_goal_values_are_parsed():
    g = parse_goal("Balance Branch B for PG-157 over the next 23 days.")
    assert g["branches"] == ["B"] and g["sku"] == "PG-157" and g["horizon"] == 23


def test_distinct_missions_cannot_double_reserve(stack):
    a = transfer(stack.mission())
    b = transfer(stack.mission())
    assert stack.review(a).status_code == 200
    assert stack.review(b).status_code == 409
    assert len(stack.client.get("/api/orders").json()) == 1


def test_tampered_quantity_rejected_by_independent_policy(stack):
    p = transfer(stack.mission())
    with sqlite3.connect(stack.path / "inventory.db") as c:
        payload = json.loads(
            c.execute("SELECT payload FROM proposals WHERE id=?", (p["id"],)).fetchone()[0]
        )
        payload["qty"] += 100
        c.execute("UPDATE proposals SET payload=? WHERE id=?", (json.dumps(payload), p["id"]))
    assert stack.review(p).status_code == 409
    assert stack.client.get("/api/orders").json() == []


def test_expired_approval_window(stack):
    p = transfer(stack.mission())
    with sqlite3.connect(stack.path / "inventory.db") as c:
        c.execute("UPDATE proposals SET created='2020-01-01T00:00:00+00:00' WHERE id=?", (p["id"],))
    assert stack.review(p).status_code == 409


def test_changed_csv_alters_computed_quantity(stack):
    a = stack.mission("Prevent stockouts for Branch B PG-002 over 23 days.")
    original = a["proposals"][0]["payload"]["qty"]
    days = [date(2026, 12, 2) - timedelta(days=i) for i in range(1, 29)]
    content = "sku,branch,day,units\n" + "".join(f"PG-002,B,{d},20\n" for d in days)
    assert (
        stack.client.post(
            "/api/import", content=content, headers={**stack.reviewer, "Content-Type": "text/plain"}
        ).status_code
        == 200
    )
    b = stack.mission("Prevent stockouts for Branch B PG-002 over 23 days.")
    assert b["proposals"][0]["payload"]["qty"] > original


def test_seed_is_reproducible(stack):
    before = stack.client.get("/api/inventory").json()
    stack.reset()
    after = stack.client.get("/api/inventory").json()
    assert before == after


def test_unseen_sku_horizon_runs_real_services(stack):
    m = stack.mission("Balance Branch B for PG-157 over the next 23 days.")
    assert m["status"] in ("awaiting_approval", "complete_no_action")
    assert m["config"]["sku"] == "PG-157"
    assert any(
        t["kind"] == "tool" and t["payload"]["name"] == "demand.forecast" for t in m["trace"]
    )


def test_slow_tool_times_out_safely(stack):
    import threading
    import time
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    class SlowHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            time.sleep(6)
            try:
                self.send_response(503)
                self.end_headers()
            except OSError:
                pass

        def log_message(self, *_):
            pass

    stack.stop("demand")
    server = ThreadingHTTPServer(("127.0.0.1", stack.base + 2), SlowHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        started = time.perf_counter()
        m = stack.mission()
        assert m["status"] == "blocked"
        assert 7 <= time.perf_counter() - started < 15
        assert stack.client.get("/api/orders").json() == []
        assert any(t["payload"].get("error") == "ReadTimeout" for t in m["trace"])
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
