"""Heatmap intensity levels — one definition, used by every writer.

Levels are an absolute scale of tracked machine time, so a shade always means
the same thing no matter how quiet or busy the surrounding days are:

    0                 no tracked time
    1   under 2h
    2   2h  - under 4h
    3   4h  - under 6h
    4   6h and more

Tune LEVEL_CUTS below, then re-derive the stored data in place:

    python scripts/levels.py

That rewrites only the ``level`` and ``active`` fields of data/activity.json,
so the heatmap updates without needing a fresh ActivityWatch sync.
"""

from __future__ import annotations

import json
from pathlib import Path

# (cut_hours, level) pairs, ascending. The first cut a day does NOT reach wins.
LEVEL_CUTS = ((2.0, 1), (4.0, 2), (6.0, 3))
MAX_LEVEL = 4

OUT = Path(__file__).resolve().parent.parent / "data" / "activity.json"


def level_for_hours(hours: float) -> int:
    """Map tracked active hours to a 0-4 heatmap intensity."""
    if not hours or hours <= 0:
        return 0
    for cut, level in LEVEL_CUTS:
        if hours < cut:
            return level
    return MAX_LEVEL


def is_active(day: dict) -> bool:
    """Did any source see this day at all?

    Kept separate from ``level``: days tracked by git only (before
    ActivityWatch was installed) have 0 hours but real commits, so they stay
    clickable for their detail card while rendering as an empty cell. The
    heatmap never invents time that was not tracked.
    """
    return (
        (day.get("hours") or 0) > 0
        or (day.get("keys_pressed") or 0) > 0
        or (day.get("lines") or 0) > 0
    )


def apply_levels(days: list[dict]) -> None:
    """Set ``level`` and ``active`` on every day dict, in place."""
    for day in days:
        day["level"] = level_for_hours(day.get("hours") or 0)
        day["active"] = is_active(day)


def main() -> None:
    data = json.loads(OUT.read_text(encoding="utf-8"))
    days = data.get("days") or []
    apply_levels(days)
    OUT.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    counts = {lv: 0 for lv in range(MAX_LEVEL + 1)}
    for day in days:
        counts[day["level"]] = counts.get(day["level"], 0) + 1
    spread = "  ".join(f"L{lv}:{counts[lv]}" for lv in range(MAX_LEVEL + 1))
    print(f"Re-levelled {len(days)} days  {spread}")


if __name__ == "__main__":
    main()
