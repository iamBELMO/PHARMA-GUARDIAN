"""Real durable local test inbox API, not an email/SMS provider."""

from fastapi import FastAPI, Depends, Header
from pydantic import BaseModel, Field, ConfigDict
from .common import db, rows, now, uid, canonical, auth

app = FastAPI(title="PHARMA GUARDIAN Local Notification Inbox", version="1.0.0")


def notification_auth(authorization: str | None = Header(None)):
    auth("notify", authorization)


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_id: str = Field(min_length=5, max_length=100)
    kind: str
    sku: str
    qty: int = Field(gt=0)
    destination: str
    synthetic: bool


@app.get("/health")
def health():
    with db("notifications") as c:
        return {
            "service": "notifications",
            "messages": c.execute("SELECT COUNT(*) FROM inbox").fetchone()[0],
        }


@app.post("/messages", dependencies=[Depends(notification_auth)])
def send(body: Message):
    with db("notifications", write=True) as c:
        existing = c.execute("SELECT id FROM inbox WHERE order_id=?", (body.order_id,)).fetchone()
        ident = existing["id"] if existing else uid("msg")
        if not existing:
            c.execute(
                "INSERT INTO inbox VALUES(?,?,?,?)",
                (ident, body.order_id, canonical(body.model_dump()), now()),
            )
    return {"id": ident, "status": "stored_in_local_test_inbox", "idempotent": bool(existing)}


@app.get("/messages")
def messages():
    with db("notifications") as c:
        return rows(c, "SELECT * FROM inbox ORDER BY created DESC")
