"""Generate a realistic demo activity dataset for the portfolio.

This is sample data shaped like a real tracker export (hours, coding hours,
keys pressed, lines written, per-tool and per-language time). Replace it with
real data from ActivityWatch / WakaTime / your own tracker when ready.

Run:  python scripts/generate_demo_data.py
"""

import json
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "activity.json"

END = date(2026, 12, 5)  # today
DAYS = 365  # a full year so the heatmap reads like a real contribution graph

TOOLS = [
    ("VS Code", 0.30),
    ("Android Studio", 0.18),
    ("Termux", 0.16),
    ("Terminal", 0.14),
    ("Chrome", 0.14),
    ("n8n", 0.08),
]

LANGUAGES = [
    ("Java", 0.30),
    ("Python", 0.24),
    ("JavaScript", 0.22),
    ("C", 0.14),
    ("HTML / CSS", 0.10),
]


def weighted_pick(pairs, k):
    names = [p[0] for p in pairs]
    weights = [p[1] for p in pairs]
    picked = []
    pool = list(zip(names, weights))
    for _ in range(k):
        if not pool:
            break
        total = sum(w for _, w in pool)
        r = random.uniform(0, total)
        upto = 0.0
        for i, (name, w) in enumerate(pool):
            upto += w
            if r <= upto:
                picked.append(name)
                pool.pop(i)
                break
    return picked


def label(hours):
    if hours >= 1:
        return f"{hours:.1f}h"
    return f"{int(hours * 60)}m"


def main():
    days = []
    for offset in range(DAYS - 1, -1, -1):
        d = END - timedelta(days=offset)
        weekday = d.strftime("%a")
        weekend = d.weekday() >= 5

        # ~8% off days (travel, exams, rest) — keep the latest day active
        if random.random() < 0.08 and offset != 0:
            hours = 0.0
            coding = 0.0
            keys = 0
            lines = 0
            tools = []
            languages = []
        else:
            trend = 1.0 + (DAYS - offset) / DAYS * 0.18  # gentle growth
            base = random.uniform(3.0, 8.5) if weekend else random.uniform(5.5, 12.5)
            hours = round(min(base * trend, 15.5), 1)
            coding = round(min(max(hours - random.uniform(2.0, 6.0), 0.0), 7.0), 1)
            keys = int(hours * random.uniform(1700, 2400))
            lines = int(coding * random.uniform(500, 1200))

            tool_count = random.choice([2, 3, 3, 4, 4, 5])
            tool_names = weighted_pick(TOOLS, tool_count)
            shares = sorted((random.uniform(0.4, 1.0) for _ in tool_names), reverse=True)
            total_share = sum(shares)
            tools = [
                {"name": name, "label": label(hours * share / total_share * random.uniform(0.75, 1.0))}
                for name, share in zip(tool_names, shares)
            ]

            if coding > 0.4:
                lang_count = random.choice([1, 2, 2, 3])
                lang_names = weighted_pick(LANGUAGES, lang_count)
                lang_shares = sorted((random.uniform(0.4, 1.0) for _ in lang_names), reverse=True)
                total_lang = sum(lang_shares)
                languages = [
                    {"name": name, "label": label(coding * share / total_lang)}
                    for name, share in zip(lang_names, lang_shares)
                ]
            else:
                languages = []

        # intensity level for the heatmap (0-4) from keys + lines
        score = keys / 1000 + lines / 1000
        if score <= 0:
            level = 0
        elif score < 18:
            level = 1
        elif score < 34:
            level = 2
        elif score < 50:
            level = 3
        else:
            level = 4

        days.append(
            {
                "date": d.isoformat(),
                "weekday": weekday,
                "long_date": "",
                "hours": hours,
                "hours_label": f"{hours:.1f}h",
                "coding_hours": coding,
                "keys_pressed": keys,
                "lines": lines,
                "tools": tools,
                "languages": languages,
                "level": level,
            }
        )

    # long_date formatting is platform dependent with %-d; rebuild portably
    for day in days:
        y, m, dd = day["date"].split("-")
        d = date(int(y), int(m), int(dd))
        day["long_date"] = f"{d.strftime('%B')} {d.day}, {d.year}"

    last30 = days[-30:]
    summary = {
        "days": len(days),
        "window_days": 30,
        "hours": round(sum(d["hours"] for d in last30), 1),
        "coding_hours": round(sum(d["coding_hours"] for d in last30), 1),
        "keys_pressed": sum(d["keys_pressed"] for d in last30),
        "lines": sum(d["lines"] for d in last30),
        "active_days": sum(1 for d in last30 if d["hours"] > 0),
        "best_day": max(last30, key=lambda d: d["hours"])["date"],
    }

    payload = {
        "generated": END.isoformat(),
        "source": "demo",
        "demo": True,
        "note": "Demo data generated for design preview. Replace with a real tracker export.",
        "summary": summary,
        "days": days,
    }

    OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {OUT} ({len(days)} days, {summary['hours']}h in last 30 days)")


if __name__ == "__main__":
    main()
