"""Integration fixture uses real TCP services and isolated databases, never fake tools."""

import os
import secrets
import socket
import subprocess
import sys
import time
from pathlib import Path
import httpx
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class Stack:
    def __init__(self, path):
        self.path = path
        self.tokens = {r: secrets.token_hex(24) for r in ("agent", "reviewer", "notify")}
        self.procs = {}
        self.logs = []
        for base in range(18100, 24000, 7):
            sockets = []
            try:
                for port in range(base, base + 4):
                    s = socket.socket()
                    s.bind(("127.0.0.1", port))
                    sockets.append(s)
                self.base = base
                break
            except OSError:
                pass
            finally:
                for s in sockets:
                    s.close()
        self.env = {**os.environ, "PG_DATA_DIR": str(path), "PG_BASE_PORT": str(self.base)}
        self.client = httpx.Client(
            base_url=f"http://127.0.0.1:{self.base}", timeout=30, trust_env=False
        )

    def reset(self):
        subprocess.run(
            [sys.executable, "-m", "guardian.seed", "--reset", "--as-of", "2026-12-02"],
            cwd=ROOT,
            env=self.env,
            check=True,
            capture_output=True,
        )

    def start(self, module):
        offsets = {"api": 0, "inventory": 1, "demand": 2, "notifications": 3}
        roles = {
            "api": ["agent"],
            "inventory": ["agent", "reviewer", "notify"],
            "demand": ["reviewer"],
            "notifications": ["notify"],
        }
        env = {**self.env, **{f"PG_{r.upper()}_TOKEN": self.tokens[r] for r in roles[module]}}
        log = (self.path / f"{module}.log").open("a")
        self.logs.append(log)
        p = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                f"guardian.{module}:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(self.base + offsets[module]),
            ],
            cwd=ROOT,
            env=env,
            stdout=log,
            stderr=log,
        )
        self.procs[module] = p
        for _ in range(100):
            if p.poll() is not None:
                raise RuntimeError((self.path / f"{module}.log").read_text())
            try:
                r = httpx.get(
                    f"http://127.0.0.1:{self.base + offsets[module]}"
                    + ("/api/health" if module == "api" else "/health"),
                    timeout=0.5,
                    trust_env=False,
                )
                if r.status_code == 200:
                    return
            except httpx.HTTPError:
                pass
            time.sleep(0.05)
        raise RuntimeError("Service did not start")

    def stop(self, module):
        p = self.procs.pop(module, None)
        if p:
            p.terminate()
            p.wait(timeout=10)

    @property
    def reviewer(self):
        return {"Authorization": "Bearer " + self.tokens["reviewer"]}

    def mission(
        self,
        goal="Protect both branches from stockouts and expiry for PG-001 over 30 days.",
        **kwargs,
    ):
        r = self.client.post("/api/missions", json={"goal": goal, **kwargs})
        assert r.status_code == 202, r.text
        ident = r.json()["id"]
        for _ in range(200):
            m = self.client.get("/api/missions/" + ident).json()
            if m["status"] not in ("queued", "investigating"):
                return m
            time.sleep(0.03)
        raise AssertionError("Mission did not finish")

    def review(self, p, decision="approve", headers=None):
        return self.client.post(
            "/api/proposals/" + p["id"] + "/review",
            json={
                "decision": decision,
                "reason": "Integration test reviewer decision",
                "confirm": True,
            },
            headers=self.reviewer if headers is None else headers,
        )


@pytest.fixture(scope="session")
def services(tmp_path_factory):
    s = Stack(tmp_path_factory.mktemp("pg-live"))
    s.reset()
    for module in ("inventory", "demand", "notifications", "api"):
        s.start(module)
    yield s
    for module in list(s.procs):
        s.stop(module)
    s.client.close()
    for log in s.logs:
        log.close()


@pytest.fixture
def stack(services):
    # All previous mission tasks have completed before reset. No open service DB connection.
    services.reset()
    yield services
    for module in ("inventory", "demand", "notifications", "api"):
        if module not in services.procs:
            services.start(module)
