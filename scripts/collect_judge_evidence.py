"""Collect reproducible judge evidence through real services and isolated data.

Requires requirements-dev.txt. Review operations are automated tests, never
represented as a human-operated submission recording. No credentials are exported.
"""

import json
import platform
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from conftest import Stack  # noqa: E402


def main():
    report = {
        "release": "2.0.0",
        "platform": platform.platform(),
        "simulation_date": "2026-12-02",
        "review_mode": "Automated acceptance; not a human decision recording",
        "cases": [],
    }
    with tempfile.TemporaryDirectory(prefix="pg-judge-") as tmp:
        stack = Stack(Path(tmp))
        stack.reset()
        try:
            for service in ("inventory", "demand", "notifications", "api"):
                stack.start(service)
            goals = [
                ("no-risk", "Prevent stockouts in Branch A PG-001 over 1 day."),
                ("short-horizon", "Prevent stockouts in Branch B PG-002 over 14 days."),
                ("long-horizon", "Prevent stockouts in Branch B PG-002 over 45 days."),
                ("non-fixture", "Prevent stockouts in Branch B PG-157 over 23 days."),
                ("expiry", "Identify expiry waste in Branch A PG-003 over 30 days."),
                ("transfer", "Protect both branches from stockouts and expiry for PG-001 over 30 days."),
            ]
            for label, goal in goals:
                started = time.perf_counter()
                mission = stack.mission(goal)
                assert mission["status"] in ("awaiting_approval", "complete_no_action"), mission
                report["cases"].append({
                    "case": label,
                    "goal": goal,
                    "elapsed_seconds": round(time.perf_counter() - started, 3),
                    "mission": mission,
                })
            assert stack.client.get("/api/orders").json() == []
            cases = {c["case"]: c["mission"] for c in report["cases"]}
            assert cases["no-risk"]["status"] == "complete_no_action"
            assert not any(t["kind"] == "replan" for t in cases["no-risk"]["trace"])
            short = cases["short-horizon"]["proposals"][0]["payload"]["qty"]
            long = cases["long-horizon"]["proposals"][0]["payload"]["qty"]
            assert long > short
            proposal = next(p for p in cases["transfer"]["proposals"] if p["payload"]["kind"] == "transfer")
            unauthorized = stack.review(proposal, headers={"Authorization": "Bearer " + stack.tokens["agent"]})
            assert unauthorized.status_code == 403
            assert stack.client.get("/api/orders").json() == []
            approved = stack.review(proposal)
            assert approved.status_code == 200, approved.text
            repeated = stack.review(proposal)
            assert repeated.json()["order_id"] == approved.json()["order_id"]
            reject_mission = stack.mission("Prevent stockouts in Branch B PG-002 over 14 days.")
            rejected = stack.review(reject_mission["proposals"][0], decision="reject")
            assert rejected.status_code == 200
            invalid = stack.client.post("/api/missions", json={"goal": "Prevent stockouts in Branch C over 30 days."})
            assert invalid.status_code == 422
            orders = stack.client.get("/api/orders").json()
            messages = stack.client.get("/api/messages").json()
            assert len(orders) == len(messages) == 1
            stack.stop("inventory")
            stack.start("inventory")
            assert stack.client.get("/api/orders").json()[0]["id"] == orders[0]["id"]
            report["verification"] = {
                "orders_before_approval": 0,
                "agent_approval_http": unauthorized.status_code,
                "horizon_quantities": {"14_days": short, "45_days": long},
                "approved_order_id": approved.json()["order_id"],
                "duplicate_approval_same_id": True,
                "rejection_http": rejected.status_code,
                "invalid_branch_http": invalid.status_code,
                "orders_after_approval_and_rejection": len(orders),
                "notification_messages": len(messages),
                "order_survives_inventory_restart": True,
            }
            report["orders"] = orders
            report["messages"] = messages
            report["audit"] = stack.client.get("/api/audit").json()
            assert {"human_approved", "human_rejected", "order_committed"} <= {x["kind"] for x in report["audit"]}
            report["result"] = "PASS"
            destination = ROOT / "evidence/judge_acceptance.json"
            destination.write_text(json.dumps(report, indent=2))
            print(json.dumps(report["verification"], indent=2))
        finally:
            for service in list(stack.procs):
                stack.stop(service)
            stack.client.close()
            for log in stack.logs:
                log.close()


if __name__ == "__main__":
    main()
