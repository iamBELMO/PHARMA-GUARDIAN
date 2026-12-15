"""Same-origin dashboard API; review credentials are supplied only by the human."""

import asyncio
import json
from contextlib import asynccontextmanager
from typing import Literal
import httpx
from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict
from .common import ROOT, db, rows, uid, now, canonical, INVENTORY, DEMAND, NOTIFY
from .policy import parse_goal
from .agent import Controller, trace
from .scenarios import Scenario
from .language import interpret

TASKS = set()


@asynccontextmanager
async def lifespan(app):
    with db("agent", write=True) as c:
        c.execute(
            "UPDATE missions SET status='interrupted',error='Server restarted. Inspect any proposals then rerun.' WHERE status IN ('queued','investigating')"
        )
    yield
    for task in TASKS:
        task.cancel()
    if TASKS:
        await asyncio.gather(*TASKS, return_exceptions=True)


app = FastAPI(title="PHARMA GUARDIAN Mission API", version="2.0.0", lifespan=lifespan)


@app.middleware("http")
async def security(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


async def upstream(method, url, authorization=None, **kwargs):
    try:
        async with httpx.AsyncClient(timeout=15, trust_env=False) as client:
            response = await client.request(
                method,
                url,
                headers={"Authorization": authorization} if authorization else {},
                **kwargs,
            )
        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", "Upstream rejected request")
            except ValueError:
                detail = "Upstream rejected request"
            raise HTTPException(response.status_code, detail)
        return response.json()
    except httpx.HTTPError as exc:
        raise HTTPException(
            503, "Service unavailable; no approval inferred. Check service health."
        ) from exc


@app.get("/api/auth/reviewer")
async def verify_reviewer(authorization: str | None = Header(None)):
    """Forward the human-supplied credential; never load it from disk here."""
    return await upstream("GET", INVENTORY + "/auth/reviewer", authorization)


@app.get("/api/health")
async def health():
    statuses = {}
    for name, url in [("inventory", INVENTORY), ("demand", DEMAND), ("notifications", NOTIFY)]:
        try:
            statuses[name] = await upstream("GET", url + "/health")
        except HTTPException:
            statuses[name] = {"status": "unavailable"}
    return {"service": "orchestrator", "services": statuses, "synthetic": True}


class Mission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    goal: str = Field(min_length=5, max_length=1000)
    unit_cost: float = Field(1.0, ge=0, le=10000, allow_inf_nan=False)
    horizon: int | None = Field(None, ge=1, le=90)
    branch: Literal["A", "B"] | None = None
    sku: str | None = Field(None, max_length=20)
    objective: Literal["protect", "stockout", "expiry", "balance"] | None = None


@app.post("/api/missions", status_code=202)
async def mission(body: Mission):
    if len(TASKS) >= 4:
        raise HTTPException(429, "Four active missions; wait for completion.")
    try:
        config = parse_goal(body.goal, body.horizon, body.branch, body.sku, body.objective)
        config["unit_cost"] = body.unit_cost
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    ident = uid("mission")
    with db("agent", write=True) as c:
        c.execute(
            "INSERT INTO missions VALUES(?,?,?,?,?,NULL)",
            (ident, body.goal, canonical(config), "queued", now()),
        )
    task = asyncio.create_task(Controller(ident).run(config))
    TASKS.add(task)
    task.add_done_callback(TASKS.discard)
    return {"id": ident, "config": config, "status": "queued"}


@app.get("/api/missions")
def list_missions():
    with db("agent") as c:
        return rows(c, "SELECT * FROM missions ORDER BY created DESC LIMIT 100")


@app.get("/api/missions/{ident}")
async def get_mission(ident: str):
    with db("agent") as c:
        row = c.execute("SELECT * FROM missions WHERE id=?", (ident,)).fetchone()
        if not row:
            raise HTTPException(404, "Mission not found")
        result = dict(row)
        result["config"] = json.loads(result.pop("payload"))
        result["trace"] = rows(c, "SELECT * FROM trace WHERE mission_id=? ORDER BY id", (ident,))
        for item in result["trace"]:
            item["payload"] = json.loads(item["payload"])
    result["proposals"] = await upstream(
        "GET", INVENTORY + "/proposals", params={"mission_id": ident}
    )
    if (
        result["status"] == "awaiting_approval"
        and result["proposals"]
        and all(p["status"] != "pending" for p in result["proposals"])
    ):
        result["status"] = "reviewed"
    return result


@app.get("/api/inventory")
async def inventory(sku: str | None = None, branch: str | None = None):
    return await upstream(
        "GET",
        INVENTORY + "/snapshot",
        params={k: v for k, v in {"sku": sku, "branch": branch}.items() if v},
    )


@app.get("/api/proposals")
async def proposals():
    return await upstream("GET", INVENTORY + "/proposals")


@app.get("/api/orders")
async def orders():
    return await upstream("GET", INVENTORY + "/orders")


@app.get("/api/audit")
async def audit():
    return await upstream("GET", INVENTORY + "/audit")


@app.get("/api/outbox")
async def outbox():
    return await upstream("GET", INVENTORY + "/outbox")


@app.get("/api/messages")
async def messages():
    return await upstream("GET", NOTIFY + "/messages")


@app.post("/api/proposals/{ident}/review")
async def review(ident: str, request: Request, authorization: str | None = Header(None)):
    # No reviewer credential is loaded by this process; forward the user's credential only.
    result = await upstream(
        "POST", INVENTORY + f"/proposals/{ident}/review", authorization, json=await request.json()
    )
    return result


@app.post("/api/outbox/retry")
async def retry(authorization: str | None = Header(None)):
    return await upstream("POST", INVENTORY + "/outbox/retry", authorization)


@app.patch("/api/batches/{ident}")
async def edit(ident: str, request: Request, authorization: str | None = Header(None)):
    return await upstream(
        "PATCH", INVENTORY + f"/batches/{ident}", authorization, json=await request.json()
    )


@app.post("/api/import")
async def import_csv(request: Request, authorization: str | None = Header(None)):
    body = await request.body()
    if len(body) > 2_000_000:
        raise HTTPException(413, "CSV too large")
    return await csv_proxy(body, authorization)


async def csv_proxy(body, authorization):
    try:
        async with httpx.AsyncClient(timeout=15, trust_env=False) as client:
            r = await client.post(
                DEMAND + "/import",
                content=body,
                headers={"Content-Type": "text/plain", "Authorization": authorization or ""},
            )
        if r.status_code >= 400:
            raise HTTPException(r.status_code, r.json().get("detail", "Import failed"))
        return r.json()
    except httpx.HTTPError as exc:
        raise HTTPException(503, "Demand service unavailable") from exc


@app.get("/")
def index():
    return FileResponse(ROOT / "frontend/index.html")


app.mount("/static", StaticFiles(directory=ROOT / "frontend"), name="static")


@app.post("/api/interpret")
async def interpret_goal(body: Mission):
    try:
        return await interpret(body.goal)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.put("/api/scenario")
async def scenario(body: Scenario, authorization: str | None = Header(None)):
    return await upstream("PUT", INVENTORY + "/scenario", authorization, json=body.model_dump())


@app.post("/api/missions/{ident}/replan", status_code=202)
async def replan(ident: str):
    previous = await get_mission(ident)
    if previous["status"] in ("queued", "investigating"):
        raise HTTPException(409, "Wait for this investigation to finish.")
    c = previous["config"]
    body = Mission(
        goal=previous["goal"],
        horizon=c["horizon"],
        sku=c["sku"],
        branch=c["branches"][0] if len(c["branches"]) == 1 else None,
        objective=c["objective"],
        unit_cost=c.get("unit_cost", 1),
    )
    new = await mission(body)
    trace(
        new["id"],
        "replan",
        {
            "reason": "Rechecking live evidence for the same goal.",
            "previous": ident,
            "prior_actions": [
                f"{p['payload']['kind']} {p['payload']['sku']} × {p['payload']['qty']}"
                for p in previous["proposals"]
            ],
        },
    )
    return new
