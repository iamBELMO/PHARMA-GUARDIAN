"""Independent live demand and transactional CSV import API."""

import csv
import io
import re
from datetime import date, timedelta
from fastapi import FastAPI, Depends, HTTPException, Body, Query
from .common import evidence_write_lock, db, rows, metadata, reviewer_auth, digest, now, uid

app = FastAPI(title="PHARMA GUARDIAN Demand / CSV Service", version="1.0.0")


@app.get("/health")
def health():
    with db("demand") as c:
        return {
            "service": "demand",
            "rows": c.execute("SELECT COUNT(*) FROM daily").fetchone()[0],
            **metadata(c),
        }


@app.get("/revision")
def revision():
    with db("demand") as c:
        return metadata(c)


@app.get("/forecast")
def forecast(
    branch: str = Query(pattern="^[AB]$"), skus: str = "", horizon: int = Query(30, ge=1, le=90)
):
    selected = [s for s in skus.split(",") if s]
    if len(selected) > 200 or any(
        not re.fullmatch(r"PG-\d{3}", s) or not 1 <= int(s[3:]) <= 200 for s in selected
    ):
        raise HTTPException(422, "Unknown SKU")
    with db("demand") as c:
        meta = metadata(c)
        today = date.fromisoformat(meta["as_of"])
        since = today - timedelta(days=28)
        query = "SELECT sku,day,units FROM daily WHERE branch=? AND day>=? AND day<?"
        params = [branch, str(since), str(today)]
        if selected:
            query += " AND sku IN (" + ",".join("?" for _ in selected) + ")"
            params += selected
        data = rows(c, query, params)
    grouped = {sku: [] for sku in (selected or [f"PG-{i:03d}" for i in range(1, 201)])}
    for r in data:
        grouped[r["sku"]].append(r)
    result = []
    for sku, observations in grouped.items():
        count = len(observations)
        mean = sum(r["units"] for r in observations) / count if count else None
        # Do not interpret absent days as zero sales.
        result.append(
            {
                "sku": sku,
                "branch": branch,
                "observed_days": count,
                "expected_days": 28,
                "sufficient": count == 28,
                "daily_rate": round(mean, 6) if mean is not None else None,
                "forecast_units": round(mean * horizon, 2) if mean is not None else None,
            }
        )
    return {
        "meta": meta,
        "horizon": horizon,
        "method": "28-day moving average; complete daily coverage required",
        "items": result,
        "source_rows": len(data),
    }


@app.post("/import", dependencies=[Depends(reviewer_auth)])
@evidence_write_lock
def import_csv(content: str = Body(media_type="text/plain", max_length=2_000_000)):
    try:
        reader = csv.DictReader(io.StringIO(content))
        if reader.fieldnames != ["sku", "branch", "day", "units"]:
            raise ValueError("Exact header required: sku,branch,day,units")
        parsed = []
        seen = set()
        with db("demand", write=True) as c:
            meta = metadata(c)
            anchor = date.fromisoformat(meta["as_of"])
            for n, r in enumerate(reader, start=2):
                if n > 10001:
                    raise ValueError("Maximum 10,000 rows per import")
                sku = r["sku"]
                branch = r["branch"]
                day = date.fromisoformat(r["day"])
                units = int(r["units"])
                if not re.fullmatch(r"PG-\d{3}", sku) or not 1 <= int(sku[3:]) <= 200:
                    raise ValueError(f"Unknown SKU on row {n}")
                if branch not in ("A", "B") or not 0 <= units <= 10000:
                    raise ValueError(f"Invalid branch/units on row {n}")
                if not anchor - timedelta(days=180) <= day < anchor:
                    raise ValueError("Date must be within the seeded 180-day history")
                key = (sku, branch, str(day))
                if key in seen:
                    raise ValueError("Duplicate row in CSV")
                seen.add(key)
                parsed.append((*key, units))
            if not parsed:
                raise ValueError("No data rows")
            c.executemany(
                "INSERT INTO daily VALUES(?,?,?,?) ON CONFLICT(sku,branch,day) DO UPDATE SET units=excluded.units",
                parsed,
            )
            c.execute("UPDATE meta SET value=CAST(value AS INTEGER)+1 WHERE key='revision'")
            import_id = uid("imp")
            c.execute(
                "INSERT INTO imports VALUES(?,?,?,?)",
                (import_id, now(), len(parsed), digest(parsed)),
            )
            return {
                "id": import_id,
                "rows": len(parsed),
                "revision": metadata(c)["revision"],
                "synthetic_only": True,
            }
    except (ValueError, KeyError, TypeError, csv.Error) as exc:
        raise HTTPException(422, str(exc)) from exc
