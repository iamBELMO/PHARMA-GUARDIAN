"""Goal-directed controller with real HTTP tools and persisted execution trace."""

import asyncio
import os
import time
from .common import db, canonical, now, INVENTORY, DEMAND
from .policy import analyze
from .impact import compare
import httpx


def trace(mission_id, kind, payload):
    with db("agent", write=True) as c:
        c.execute(
            "INSERT INTO trace(mission_id,at,kind,payload) VALUES(?,?,?,?)",
            (mission_id, now(), kind, canonical(payload)),
        )


def state(mission_id, status, error=None):
    with db("agent", write=True) as c:
        c.execute("UPDATE missions SET status=?,error=? WHERE id=?", (status, error, mission_id))


class ToolFailure(Exception):
    pass


class Controller:
    def __init__(self, mission_id):
        self.id = mission_id

    async def call(self, client, name, url, params=None, payload=None):
        started = time.perf_counter()
        for attempt in range(1, 3):
            try:
                if payload is None:
                    response = await client.get(url, params=params)
                else:
                    response = await client.post(
                        url,
                        json=payload,
                        headers={"Authorization": "Bearer " + os.environ.get("PG_AGENT_TOKEN", "")},
                    )
                response.raise_for_status()
                result = response.json()
                trace(
                    self.id,
                    "tool",
                    {
                        "name": name,
                        "method": "GET" if payload is None else "POST",
                        "url": url,
                        "arguments": (params or {})
                        if payload is None
                        else {
                            "mission_id": self.id,
                            "kind": payload["proposal"]["kind"],
                            "sku": payload["proposal"]["sku"],
                        },
                        "status": response.status_code,
                        "attempt": attempt,
                        "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                        "record_count": len(result.get("items", result.get("batches", []))),
                        "source_rows": result.get("source_rows"),
                        "revision": result.get("meta", {}).get("revision"),
                    },
                )
                return result
            except (httpx.HTTPError, ValueError) as exc:
                trace(
                    self.id,
                    "tool_error",
                    {
                        "name": name,
                        "url": url,
                        "attempt": attempt,
                        "duration_ms": round((time.perf_counter() - started) * 1000, 2),
                        "error": type(exc).__name__,
                    },
                )
                # Retry safe reads only. Never blindly retry a proposal write.
                if payload is not None or attempt == 2:
                    raise ToolFailure(
                        f"{name} unavailable or returned an error. No action authorized; retry as a new mission."
                    ) from exc
                await asyncio.sleep(0.2)

    async def run(self, config):
        try:
            state(self.id, "investigating")
            trace(
                self.id,
                "plan",
                {
                    "objective": config["objective"],
                    "horizon": config["horizon"],
                    "branches": config["branches"],
                    "steps": [
                        "Inspect selected inventory",
                        "Select demand evidence from observed SKUs",
                        "Expand to counterpart branch only if risk or imbalance warrants it",
                        "Compare constrained actions",
                        "Request pharmacist review",
                    ],
                },
            )
            async with httpx.AsyncClient(timeout=4, trust_env=False) as client:
                params = {"sku": config["sku"]} if config["sku"] else {}
                if len(config["branches"]) == 1:
                    params["branch"] = config["branches"][0]
                stock = await self.call(
                    client, "inventory.snapshot", INVENTORY + "/snapshot", params
                )
                if stock.get("scenario"):
                    trace(self.id, "scenario", stock["scenario"])
                skus = [m["sku"] for m in stock["medicines"]]
                forecasts = {}
                demand_revision = None
                for branch in config["branches"]:
                    f = await self.call(
                        client,
                        "demand.forecast",
                        DEMAND + "/forecast",
                        {"branch": branch, "skus": ",".join(skus), "horizon": config["horizon"]},
                    )
                    if demand_revision and f["meta"]["revision"] != demand_revision:
                        raise ToolFailure("Demand changed during planning; rerun.")
                    demand_revision = f["meta"]["revision"]
                    for item in f["items"]:
                        forecasts[(item["sku"], branch)] = item
                preliminary = []
                for sku in skus:
                    preliminary += analyze(sku, stock, forecasts, config)
                # Evidence-dependent branch expansion, not a canned sequence.
                needs_other = (
                    bool(
                        [
                            p
                            for p in preliminary
                            if p["kind"] != "alert"
                            or p["evidence"].get("risk", {}).get("expiry_loss_units", 0) > 0
                        ]
                    )
                    or config["objective"] == "balance"
                )
                if len(config["branches"]) == 1 and needs_other:
                    other = "B" if config["branches"][0] == "A" else "A"
                    trace(
                        self.id,
                        "replan",
                        {
                            "reason": "Observed risk requires cross-branch feasibility evidence.",
                            "add": ["inventory.counterpart", "demand.counterpart"],
                            "branch": other,
                        },
                    )
                    expanded = await self.call(
                        client,
                        "inventory.counterpart",
                        INVENTORY + "/snapshot",
                        {"sku": config["sku"]} if config["sku"] else {},
                    )
                    if expanded["meta"]["revision"] != stock["meta"]["revision"]:
                        raise ToolFailure("Inventory changed during planning; rerun.")
                    stock = expanded
                    f = await self.call(
                        client,
                        "demand.counterpart",
                        DEMAND + "/forecast",
                        {"branch": other, "skus": ",".join(skus), "horizon": config["horizon"]},
                    )
                    if f["meta"]["revision"] != demand_revision:
                        raise ToolFailure("Demand changed during planning; rerun.")
                    for item in f["items"]:
                        forecasts[(item["sku"], other)] = item
                candidates = []
                for sku in skus:
                    candidates += analyze(sku, stock, forecasts, config)
                candidates.sort(key=lambda p: (-p["priority"], p["sku"], p["destination"]))
                chosen = []
                seen = set()
                for p in candidates:
                    key = (p["kind"], p["sku"], p["destination"])
                    if key not in seen:
                        chosen.append(p)
                        seen.add(key)
                    if len(chosen) == config["limit"]:
                        break
                trace(
                    self.id,
                    "assessment",
                    {
                        "evaluated_skus": len(skus),
                        "candidate_count": len(candidates),
                        "selected_count": len(chosen),
                        "selection": "Highest urgency, then stable SKU/branch tie-break; maximum three review cards.",
                    },
                )
                if any(p["evidence"].get("required_days") for p in chosen):
                    trace(
                        self.id,
                        "replan",
                        {
                            "reason": "Missing demand evidence; replaced inventory order with data-quality alert. Import complete history before replanning."
                        },
                    )
                for p in chosen:
                    p["impact"] = compare(p, config.get("unit_cost", 1.0))
                    created = await self.call(
                        client,
                        "inventory.propose",
                        INVENTORY + "/proposals",
                        payload={
                            "mission_id": self.id,
                            "proposal": p,
                            "config": config,
                            "inventory_revision": stock["meta"]["revision"],
                            "demand_revision": demand_revision,
                        },
                    )
                    trace(
                        self.id,
                        "approval_gate",
                        {
                            "proposal_id": created["id"],
                            "status": "pending",
                            "message": "Agent has no reviewer credential. Human decision required.",
                        },
                    )
                state(self.id, "awaiting_approval" if chosen else "complete_no_action")
                if not chosen:
                    trace(
                        self.id,
                        "result",
                        {
                            "message": "No actionable risk found for this objective and horizon. No order created."
                        },
                    )
        except ToolFailure as exc:
            state(self.id, "blocked", str(exc))
            trace(self.id, "blocked", {"message": str(exc)})
        except Exception as exc:
            state(self.id, "failed", "Unexpected execution error; inspect service logs.")
            trace(self.id, "error", {"type": type(exc).__name__})
            import logging

            logging.exception("Mission %s failed", self.id)
