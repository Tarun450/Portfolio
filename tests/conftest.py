import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

MINIMAL = {
    "profile.json": {
        "name": "Test",
        "title": "Dev",
        "tagline": "Tag",
        "links": {"github": "https://example.com"},
        "education": {"college": "C", "degree": "D", "year": "Y", "graduation": "G", "cgpa": "1"},
        "skills": {"Languages": [{"name": "Python", "level": "Good"}, {"name": "Go", "level": "expert"}]},
        "achievements": [{"title": "A", "detail": "D"}],
    },
    "projects.json": {
        "projects": [
            {"slug": "a", "status": "Live"},
            {"slug": "b", "status": "Something New"},
            {"slug": "c", "status": "Details pending"},
        ],
        "featured": ["a", "missing-slug"],
        "experiments": [],
    },
    "activity.json": {
        "generated": "2026-01-06",
        "generated_at": "2026-01-06T00:00:00+00:00",
        "source": "test",
        "demo": False,
        "note": "",
        "summary": {"bogus": True},
        "days": [
            {
                "date": "2026-01-05", "hours": 5.0, "coding_hours": 2.0,
                "keys_pressed": 100, "lines": 10,
                "tools": [{"name": "VS Code", "seconds": 5400}],
                "languages": [{"name": "Python", "lines": 10}],
                # legacy derived fields with wrong values: must be ignored/recomputed
                "weekday": "XXX", "long_date": "wrong", "hours_label": "wrong",
                "level": 0, "active": False,
            },
            {
                "date": "2026-01-06", "hours": 0, "coding_hours": 0,
                "keys_pressed": 0, "lines": 7,
                "tools": [{"name": "Legacy", "label": "2.0h"}],
                "languages": [{"name": "Java", "label": "1,234 lines"}],
            },
            {"hours": 9, "coding_hours": 9, "keys_pressed": 9, "lines": 9},  # no date: skipped
        ],
    },
    "dsa.json": {
        "username": "u", "reported_total": 1, "goal": 10, "focus": "f",
        "url": "https://x", "note": "n", "topics_done": ["a"], "topics_learning": [],
    },
    "opencode.json": {
        "summary": "s",
        "entries": [
            {"kind": "k", "status": "Building", "title": "t", "desc": "d", "tags": []},
            {"kind": "k", "status": "Exploring", "title": "t2", "desc": "d", "tags": []},
            {"kind": "k", "status": "Weird", "title": "t3", "desc": "d", "tags": []},
        ],
        "tools": [],
    },
}


def write_section(data_dir: Path, name: str, content) -> None:
    text = content if isinstance(content, str) else json.dumps(content)
    (data_dir / name).write_text(text, encoding="utf-8")


@pytest.fixture
def data_dir(tmp_path):
    for name, content in MINIMAL.items():
        write_section(tmp_path, name, content)
    return tmp_path
