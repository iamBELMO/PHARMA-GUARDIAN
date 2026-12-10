"""Human-operated local credential retrieval. Never put output in submissions."""

import json
from .common import DATA

if __name__ == "__main__":
    path = DATA / "credentials.json"
    if not path.exists():
        raise SystemExit("Start the app first.")
    print(json.loads(path.read_text())["reviewer"])
