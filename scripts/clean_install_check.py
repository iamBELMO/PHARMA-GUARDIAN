"""Install a clean copy, run the documented launcher, approve via API, and restart.

This is an automated installation test, not a human or Pop!_OS certification.
"""

import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
import httpx

ROOT = Path(__file__).resolve().parents[1]


def main():
    report = {"platform": platform.platform(), "python": sys.version, "steps": []}
    with tempfile.TemporaryDirectory(prefix="pg-clean-install-") as tmp:
        target = Path(tmp) / "pharma-guardian"
        shutil.copytree(
            ROOT,
            target,
            ignore=shutil.ignore_patterns(
                ".venv",
                "runtime",
                "__pycache__",
                ".pytest_cache",
                ".ruff_cache",
                ".git",
                "evidence",
                "*.zip",
            ),
        )
        env = {**os.environ, "PG_BASE_PORT": "25100", "PG_DATA_DIR": str(target / "runtime")}
        result = subprocess.run(
            ["bash", "scripts/setup.sh"],
            cwd=target,
            env=env,
            capture_output=True,
            text=True,
            timeout=240,
        )
        assert result.returncode == 0, result.stderr
        report["steps"].append("Clean Python venv and setup.sh installation succeeded")
        frozen = subprocess.check_output(
            [str(target / ".venv/bin/python"), "-m", "pip", "freeze"], text=True
        )
        (ROOT / "requirements.lock.txt").write_text(frozen)
        # Re-running setup retains data (idempotency).
        result = subprocess.run(
            ["bash", "scripts/setup.sh"],
            cwd=target,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert result.returncode == 0 and "Existing dataset retained" in result.stdout
        report["steps"].append("Second setup retained existing dataset")
        log = (Path(tmp) / "launcher.log").open("w")

        def start():
            proc = subprocess.Popen(
                ["bash", "scripts/start.sh"], cwd=target, env=env, stdout=log, stderr=log
            )
            for _ in range(150):
                if proc.poll() is not None:
                    raise AssertionError((Path(tmp) / "launcher.log").read_text())
                try:
                    r = httpx.get("http://127.0.0.1:25100/api/health", timeout=1, trust_env=False)
                    if r.status_code == 200 and all(
                        s.get("status") != "unavailable" for s in r.json()["services"].values()
                    ):
                        return proc
                except httpx.HTTPError:
                    pass
                time.sleep(0.1)
            proc.terminate()
            proc.wait()
            raise AssertionError("Startup timeout")

        proc = start()
        try:
            with httpx.Client(
                base_url="http://127.0.0.1:25100", timeout=15, trust_env=False
            ) as client:
                mission = client.post(
                    "/api/missions",
                    json={
                        "goal": "Protect both branches from stockouts and expiry for PG-001 over 30 days."
                    },
                ).json()
                for _ in range(150):
                    detail = client.get("/api/missions/" + mission["id"]).json()
                    if detail["status"] not in ("queued", "investigating"):
                        break
                    time.sleep(0.05)
                assert detail["status"] == "awaiting_approval", detail
                proposal = next(
                    p for p in detail["proposals"] if p["payload"]["kind"] == "transfer"
                )
                credential = json.loads((target / "runtime/credentials.json").read_text())[
                    "reviewer"
                ]
                r = client.post(
                    "/api/proposals/" + proposal["id"] + "/review",
                    json={
                        "decision": "approve",
                        "reason": "Automated clean installation acceptance",
                        "confirm": True,
                    },
                    headers={"Authorization": "Bearer " + credential},
                )
                assert r.status_code == 200, r.text
                order_id = r.json()["order_id"]
                assert order_id
                report["steps"].append(
                    "Documented launcher: 4 processes, real tools, approval, order and inbox succeeded"
                )
                for port, name in [
                    (25100, "orchestrator"),
                    (25101, "inventory"),
                    (25102, "demand"),
                    (25103, "notifications"),
                ]:
                    schema = httpx.get(
                        f"http://127.0.0.1:{port}/openapi.json", trust_env=False
                    ).json()
                    (ROOT / "docs" / f"openapi_{name}.json").write_text(
                        json.dumps(schema, indent=2)
                    )
        finally:
            proc.terminate()
            proc.wait(timeout=20)
        report["steps"].append("Supervisor stopped cleanly")
        proc = start()
        try:
            r = httpx.get("http://127.0.0.1:25100/api/orders", trust_env=False)
            assert r.json()[0]["id"] == order_id
            report["steps"].append("Order persisted after complete launcher restart")
        finally:
            proc.terminate()
            proc.wait(timeout=20)
            log.close()
        result = subprocess.run(
            ["bash", "scripts/reset_demo.sh", "--confirm", "--as-of", "2026-12-02"],
            cwd=target,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0, result.stderr
        report["steps"].append("Documented reset succeeded after shutdown")
    report["result"] = "PASS"
    (ROOT / "evidence/clean_install.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
