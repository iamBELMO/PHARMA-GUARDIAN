"""Audited, reversible synthetic stress overlays. Never change physical counts."""

import json
from datetime import date, timedelta
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    kind: Literal["baseline", "surge", "supplier", "expiry", "discrepancy", "outage"]
    sku: str = Field(pattern=r"^PG-[0-9]{3}$")
    branch: Literal["A", "B"]
    percent: int = Field(default=75, ge=1, le=500, strict=True)

    @field_validator("sku")
    @classmethod
    def valid_sku(cls, value):
        if not 1 <= int(value[3:]) <= 200:
            raise ValueError("Select PG-001 through PG-200.")
        return value


def overlay(snapshot):
    meta = snapshot["meta"]
    s = json.loads(meta.get("scenario", "null"))
    snapshot["scenario"] = s
    if not s:
        return snapshot
    for b in snapshot["batches"]:
        if b["sku"] != s["sku"] or b["branch"] != s["branch"]:
            continue
        if s["kind"] == "expiry":
            b["expiry"] = min(
                b["expiry"], str(date.fromisoformat(meta["as_of"]) + timedelta(days=3))
            )
        if s["kind"] == "discrepancy":
            b["qty"] = b["reserved"]
    return snapshot
