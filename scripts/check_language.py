"""Optional live model smoke test. No database writes or injected responses."""

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from guardian.language import interpret  # noqa: E402


async def main():
    results = []
    for goal, objective, branch, days in [
        ("Prevent stockouts in Branch B PG-001 over 30 days.", "stockout", "B", 30),
        (
            "Help me avoid empty shelves at Branch B for PG-002 over the next two weeks.",
            "stockout",
            "B",
            14,
        ),
        ("Reduce expiry waste in Branch A for PG-003 over 14 days.", "expiry", "A", 14),
    ]:
        result = await interpret(goal)
        c = result["config"]
        assert result["source"].startswith("Ollama"), result
        assert (c["objective"], c["branches"], c["horizon"]) == (objective, [branch], days), result
        results.append({"goal": goal, **result})
    print(json.dumps(results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
