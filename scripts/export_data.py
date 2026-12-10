"""Export the full pristine synthetic dataset without runtime credentials."""

import csv
import os
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    with tempfile.TemporaryDirectory(prefix="pg-export-") as tmp:
        os.environ["PG_DATA_DIR"] = tmp
        from guardian.seed import seed

        seed(as_of="2026-12-02")
        out = ROOT / "data/synthetic"
        out.mkdir(exist_ok=True)
        for database, table in [
            ("inventory", "branches"),
            ("inventory", "medicines"),
            ("inventory", "batches"),
            ("demand", "daily"),
        ]:
            with sqlite3.connect(Path(tmp) / f"{database}.db") as c:
                cursor = c.execute(f"SELECT * FROM {table}")
                with (out / f"{table}.csv").open("w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow([column[0] for column in cursor.description])
                    writer.writerows(cursor)
        shutil.copy(Path(tmp) / "seed_manifest.json", out / "seed_manifest.json")


if __name__ == "__main__":
    main()
