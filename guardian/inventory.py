"""Independent SQL-backed inventory, approval, reservation and order service."""

import json
import os
from datetime import datetime, timezone
import httpx
from fastapi import FastAPI, Depends, HTTPException, Query
from pydantic import BaseModel, Field, ConfigDict
from typing import Literal
from .common import (
    evidence_write_lock,
    db,
    rows,
    metadata,
    agent_auth,
    reviewer_auth,
    uid,
    now,
    event,
    canonical,
    DEMAND,
    NOTIFY,
)
from .policy import analyze
from .scenarios import Scenario, overlay

app = FastAPI(title="PHARMA GUARDIAN Inventory / Approval Service", version="2.0.0")


def snapshot(c, branch=None, sku=None):
    query = "SELECT * FROM batches WHERE 1=1"
    params = []
    if branch:
        query += " AND branch=?"
        params.append(branch)
    if sku:
        query += " AND sku=?"
        params.append(sku)
    meds = rows(
        c, "SELECT * FROM medicines" + (" WHERE sku=?" if sku else ""), (sku,) if sku else ()
    )
    if sku and not meds:
        raise HTTPException(404, "Unknown SKU")
    orders = rows(c, "SELECT * FROM orders")
    for o in orders:
        o["payload"] = json.loads(o["payload"])
    result = overlay(
        {
            "meta": metadata(c),
            "medicines": meds,
            "branches": rows(c, "SELECT * FROM branches"),
            "batches": rows(c, query, params),
            "orders": orders,
        }
    )
    if (result["scenario"] or {}).get("kind") == "outage":
        raise HTTPException(503, "Scenario lab: inventory reads suspended. Restore baseline.")
    return result


@app.get("/health")
def health():
    with db("inventory") as c:
        return {
            "service": "inventory",
            "skus": c.execute("SELECT COUNT(*) FROM medicines").fetchone()[0],
            **metadata(c),
        }


@app.get("/auth/reviewer", dependencies=[Depends(reviewer_auth)])
def verify_reviewer():
    """Check the supplied credential without reading secrets or changing any record."""
    return {"authenticated": True, "reviewer": "demo-pharmacist", "version": "2.0.0"}


@app.get("/snapshot")
def get_snapshot(branch: str | None = Query(None, pattern="^[AB]$"), sku: str | None = None):
    with db("inventory") as c:
        return snapshot(c, branch, sku)


class ProposalCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mission_id: str = Field(min_length=5, max_length=100)
    proposal: dict
    config: dict
    inventory_revision: str
    demand_revision: str


@app.post("/proposals", dependencies=[Depends(agent_auth)])
def create_proposal(body: ProposalCreate):
    p = body.proposal
    if p.get("kind") not in ("transfer", "reorder", "alert") or p.get("destination") not in (
        "A",
        "B",
    ):
        raise HTTPException(422, "Invalid proposal")
    payload = {
        **p,
        "config": body.config,
        "inventory_revision": body.inventory_revision,
        "demand_revision": body.demand_revision,
    }
    with db("inventory", write=True) as c:
        if metadata(c)["revision"] != body.inventory_revision:
            raise HTTPException(409, "Inventory changed during planning; rerun mission.")
        ident = uid("prop")
        c.execute(
            "INSERT INTO proposals(id,mission_id,payload,status,created) VALUES(?,?,?,?,?)",
            (ident, body.mission_id, canonical(payload), "pending", now()),
        )
        event(c, "proposal_created", ident, {"mission_id": body.mission_id, "kind": p["kind"]})
    return {"id": ident, "status": "pending", **payload}


@app.get("/proposals")
def list_proposals(mission_id: str | None = None):
    with db("inventory") as c:
        result = rows(
            c,
            "SELECT * FROM proposals"
            + (" WHERE mission_id=?" if mission_id else "")
            + " ORDER BY created DESC",
            (mission_id,) if mission_id else (),
        )
        revision = metadata(c)["revision"]
        for r in result:
            r["payload"] = json.loads(r["payload"])
            r["stale"] = r["status"] == "pending" and r["payload"]["inventory_revision"] != revision
        return result


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Literal["approve", "reject"]
    reason: str = Field(min_length=3, max_length=500)
    confirm: bool


@app.post("/proposals/{proposal_id}/review", dependencies=[Depends(reviewer_auth)])
@evidence_write_lock
def review(proposal_id: str, body: Review):
    if not body.confirm:
        raise HTTPException(422, "Explicit reviewer confirmation required")
    # Fast idempotent read. Reject never depends on upstream service availability.
    with db("inventory") as c:
        row = c.execute("SELECT * FROM proposals WHERE id=?", (proposal_id,)).fetchone()
        if row is None:
            raise HTTPException(404, "Proposal not found")
        p = json.loads(row["payload"])
        desired = "approved" if body.decision == "approve" else "rejected"
        if row["status"] != "pending":
            if row["status"] != desired:
                raise HTTPException(409, "Decision is final; create a new mission.")
            return {
                "id": proposal_id,
                "status": row["status"],
                "order_id": row["order_id"],
                "idempotent": True,
            }
    forecasts = {}
    if body.decision == "approve":
        if (
            datetime.now(timezone.utc) - datetime.fromisoformat(row["created"])
        ).total_seconds() > 1800:
            raise HTTPException(409, "Proposal expired after 30 minutes. Rerun mission.")
        try:
            with httpx.Client(timeout=4, trust_env=False) as client:
                for branch in ("A", "B"):
                    r = client.get(
                        DEMAND + "/forecast",
                        params={
                            "branch": branch,
                            "skus": p["sku"],
                            "horizon": p["config"]["horizon"],
                        },
                    )
                    r.raise_for_status()
                    f = r.json()
                    if f["meta"]["revision"] != p["demand_revision"]:
                        raise HTTPException(409, "Demand changed; rerun mission before approval.")
                    for item in f["items"]:
                        forecasts[(item["sku"], branch)] = item
        except httpx.HTTPError as exc:
            raise HTTPException(503, "Demand revalidation unavailable; no order created.") from exc
    order_id = None
    with db("inventory", write=True) as c:
        row = c.execute("SELECT * FROM proposals WHERE id=?", (proposal_id,)).fetchone()
        if row["status"] != "pending":
            if row["status"] != desired:
                raise HTTPException(409, "Decision conflict")
            return {
                "id": proposal_id,
                "status": row["status"],
                "order_id": row["order_id"],
                "idempotent": True,
            }
        if body.decision == "approve":
            current = snapshot(c, sku=p["sku"])
            if current["meta"]["revision"] != p["inventory_revision"]:
                raise HTTPException(409, "Inventory or outstanding orders changed. Rerun mission.")
            valid = analyze(p["sku"], current, forecasts, p["config"])
            fields = ("kind", "sku", "source", "destination", "qty", "allocations")
            if not any(all(v[k] == p[k] for k in fields) for v in valid):
                raise HTTPException(409, "Policy revalidation failed; no order created.")
            if p["kind"] != "alert":
                order_id = uid("ord")
                c.execute(
                    "INSERT INTO orders VALUES(?,?,?,?,?,?)",
                    (
                        order_id,
                        proposal_id,
                        canonical(p),
                        "approved_administrative",
                        now(),
                        "demo-pharmacist",
                    ),
                )
                for allocation in p["allocations"]:
                    result = c.execute(
                        "UPDATE batches SET reserved=reserved+? WHERE id=? AND qty-reserved>=?",
                        (allocation["qty"], allocation["batch_id"], allocation["qty"]),
                    )
                    if result.rowcount != 1:
                        raise HTTPException(409, "Batch reservation conflict")
                c.execute("UPDATE meta SET value=CAST(value AS INTEGER)+1 WHERE key='revision'")
                c.execute(
                    "INSERT INTO outbox(order_id,payload) VALUES(?,?)",
                    (
                        order_id,
                        canonical(
                            {
                                "order_id": order_id,
                                "kind": p["kind"],
                                "sku": p["sku"],
                                "qty": p["qty"],
                                "destination": p["destination"],
                                "synthetic": True,
                            }
                        ),
                    ),
                )
                event(
                    c,
                    "order_committed",
                    order_id,
                    {"proposal_id": proposal_id, "physical_stock_changed": False},
                )
        c.execute(
            "UPDATE proposals SET status=?,decision_at=?,reviewer=?,reason=?,order_id=? WHERE id=?",
            (desired, now(), "demo-pharmacist", body.reason, order_id, proposal_id),
        )
        event(
            c,
            "human_" + desired,
            proposal_id,
            {"reviewer": "demo-pharmacist", "reason": body.reason, "order_id": order_id},
        )
    delivery = flush_outbox() if order_id else None
    return {
        "id": proposal_id,
        "status": desired,
        "order_id": order_id,
        "notification": delivery,
        "physical_stock_changed": False,
    }


def flush_outbox():
    with db("inventory") as c:
        pending = rows(c, "SELECT * FROM outbox WHERE status='pending'")
    result = []
    for message in pending:
        try:
            with httpx.Client(timeout=3, trust_env=False) as client:
                r = client.post(
                    NOTIFY + "/messages",
                    json=json.loads(message["payload"]),
                    headers={"Authorization": "Bearer " + os.environ.get("PG_NOTIFY_TOKEN", "")},
                )
                r.raise_for_status()
            status = "delivered_local_inbox"
            error = None
        except httpx.HTTPError:
            status = "pending"
            error = "Notification service unavailable; durable outbox retained."
        with db("inventory", write=True) as c:
            c.execute(
                "UPDATE outbox SET status=?,attempts=attempts+1,last_error=? WHERE order_id=?",
                (status, error, message["order_id"]),
            )
            event(c, "notification_attempt", message["order_id"], {"status": status})
        result.append({"order_id": message["order_id"], "status": status})
    return result


@app.post("/outbox/retry", dependencies=[Depends(reviewer_auth)])
def retry_notifications():
    return flush_outbox()


@app.get("/orders")
def orders():
    with db("inventory") as c:
        result = rows(c, "SELECT * FROM orders ORDER BY created DESC")
        for row in result:
            row["payload"] = json.loads(row["payload"])
        return result


@app.get("/audit")
def audit():
    with db("inventory") as c:
        result = rows(c, "SELECT * FROM audit ORDER BY at DESC LIMIT 1000")
        for r in result:
            r["payload"] = json.loads(r["payload"])
        return result


@app.get("/outbox")
def outbox():
    with db("inventory") as c:
        return rows(c, "SELECT * FROM outbox")


class BatchEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    qty: int = Field(ge=0, le=100000)
    expiry: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


@app.patch("/batches/{batch_id}", dependencies=[Depends(reviewer_auth)])
def edit_batch(batch_id: str, body: BatchEdit):
    from datetime import date

    try:
        date.fromisoformat(body.expiry)
    except ValueError as exc:
        raise HTTPException(422, "Invalid calendar date") from exc
    with db("inventory", write=True) as c:
        previous = c.execute("SELECT * FROM batches WHERE id=?", (batch_id,)).fetchone()
        if not previous:
            raise HTTPException(404, "Batch not found")
        if body.qty < previous["reserved"]:
            raise HTTPException(409, "Quantity below reserved units")
        c.execute("UPDATE batches SET qty=?,expiry=? WHERE id=?", (body.qty, body.expiry, batch_id))
        c.execute("UPDATE meta SET value=CAST(value AS INTEGER)+1 WHERE key='revision'")
        event(
            c,
            "synthetic_batch_edited",
            batch_id,
            {"before": dict(previous), "after": body.model_dump()},
        )
    return {"updated": batch_id, "synthetic": True}


@app.put("/scenario", dependencies=[Depends(reviewer_auth)])
@evidence_write_lock
def set_scenario(body: Scenario):
    scenario = None if body.kind == "baseline" else body.model_dump()
    with db("inventory", write=True) as c:
        c.execute(
            "INSERT OR REPLACE INTO meta(key,value) VALUES('scenario',?)", (canonical(scenario),)
        )
        c.execute("UPDATE meta SET value=CAST(value AS INTEGER)+1 WHERE key='revision'")
        revision = metadata(c)["revision"]
        event(
            c, "scenario_changed", revision, {"scenario": scenario, "reviewer": "demo-pharmacist"}
        )
        return {"scenario": scenario, "revision": revision}
