"""Site content: the one load seam for data/*.json.

This module owns each file's schema. Writers (sync, demo data) emit raw
measurements only; everything derived — weekday, long_date, labels,
level/active, summary, featured resolution, status/skill vocabularies —
is computed here, at load (see docs/adr/0001-derive-activity-at-load.md).
Legacy derived keys stored by older writers are ignored and recomputed.

Failure mode: a missing or malformed file degrades that section to a
zeroed, template-safe shape and warns on stderr; other sections (and the
404 page) still render. Reads are uncached — editing a JSON file is
reflected on the next request.

Pure derivations (levels, summary, label formatting) live in
``activity.py``; this module owns load, schema, and vocabulary.
"""

from __future__ import annotations

import copy
import json
import sys
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from activity import (
    apply_levels,
    fmt_hours,
    fmt_minutes,
    summarize,
)

# --- vocabularies owned at this seam ---------------------------------------

PROJECT_STATUS_CLASS = {
    "Awarded": "chip-good",
    "Completed": "chip-good",
    "Live": "chip-good",
    "In progress": "chip-info",
    "Experiment": "chip-warn",
    "Details pending": "",
}
OPENCODE_STATUS_CLASS = {
    "Building": "chip-accent",
    "Exploring": "chip-warn",
    "Planned": "chip-warn",
}
SKILL_LEVELS = {"good", "intermediate", "beginner", "learning"}  # tokens defined in style.css

# --- zeroed section shapes (template-safe defaults) ------------------------

PROFILE_DEFAULT: dict = {
    "name": "", "title": "", "tagline": "", "intro": "", "location": "", "handle": "",
    "education": {"college": "", "degree": "", "year": "", "graduation": "", "cgpa": ""},
    "links": {"github": "", "discord": "", "leetcode": ""},
    "skills": {}, "bio": [], "focus": [],
    "certs": [], "achievements": [], "timeline": [], "learning": [], "interests": [],
    "currently": [], "terminal_projects": [],
}
PROJECTS_DEFAULT: dict = {"projects": [], "experiments": [], "featured": []}
ACTIVITY_DEFAULT: dict = {
    "generated": "", "generated_at": "", "source": "", "demo": True, "note": "",
    "days": [],
}
DSA_DEFAULT: dict = {
    "username": "", "reported_total": 0, "goal": 1, "focus": "", "url": "", "note": "",
    "topics_done": [], "topics_learning": [],
}
OPENCODE_DEFAULT: dict = {"summary": "", "entries": [], "tools": []}


@dataclass(frozen=True)
class Content:
    profile: dict
    projects: dict
    activity: dict
    dsa: dict
    opencode: dict

    def featured_projects(self) -> list[dict]:
        """Featured order comes from the slug list only (canonical relation)."""
        by_slug = {p.get("slug"): p for p in self.projects.get("projects", [])}
        return [by_slug[s] for s in self.projects.get("featured", []) if s in by_slug]


def _with_defaults(default: dict, loaded) -> dict:
    """Loaded values win; missing keys fall back to the zeroed skeleton."""
    if not isinstance(loaded, dict):
        return copy.deepcopy(default)
    out = copy.deepcopy(default)
    for key, value in loaded.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _with_defaults(out[key], value)
        else:
            out[key] = value
    return out


def _float(value, default=0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _int(value, default=0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def _warn(name: str, exc: Exception) -> None:
    print(f"warning: content file {name} unavailable ({exc}); serving zeroed section", file=sys.stderr)


# --- per-section normalization ---------------------------------------------


def _normalize_profile(profile: dict) -> dict:
    skills = {}
    for group, items in (profile.get("skills") or {}).items():
        shaped = []
        for item in items or []:
            if not isinstance(item, dict):
                continue
            level = str(item.get("level", ""))
            shaped.append({
                **item,
                "name": str(item.get("name", "")),
                "level": level,
                "data_level": level.lower() if level.lower() in SKILL_LEVELS else None,
            })
        skills[group] = shaped
    profile["skills"] = skills

    achievements = []
    for ach in profile.get("achievements") or []:
        if not isinstance(ach, dict):
            continue
        achievements.append({
            "title": "", "detail": "", "kicker": "", "place": "", "chips": [],
            **ach,
        })
    profile["achievements"] = achievements

    terminal = []
    for line in profile.get("terminal_projects") or []:
        if not isinstance(line, dict):
            continue
        terminal.append({
            "left": str(line.get("left", "")),
            "right": str(line.get("right", "")),
            "gap": _int(line.get("gap"), 1),
        })
    profile["terminal_projects"] = terminal
    return profile


def _normalize_projects(projects: dict) -> dict:
    shaped = []
    for p in projects.get("projects") or []:
        if not isinstance(p, dict):
            continue
        status = str(p.get("status", ""))
        shaped.append({**p, "status": status,
                       "status_class": PROJECT_STATUS_CLASS.get(status, "chip-info")})
    projects["projects"] = shaped
    return projects


def _shape_tools(raw_tools) -> list[dict]:
    shaped = []
    for t in raw_tools or []:
        if not isinstance(t, dict) or not t.get("name"):
            continue
        if "seconds" in t:
            label = fmt_minutes(_float(t.get("seconds")))
        elif t.get("label"):
            label = str(t["label"])  # legacy stored label, tolerated
        else:
            continue
        shaped.append({"name": str(t["name"]), "label": label})
    return shaped


def _shape_languages(raw_languages) -> list[dict]:
    shaped = []
    for lang in raw_languages or []:
        if not isinstance(lang, dict) or not lang.get("name"):
            continue
        if "lines" in lang:
            label = f"{_int(lang.get('lines')):,} lines"
        elif lang.get("label"):
            label = str(lang["label"])  # legacy stored label, tolerated
        else:
            continue
        shaped.append({"name": str(lang["name"]), "label": label})
    return shaped


def _normalize_activity(activity: dict) -> dict:
    days = []
    for raw in activity.get("days") or []:
        if not isinstance(raw, dict):
            continue
        try:
            day_date = date.fromisoformat(str(raw.get("date", ""))[:10])
        except ValueError:
            continue  # dateless/malformed day: skip, keep the rest
        hours = round(_float(raw.get("hours")), 1)
        shaped = {
            "date": day_date.isoformat(),
            "weekday": day_date.strftime("%a"),
            "long_date": f"{day_date.strftime('%B')} {day_date.day}, {day_date.year}",
            "hours": hours,
            "hours_label": fmt_hours(hours),
            "coding_hours": round(_float(raw.get("coding_hours")), 1),
            "keys_pressed": _int(raw.get("keys_pressed")),
            "lines": _int(raw.get("lines")),
            "tools": _shape_tools(raw.get("tools")),
            "languages": _shape_languages(raw.get("languages")),
        }
        days.append(shaped)
    activity["days"] = apply_levels(days)
    activity["summary"] = summarize(days)
    return activity


def _normalize_dsa(dsa: dict) -> dict:
    dsa["reported_total"] = _int(dsa.get("reported_total"))
    dsa["goal"] = max(1, _int(dsa.get("goal"), 1))  # template divides by goal
    return dsa


def _normalize_opencode(opencode: dict) -> dict:
    entries = []
    for e in opencode.get("entries") or []:
        if not isinstance(e, dict):
            continue
        status = str(e.get("status", ""))
        entries.append({**e, "status": status,
                        "status_class": OPENCODE_STATUS_CLASS.get(status, "chip-info")})
    opencode["entries"] = entries
    return opencode


# --- the seam ----------------------------------------------------------------


class ContentStore:
    """Loads and shapes all content sections from one data directory."""

    def __init__(self, data_dir: Path):
        self._data_dir = Path(data_dir)

    def load_all(self) -> Content:
        return Content(
            profile=self._load("profile.json", PROFILE_DEFAULT, _normalize_profile),
            projects=self._load("projects.json", PROJECTS_DEFAULT, _normalize_projects),
            activity=self._load("activity.json", ACTIVITY_DEFAULT, _normalize_activity),
            dsa=self._load("dsa.json", DSA_DEFAULT, _normalize_dsa),
            opencode=self._load("opencode.json", OPENCODE_DEFAULT, _normalize_opencode),
        )

    def _load(self, name: str, default: dict, normalize) -> dict:
        try:
            with open(self._data_dir / name, encoding="utf-8") as fh:
                loaded = json.load(fh)
        except (OSError, ValueError) as exc:
            _warn(name, exc)
            loaded = None
        return normalize(_with_defaults(default, loaded))
