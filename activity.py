"""Activity domain — pure computation, no I/O.

One definition of ``level``/``active``, heatmap shaping, day serialization,
and the 30-day summary, used by the Flask app and every writer script
(sync, demo data, levels CLI). Heatmap levels are an absolute scale of
tracked hours, so a shade always means the same thing:

    0                 no tracked time
    1   under 2h
    2   2h  - under 4h
    3   4h  - under 6h
    4   6h and more

Dependencies: in-process only. Testable directly through this interface.
"""

from __future__ import annotations

import json
from datetime import date, datetime

# (cut_hours, level) pairs, ascending. The first cut a day does NOT reach wins.
LEVEL_CUTS = ((2.0, 1), (4.0, 2), (6.0, 3))
MAX_LEVEL = 4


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


def day_is_active(day: dict) -> bool:
    """View-side check: trust the stored ``active`` flag when present.

    Writer-produced data always carries ``active`` (see ``apply_levels``);
    the recomputed check covers days written before that field existed.
    """
    return bool(day.get("active", day.get("level", 0) > 0))


def apply_levels(days: list[dict]) -> list[dict]:
    """Return new day dicts with ``level`` and ``active`` set. Inputs untouched."""
    return [
        {**day, "level": level_for_hours(day.get("hours") or 0), "active": is_active(day)}
        for day in days
    ]


def summarize(days: list[dict]) -> dict:
    """30-day summary block stored in activity.json. One definition for every writer."""
    last30 = days[-30:]
    return {
        "days": len(days),
        "window_days": 30,
        "hours": round(sum(d.get("hours", 0) for d in last30), 1),
        "coding_hours": round(sum(d.get("coding_hours", 0) for d in last30), 1),
        "keys_pressed": sum(d.get("keys_pressed", 0) for d in last30),
        "lines": sum(d.get("lines", 0) for d in last30),
        "active_days": sum(1 for d in last30 if is_active(d)),
        "best_day": max(last30, key=lambda d: d.get("hours", 0))["date"]
        if any(d.get("hours", 0) > 0 for d in last30)
        else None,
    }


def raw_day(day: date, *, hours: float, coding_hours: float, keys_pressed: int,
            lines: int, tools: list[dict] | None = None,
            languages: list[dict] | None = None) -> dict:
    """One writer-side day record: raw measurements only, no derived fields.

    Derived display fields (weekday, long_date, labels, level, active,
    summary) are computed at load by the content seam — writers never
    compute them. ``tools`` entries are ``{name, seconds}`` and
    ``languages`` entries are ``{name, lines}``.
    """
    return {
        "date": day.isoformat(),
        "hours": round(float(hours), 1),
        "coding_hours": round(float(coding_hours), 1),
        "keys_pressed": int(keys_pressed),
        "lines": int(lines),
        "tools": [{"name": t["name"], "seconds": t["seconds"]} for t in (tools or [])],
        "languages": [{"name": l["name"], "lines": int(l["lines"])} for l in (languages or [])],
    }


def fmt_minutes(seconds: float) -> str:
    minutes = int(round(seconds / 60))
    if minutes < 60:
        return f"{minutes}m"
    return f"{minutes / 60:.1f}h"


def fmt_hours(hours: float) -> str:
    if hours >= 1:
        return f"{hours:.1f}h"
    return f"{int(round(hours * 60))}m"


def build_heatmap(days: list[dict]) -> dict:
    """Group consecutive days into Monday-aligned week columns + month labels."""
    if not days:
        return {"weeks": [], "months": []}

    parsed = [(d, date.fromisoformat(d["date"])) for d in days]
    first = parsed[0][1]
    lead = first.weekday()  # 0 = Monday

    cells: list[dict | None] = [None] * lead + [d for d, _ in parsed]
    while len(cells) % 7:
        cells.append(None)

    weeks = [cells[i : i + 7] for i in range(0, len(cells), 7)]

    months = []
    prev_month = None
    for week in weeks:
        first_day = next((d for d in week if d), None)
        if not first_day:
            continue
        month = first_day["date"][:7]
        if month != prev_month:
            months.append({"label": first_day["long_date"].split(" ")[0][:3], "span": 1})
            prev_month = month
        else:
            months[-1]["span"] += 1

    return {"weeks": weeks, "months": months}


def latest_days(days: list[dict], count: int = 7) -> list[dict]:
    active = [d for d in days if day_is_active(d)]
    return list(reversed(active[-count:]))


def compact_days(days: list[dict]) -> str:
    """Serialise only the fields the chart and day modal read.

    The heatmap cells already carry their own labels, so shipping the full
    day objects (long dates, pre-formatted hour strings) would duplicate them.
    """
    payload = [
        {
            "date": d["date"],
            "weekday": d["weekday"],
            "hours": d["hours"],
            "coding_hours": d["coding_hours"],
            "keys_pressed": d["keys_pressed"],
            "lines": d["lines"],
            "tools": d.get("tools", []),
            "languages": d.get("languages", []),
        }
        for d in days
    ]
    return json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")


def datelabel(value) -> str:
    """ISO date or datetime -> '14 Dec 2026'. Falls back to the raw string."""
    if not value:
        return ""
    text = str(value).strip()
    date_part = text[:10]
    try:
        parsed = datetime.strptime(date_part, "%Y-%m-%d")
    except (ValueError, TypeError):
        return text
    return parsed.strftime("%d %b %Y")
