"""Loopback-only process supervisor. Separate least-privilege service credentials."""

import argparse
import fcntl
import json
import os
import secrets
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from .common import DATA, BASE, ROOT
from .seed import seed


def stopped():
    for port in range(BASE, BASE + 4):
        with socket.socket() as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                raise SystemExit(
                    f"Port {port} is in use. Stop the app or set PG_BASE_PORT to four free consecutive ports."
                )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--check-stopped", action="store_true")
    args = p.parse_args()
    DATA.mkdir(parents=True, exist_ok=True)
    os.chmod(DATA, 0o700)
    lock = (DATA / "launch.lock").open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        raise SystemExit("This data directory is already running.")
    stopped()
    if args.check_stopped:
        return
    seed()
    credentials_path = DATA / "credentials.json"
    if credentials_path.exists():
        credentials = json.loads(credentials_path.read_text())
    else:
        credentials = {role: secrets.token_urlsafe(32) for role in ("agent", "reviewer", "notify")}
        fd = os.open(credentials_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            json.dump(credentials, f)
    os.chmod(credentials_path, 0o600)
    # Reviewer credential is not inherited by the orchestrator/agent subprocess.
    roles = {
        "inventory": ["agent", "reviewer", "notify"],
        "demand": ["reviewer"],
        "notifications": ["notify"],
        "api": ["agent"],
    }
    children = []
    handles = []

    def stop(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        for module, offset in [("inventory", 1), ("demand", 2), ("notifications", 3), ("api", 0)]:
            env = {
                k: v
                for k, v in os.environ.items()
                if not (k.startswith("PG_") and k.endswith("_TOKEN"))
            }
            env.update({f"PG_{role.upper()}_TOKEN": credentials[role] for role in roles[module]})
            env["PYTHONUNBUFFERED"] = "1"
            log = (DATA / f"{module}.log").open("a")
            handles.append(log)
            proc = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    f"guardian.{module}:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(BASE + offset),
                ],
                cwd=ROOT,
                env=env,
                stdout=log,
                stderr=log,
            )
            children.append(proc)
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError(f"{module} exited; inspect {DATA / module}.log")
                try:
                    with urllib.request.urlopen(
                        f"http://127.0.0.1:{BASE + offset}"
                        + ("/api/health" if module == "api" else "/health"),
                        timeout=2,
                    ) as r:
                        if r.status == 200:
                            break
                except OSError:
                    time.sleep(0.1)
            else:
                raise RuntimeError(f"{module} startup timeout")
        print(f"PHARMA GUARDIAN is ready: http://127.0.0.1:{BASE}", flush=True)
        print(
            "All operations are synthetic. Local-only MVP. Ctrl+C stops all services.", flush=True
        )
        print(
            "Human reviewer: demo-pharmacist. Retrieve the local reviewer key in another terminal:",
            flush=True,
        )
        print("  ./.venv/bin/python -m guardian.reviewer_key", flush=True)
        while True:
            for proc in children:
                if proc.poll() is not None:
                    raise RuntimeError("A service exited. Stopping peers; inspect runtime/*.log.")
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopping services.", flush=True)
    finally:
        for proc in children:
            if proc.poll() is None:
                proc.terminate()
        for proc in children:
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        for handle in handles:
            handle.close()


if __name__ == "__main__":
    main()
