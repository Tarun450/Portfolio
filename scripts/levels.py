"""Re-derive heatmap levels in data/activity.json in place.

The level definitions themselves live in ``activity.py`` (one definition,
used by every writer). This script is only the CLI adapter:

    python scripts/levels.py

It rewrites only the ``level`` and ``active`` fields of data/activity.json,
so the heatmap updates without needing a fresh ActivityWatch sync.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from activity import MAX_LEVEL, apply_levels  # noqa: E402

OUT = ROOT / "data" / "activity.json"


def main() -> None:
    data = json.loads(OUT.read_text(encoding="utf-8"))
    data["days"] = apply_levels(data.get("days") or [])
    OUT.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    counts = {lv: 0 for lv in range(MAX_LEVEL + 1)}
    for day in data["days"]:
        counts[day["level"]] = counts.get(day["level"], 0) + 1
    spread = "  ".join(f"L{lv}:{counts[lv]}" for lv in range(MAX_LEVEL + 1))
    print(f"Re-levelled {len(data['days'])} days  {spread}")


if __name__ == "__main__":
    main()
