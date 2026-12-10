"""Reproducible synthetic holdout evaluation, not a real-pharmacy impact claim."""

import json
import os
import sqlite3
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def run():
    with tempfile.TemporaryDirectory(prefix="pg-benchmark-") as tmp:
        # Must set directory before importing configuration.
        os.environ["PG_DATA_DIR"] = tmp
        from guardian.seed import seed
        from guardian.policy import project

        seed(as_of="2026-12-02")
        inv = sqlite3.connect(Path(tmp) / "inventory.db")
        inv.row_factory = sqlite3.Row
        dem = sqlite3.connect(Path(tmp) / "demand.db")
        dem.row_factory = sqlite3.Row
        maes = []
        naive = []
        label_count = 0
        tp = fp = fn = tn = 0
        btp = bfp = bfn = btn = 0
        absolute = actual_total = 0
        as_of = date(2026, 12, 2)
        for i in range(1, 201):
            for branch in ("A", "B"):
                sku = f"PG-{i:03d}"
                history = [
                    r["units"]
                    for r in dem.execute(
                        "SELECT units FROM daily WHERE sku=? AND branch=? ORDER BY day",
                        (sku, branch),
                    )
                ]
                train = history[-42:-14]
                test = history[-14:]
                rate = sum(train) / 28
                pred = rate * 14
                actual = sum(test)
                maes.append(abs(pred - actual))
                naive.append(abs(train[-1] * 14 - actual))
                absolute += abs(pred - actual)
                actual_total += actual
                batches = [
                    dict(r)
                    for r in inv.execute(
                        "SELECT * FROM batches WHERE sku=? AND branch=?", (sku, branch)
                    )
                ]
                predicted = project(batches, rate, 14, str(as_of))["shortfall_units"] > 0
                # Counterfactual 14-day stock replay using held-out demand and today's synthetic stock.
                mutable = [
                    {**b, "left": b["qty"] - b["reserved"]}
                    for b in sorted(batches, key=lambda b: b["expiry"])
                ]
                missing = 0
                for day, units in enumerate(test):
                    current = str(as_of + timedelta(days=day))
                    need = units
                    for b in mutable:
                        if b["expiry"] <= current:
                            b["left"] = 0
                        used = min(need, b["left"])
                        b["left"] -= used
                        need -= used
                    missing += need
                label = missing > 0
                label_count += label
                available = sum(
                    b["qty"] - b["reserved"] for b in batches if b["expiry"] > str(as_of)
                )
                baseline = available < 20
                if label and predicted:
                    tp += 1
                if not label and predicted:
                    fp += 1
                if label and not predicted:
                    fn += 1
                if not label and not predicted:
                    tn += 1
                if label and baseline:
                    btp += 1
                if not label and baseline:
                    bfp += 1
                if label and not baseline:
                    bfn += 1
                if not label and not baseline:
                    btn += 1
        inv.close()
        dem.close()
        result = {
            "dataset": "Team-generated synthetic; seed 20261202; 2026-12-02 anchor",
            "series_count": 400,
            "train_days": 28,
            "holdout_days": 14,
            "forecast": {
                "moving_average_14day_total_MAE_units": round(sum(maes) / 400, 4),
                "last_day_naive_14day_total_MAE_units": round(sum(naive) / 400, 4),
                "WAPE": round(absolute / actual_total, 5),
            },
            "risk_replay": {
                "description": "Current synthetic inventory replayed against the held-out historical 14-day sequences. Counterfactual benchmark, not measured future or real-world performance.",
                "positive_cases": label_count,
                "planner": {
                    "tp": tp,
                    "fp": fp,
                    "fn": fn,
                    "tn": tn,
                    "recall": round(tp / (tp + fn), 5) if tp + fn else None,
                    "precision": round(tp / (tp + fp), 5) if tp + fp else None,
                },
                "static_stock_below_20": {
                    "tp": btp,
                    "fp": bfp,
                    "fn": bfn,
                    "tn": btn,
                    "recall": round(btp / (btp + bfn), 5) if btp + bfn else None,
                },
            },
            "limitations": [
                "One synthetic seed; not representative of real pharmacies.",
                "Benchmark evaluates every SKU/branch; UI displays only three highest-priority review cards.",
                "No measured manual-workflow time saving or real stockout/waste reduction.",
                "No stock arrivals or fulfillment are simulated.",
            ],
        }
        destination = ROOT / "evidence/benchmark.json"
        destination.write_text(json.dumps(result, indent=2))
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    run()
