"""Per-proposal counterfactual. Existing inbound drafts never count as receipts."""

from datetime import date, timedelta
from .policy import project


def compare(p, unit_cost):
    e = p["evidence"]
    if p["kind"] == "alert" or not e.get("risk"):
        return None
    donor = e["other_branch_risk"]
    risk = e["risk"]
    lead = next(x["lead_days"] for x in p["alternatives"] if x["kind"] == p["kind"])
    horizon, today = e["horizon"], e["as_of"]
    due = str(date.fromisoformat(today) + timedelta(days=lead))
    incoming = []
    after_donor = donor
    if p["kind"] == "transfer":
        quantities = {x["batch_id"]: x["qty"] for x in p["allocations"]}
        adjusted = []
        for b in e["donor_batches"]:
            q = quantities.get(b["id"], 0)
            adjusted.append(dict(b, reserved=b["reserved"] + q))
            if q:
                incoming.append(dict(b, qty=q, reserved=0, arrival=due))
        after_donor = project(adjusted, donor["daily_rate"], horizon, today)
    else:
        incoming.append(
            dict(id="receipt", qty=p["qty"], reserved=0, expiry="9999-12-31", arrival=due)
        )
    after = project(e["batches"] + incoming, risk["daily_rate"], horizon, today)

    def metrics(target, other):
        scope = [target] + ([other] if other else [])
        return {
            "gap": target["shortfall_units"],
            "loss": round(sum(r["expiry_loss_units"] for r in scope), 2),
            "cover": target["first_shortfall_day"]
            if target["first_shortfall_day"] is not None
            else horizon,
            "at_risk": sum(r["shortfall_units"] > 0 for r in scope),
        }

    return {
        "before": metrics(risk, donor),
        "after": metrics(after, after_donor),
        "lead": lead,
        "branches": 2 if donor else 1,
        "cost": round(unit_cost * p["qty"], 2) if p["kind"] == "reorder" else 0,
        "unit_cost": unit_cost,
    }
