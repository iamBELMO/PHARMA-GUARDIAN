"""Explainable stock simulation and constraint-based action search (no LLM)."""

import math
import re
from datetime import date, timedelta

TRANSFER_DAYS = 2
MIN_SHELF_DAYS = 7


def parse_goal(goal, horizon=None, branch=None, sku=None, objective=None):
    text = goal.lower().strip()
    if re.search(r"\b(surge|spike|increase in demand|demand increase|supplier failure)\b|%", text):
        raise ValueError(
            "Apply changes in Scenario lab. Run a baseline stockout or expiry goal first, then choose the size of the change."
        )
    text = re.sub(
        r"\b(next|one|two|three|four|\d+) weeks?\b",
        lambda m: str(
            7 * int({"next": 1, "one": 1, "two": 2, "three": 3, "four": 4}.get(m[1], m[1]))
        )
        + " days",
        text,
    )
    if any(
        re.search(r"\b" + word + r"\b", text)
        for word in (
            "dose",
            "dosage",
            "prescribe",
            "prescription",
            "patient",
            "substitute",
            "treat",
            "dispense",
        )
    ):
        raise ValueError(
            "Only administrative inventory goals are supported; no clinical or dispensing tasks."
        )
    if re.search(r"(?<!\w)-\d+\s*days?|\d+\.\d+\s*days?", text):
        raise ValueError("Use a positive whole number of days.")
    if re.search(r"\bpg[ -]?(?![0-9]{3}\b)[a-z0-9]+\b", text) or re.search(r"\bpg[ ]?\d", text):
        raise ValueError("Use a SKU such as PG-001.")
    branches = re.findall(r"\bbranch\s+([a-z0-9]+)\b", text)
    if any(b not in ("a", "b") for b in branches):
        raise ValueError("Only Branch A and Branch B exist.")
    horizons = re.findall(r"\b(-?\d+)\s*[- ]?days?\b", text)
    if len(set(horizons)) > 1:
        raise ValueError("Conflicting planning horizons; use one day count.")
    found = re.findall(r"\bpg-\d+\b", text)
    if len(set(found)) > 1:
        raise ValueError("Use one SKU filter, or omit it for all 200.")
    selected = sku or (found[0].upper() if found else None)
    if selected and (not re.fullmatch(r"PG-\d{3}", selected) or not 1 <= int(selected[3:]) <= 200):
        raise ValueError("Unknown SKU; valid range PG-001 through PG-200.")
    if found and not 1 <= int(found[0][3:]) <= 200:
        raise ValueError("Invalid SKU in goal.")
    h = horizon if horizon is not None else (int(horizons[0]) if horizons else 30)
    if not 1 <= h <= 90:
        raise ValueError("Horizon must be 1 to 90 days.")
    has_expiry = any(w in text for w in ("expiry", "expir", "waste", "short-dated"))
    has_shortage = any(
        w in text
        for w in (
            "stockout",
            "shortage",
            "reorder",
            "protect",
            "availability",
            "empty shelves",
            "run out",
        )
    )
    has_balance = any(w in text for w in ("balance", "transfer", "surplus"))
    intent = objective or (
        "protect"
        if has_shortage and has_expiry
        else "expiry"
        if has_expiry
        else "balance"
        if has_balance
        else "stockout"
        if has_shortage
        else None
    )
    if not intent:
        raise ValueError(
            "Specify stockout prevention, expiry reduction, or branch balance; alternatively use the Objective selector."
        )
    targets = (
        [branch]
        if branch
        else (
            sorted(set(b.upper() for b in branches))
            if branches and "both" not in text and "two branches" not in text
            else ["A", "B"]
        )
    )
    return {
        "horizon": h,
        "branches": targets,
        "sku": selected,
        "objective": intent,
        "limit": 3,
        "engine": "constraint-based goal planner v2",
    }


def project(batches, rate, horizon, as_of):
    """Daily FEFO with expiry removal. Units are continuous forecast expectations."""
    today = date.fromisoformat(as_of)
    stock = [
        {
            "id": b["id"],
            "q": float(b["qty"] - b["reserved"]),
            "expiry": b["expiry"],
            "arrival": b.get("arrival", as_of),
        }
        for b in batches
    ]
    stock.sort(key=lambda b: (b["expiry"], b["id"]))
    expired_now = sum(b["q"] for b in stock if b["expiry"] <= as_of)
    available = sum(b["q"] for b in stock if b["expiry"] > as_of)
    lost = 0.0
    missing = 0.0
    first = None
    for day in range(horizon):
        current = str(today + timedelta(days=day))
        need = rate
        for b in stock:
            if b["arrival"] > current:
                continue
            if b["expiry"] <= current:
                lost += b["q"]
                b["q"] = 0
            take = min(b["q"], need)
            b["q"] -= take
            need -= take
        if need > 0.00001 and first is None:
            first = day
        missing += need
    return {
        "available": available,
        "expired_now": expired_now,
        "expiry_loss_units": round(lost, 2),
        "shortfall_units": math.ceil(max(0, missing - 1e-6)),
        "first_shortfall_day": first,
        "days_of_cover": round(available / rate, 2) if rate else None,
        "daily_rate": rate,
    }


def analyze(sku, snapshot, forecasts, config):
    """Compare transfer, reorder, and alert candidates using observed state."""
    medicine = next(m for m in snapshot["medicines"] if m["sku"] == sku)
    horizon = config["horizon"]
    today = snapshot["meta"]["as_of"]
    batches = {
        b: [r for r in snapshot["batches"] if r["sku"] == sku and r["branch"] == b]
        for b in ("A", "B")
    }
    rates = {b: forecasts.get((sku, b)) for b in ("A", "B")}
    scenario = snapshot.get("scenario") or {}
    if scenario.get("sku") == sku and scenario["kind"] == "surge":
        branch = scenario["branch"]
        if rates[branch] and rates[branch]["sufficient"]:
            rate = round(rates[branch]["daily_rate"] * (1 + scenario["percent"] / 100), 6)
            rates[branch] = dict(
                rates[branch],
                baseline_rate=rates[branch]["daily_rate"],
                daily_rate=rate,
                forecast_units=round(rate * horizon, 2),
            )
    risks = {
        b: project(batches[b], rates[b]["daily_rate"], horizon, today)
        for b in ("A", "B")
        if rates[b] and rates[b]["sufficient"]
    }
    proposals = []
    for target in config["branches"]:
        f = rates[target]
        if not f or not f["sufficient"]:
            proposals.append(
                {
                    "kind": "alert",
                    "sku": sku,
                    "source": None,
                    "destination": target,
                    "qty": 0,
                    "allocations": [],
                    "priority": 95,
                    "reason": "Insufficient demand evidence: require all 28 recent daily observations. No order is defensible.",
                    "evidence": {
                        "observed_days": f["observed_days"] if f else 0,
                        "required_days": 28,
                    },
                    "alternatives": [
                        {"kind": "reorder", "feasible": False, "reason": "Missing evidence"},
                        {"kind": "transfer", "feasible": False, "reason": "Missing evidence"},
                    ],
                }
            )
            continue
        risk = risks[target]
        other = "B" if target == "A" else "A"
        # Approved drafts are not stock. They reduce duplicate administrative procurement requests.
        inbound = sum(
            o["payload"]["qty"]
            for o in snapshot["orders"]
            if o["payload"]["sku"] == sku
            and o["payload"]["destination"] == target
            and o["payload"]["kind"] in ("reorder", "transfer")
        )
        deficit = max(0, risk["shortfall_units"] - inbound)
        supplier = not (
            scenario.get("kind") == "supplier"
            and scenario["sku"] == sku
            and scenario["branch"] == target
        )
        candidates = []
        alloc = []
        transfer = 0
        reason = "No eligible donor surplus"
        if deficit and other in risks and not (medicine["cold_chain"] or medicine["regulated"]):
            donor = risks[other]
            donor_rate = rates[other]["daily_rate"]
            surplus = max(0, math.floor(donor["available"] - donor_rate * horizon))
            remaining = min(surplus, deficit)
            for b in sorted(batches[other], key=lambda x: (x["expiry"], x["id"])):
                days = (date.fromisoformat(b["expiry"]) - date.fromisoformat(today)).days
                if days < TRANSFER_DAYS + MIN_SHELF_DAYS:
                    continue
                # Conservative recipient consumption capacity before this batch expires.
                capacity = max(
                    0,
                    math.floor(
                        risk["daily_rate"] * (days - TRANSFER_DAYS)
                        - risk["available"]
                        - inbound
                        - transfer
                    ),
                )
                q = min(b["qty"] - b["reserved"], remaining, capacity)
                if q > 0:
                    alloc.append({"batch_id": b["id"], "qty": q})
                    transfer += q
                    remaining -= q
            if transfer:
                allocated = {a["batch_id"]: a["qty"] for a in alloc}
                after = [
                    {**b, "reserved": b["reserved"] + allocated.get(b["id"], 0)}
                    for b in batches[other]
                ]
                if (
                    project(after, donor_rate, horizon, today)["shortfall_units"]
                    > donor["shortfall_units"]
                ):
                    transfer = 0
                    alloc = []
                    reason = "Transfer would worsen donor shortfall."
                else:
                    reason = "Transfer does not increase donor projected shortfall; recipient can use it before expiry."
        elif medicine["cold_chain"] or medicine["regulated"]:
            reason = "Cold-chain or regulated item: autonomous transfer excluded."
        candidates.append(
            {
                "kind": "transfer",
                "feasible": transfer > 0,
                "max_qty": transfer,
                "lead_days": TRANSFER_DAYS,
                "reason": reason,
            }
        )
        candidates.append(
            {
                "kind": "reorder",
                "feasible": deficit > 0 and supplier,
                "max_qty": deficit if supplier else 0,
                "lead_days": medicine["lead_days"],
                "reason": "Supplier unavailable in stress scenario."
                if not supplier
                else "Simulated supplier; administrative order only. May not arrive before an imminent shortage.",
            }
        )
        evidence = {
            "risk": risk,
            "other_branch_risk": risks.get(other),
            "horizon": horizon,
            "as_of": today,
            "forecast": f,
            "outstanding_inbound_units": inbound,
            "safety_flags": {
                "cold_chain": bool(medicine["cold_chain"]),
                "regulated": bool(medicine["regulated"]),
            },
            "batches": batches[target],
            "donor_batches": batches[other],
        }
        if deficit and config["objective"] != "expiry":
            if not transfer and not supplier:
                proposals.append(
                    dict(
                        kind="alert",
                        sku=sku,
                        source=None,
                        destination=target,
                        qty=0,
                        allocations=[],
                        priority=108,
                        reason=f"Supplier unavailable. {deficit} units uncovered. {reason}. Escalate for human review.",
                        evidence=evidence,
                        alternatives=candidates,
                    )
                )
                continue
            kind = "transfer" if transfer else "reorder"
            proposals.append(
                {
                    "kind": kind,
                    "sku": sku,
                    "source": other if transfer else None,
                    "destination": target,
                    "qty": transfer or deficit,
                    "allocations": alloc,
                    "priority": 100
                    - min(risk["first_shortfall_day"] or 0, 90)
                    + (20 if transfer and risks[other]["expiry_loss_units"] else 0),
                    "reason": reason
                    if transfer
                    else f"Projected deficit of {deficit} units. Transfer infeasible: {reason}",
                    "evidence": evidence,
                    "alternatives": candidates,
                }
            )
        # Expiry-focused search may transfer toward the OTHER branch when that branch is at risk.
        if config["objective"] == "expiry" and risk["expiry_loss_units"] > 0 and other in risks:
            nested = analyze(
                sku, snapshot, forecasts, {**config, "objective": "stockout", "branches": [other]}
            )
            matching = [p for p in nested if p["kind"] == "transfer" and p["source"] == target]
            if matching:
                proposals.extend(matching)
                continue
        if risk["expired_now"] > 0 or (
            risk["expiry_loss_units"] > 0
            and config["objective"] in ("expiry", "protect", "balance")
        ):
            proposals.append(
                {
                    "kind": "alert",
                    "sku": sku,
                    "source": None,
                    "destination": target,
                    "qty": 0,
                    "allocations": [],
                    "priority": 110 if risk["expired_now"] else 70,
                    "reason": f"Expiry review: {risk['expired_now']:g} already expired units; {risk['expiry_loss_units']:g} projected expiry loss. Staff must quarantine/dispose under local policy; system never dispenses or moves stock.",
                    "evidence": evidence,
                    "alternatives": candidates,
                }
            )
    return proposals
