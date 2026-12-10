"""Create an honest continuous automated UI test recording, not human approval evidence."""

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from conftest import Stack  # noqa: E402
from test_browser import exercise_browser  # noqa: E402

output = ROOT / "evidence"
output.mkdir(exist_ok=True)
with tempfile.TemporaryDirectory(prefix="pg-recording-") as tmp:
    stack = Stack(Path(tmp))
    stack.reset()
    try:
        for module in ("inventory", "demand", "notifications", "api"):
            stack.start(module)
        video = exercise_browser(stack, output, record=True)
        Path(video).rename(output / "AUTOMATED_ACCEPTANCE_RECORDING.webm")
        # Persist only public operational evidence, never credentials/databases.
        mission_list = stack.client.get("/api/missions").json()
        result = {
            "recording_type": "Continuous real browser recording; automated test driver, simulated human click",
            "missions": [stack.client.get("/api/missions/" + m["id"]).json() for m in mission_list],
            "orders": stack.client.get("/api/orders").json(),
            "audit": stack.client.get("/api/audit").json(),
            "outbox": stack.client.get("/api/outbox").json(),
        }
        (output / "recorded_run.json").write_text(json.dumps(result, indent=2))
    finally:
        for module in list(stack.procs):
            stack.stop(module)
        for log in stack.logs:
            log.close()
print(
    "Saved authentic automated browser recording. Human-operated submission video remains required."
)
