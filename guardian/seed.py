"""Reproducible synthetic data; special cases are fixtures, never planner outputs."""

import argparse
import csv
import random
import sqlite3
from datetime import date, timedelta
from .common import DATA, canonical


def seed(seed_value=20261202, as_of=None, reset=False):
    as_of = date.fromisoformat(as_of) if as_of else date.today()
    DATA.mkdir(parents=True, exist_ok=True)
    if (DATA / "inventory.db").exists() and not reset:
        print("Existing dataset retained. Use reset_demo.sh --confirm to replace it.")
        return
    rng = random.Random(seed_value)
    for name in ("inventory", "demand", "agent", "notifications"):
        for suffix in ("", "-wal", "-shm"):
            path = DATA / f"{name}.db{suffix}"
            if path.exists():
                path.unlink()
    inv = sqlite3.connect(DATA / "inventory.db")
    inv.executescript("""
    PRAGMA journal_mode=WAL;
    CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    CREATE TABLE medicines(sku TEXT PRIMARY KEY,label TEXT NOT NULL,cold_chain INTEGER NOT NULL,regulated INTEGER NOT NULL,lead_days INTEGER NOT NULL);
    CREATE TABLE branches(id TEXT PRIMARY KEY,label TEXT NOT NULL);
    CREATE TABLE batches(id TEXT PRIMARY KEY,sku TEXT REFERENCES medicines(sku),branch TEXT REFERENCES branches(id),qty INTEGER CHECK(qty>=0),reserved INTEGER DEFAULT 0 CHECK(reserved>=0 AND reserved<=qty),expiry TEXT NOT NULL);
    CREATE TABLE proposals(id TEXT PRIMARY KEY,mission_id TEXT NOT NULL,payload TEXT NOT NULL,status TEXT NOT NULL,created TEXT NOT NULL,decision_at TEXT,reviewer TEXT,reason TEXT,order_id TEXT);
    CREATE TABLE orders(id TEXT PRIMARY KEY,proposal_id TEXT UNIQUE REFERENCES proposals(id),payload TEXT NOT NULL,status TEXT NOT NULL,created TEXT NOT NULL,reviewer TEXT NOT NULL);
    CREATE TABLE audit(id TEXT PRIMARY KEY,at TEXT,kind TEXT,subject TEXT,payload TEXT);
    CREATE TABLE outbox(order_id TEXT PRIMARY KEY,payload TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'pending',attempts INTEGER NOT NULL DEFAULT 0,last_error TEXT);
    """)
    inv.executemany(
        "INSERT INTO meta VALUES(?,?)",
        [
            ("as_of", str(as_of)),
            ("seed", str(seed_value)),
            ("revision", "1"),
            ("synthetic", "true"),
        ],
    )
    inv.executemany(
        "INSERT INTO branches VALUES(?,?)",
        [("A", "Simulated Branch A"), ("B", "Simulated Branch B")],
    )
    demand = sqlite3.connect(DATA / "demand.db")
    demand.executescript("""
    PRAGMA journal_mode=WAL;
    CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    CREATE TABLE daily(sku TEXT,branch TEXT,day TEXT,units INTEGER CHECK(units>=0),PRIMARY KEY(sku,branch,day));
    CREATE TABLE imports(id TEXT PRIMARY KEY,at TEXT,rows_count INTEGER,sha256 TEXT);
    """)
    demand.executemany(
        "INSERT INTO meta VALUES(?,?)",
        [("as_of", str(as_of)), ("seed", str(seed_value)), ("revision", "1")],
    )
    history = []
    for i in range(1, 201):
        sku = f"PG-{i:03d}"
        inv.execute(
            "INSERT INTO medicines VALUES(?,?,?,?,?)",
            (sku, f"Synthetic medicine {i:03d}", int(i % 13 == 0), int(i % 17 == 0), 5 + i % 4),
        )
        for branch in ("A", "B"):
            rate = rng.uniform(0.8, 9)
            if i == 1:
                rate = 1 if branch == "A" else 8
            if i == 2:
                rate = 5 if branch == "A" else 3
            if i == 3:
                rate = 2
            for day in range(180):
                d = as_of - timedelta(days=180 - day)
                units = max(
                    0,
                    round(
                        rng.gauss(rate * (1.15 if d.weekday() == 5 else 1), max(0.6, rate * 0.2))
                    ),
                )
                history.append((sku, branch, str(d), units))
            qty = round(rate * rng.uniform(12, 65))
            expiry = rng.randint(35, 360)
            if i == 1:
                qty = 260 if branch == "A" else 12
                expiry = 20 if branch == "A" else 180
            if i == 2:
                qty = 3 if branch == "A" else 7
            if i == 3:
                qty = 180
                expiry = -2 if branch == "A" else 5
            # Two batches per SKU/branch; 800 batch records total.
            first = qty // 2
            for j, amount in enumerate((first, qty - first)):
                inv.execute(
                    "INSERT INTO batches VALUES(?,?,?,?,0,?)",
                    (
                        f"{sku}-{branch}-{j + 1}",
                        sku,
                        branch,
                        amount,
                        str(as_of + timedelta(days=expiry + j * 2)),
                    ),
                )
    demand.executemany("INSERT INTO daily VALUES(?,?,?,?)", history)
    inv.commit()
    demand.commit()
    inv.close()
    demand.close()
    for name, ddl in {
        "agent": """CREATE TABLE missions(id TEXT PRIMARY KEY,goal TEXT,payload TEXT,status TEXT,created TEXT,error TEXT); CREATE TABLE trace(id INTEGER PRIMARY KEY AUTOINCREMENT,mission_id TEXT,at TEXT,kind TEXT,payload TEXT);""",
        "notifications": """CREATE TABLE inbox(id TEXT PRIMARY KEY,order_id TEXT UNIQUE,payload TEXT,created TEXT);""",
    }.items():
        c = sqlite3.connect(DATA / f"{name}.db")
        c.executescript("PRAGMA journal_mode=WAL;" + ddl)
        c.close()
    with (DATA / "demand_sample.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["sku", "branch", "day", "units"])
        writer.writerows(history[:28])
    (DATA / "seed_manifest.json").write_text(
        canonical(
            {
                "seed": seed_value,
                "as_of": str(as_of),
                "branches": 2,
                "skus": 200,
                "batches": 800,
                "demand_rows": len(history),
                "synthetic": True,
            }
        )
    )
    print(
        f"Seeded 2 branches / 200 SKUs / 800 batches / {len(history):,} demand rows. As-of {as_of}; seed {seed_value}."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--seed", type=int, default=20261202)
    p.add_argument("--as-of")
    p.add_argument("--reset", action="store_true")
    a = p.parse_args()
    seed(a.seed, a.as_of, a.reset)
