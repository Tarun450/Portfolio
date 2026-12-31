import json
from datetime import date
from pathlib import Path

import generate_demo_data
import sync_activity as SA


def test_sync_build_entries_emits_raw_only():
    day = date(2026, 1, 5)
    aw = {
        "active_by_day": {day: 3600.0},
        "coding_seconds": {day: 1800.0},
        "keys_by_day": {day: 50},
        "tool_seconds": {day: {"VS Code": 3600.0}},
        "window_count": 3,
    }
    entries = SA.build_entries(aw, {day: 12}, {day: {"Python": 12}}, day, day)
    assert len(entries) == 1
    e = entries[0]
    assert e == {
        "date": "2026-01-05", "hours": 1.0, "coding_hours": 0.5,
        "keys_pressed": 50, "lines": 12,
        "tools": [{"name": "VS Code", "seconds": 3600.0}],
        "languages": [{"name": "Python", "lines": 12}],
    }


def test_demo_generator_emits_raw_only(tmp_path, monkeypatch):
    out = tmp_path / "activity.json"
    monkeypatch.setattr(generate_demo_data, "OUT", out)
    generate_demo_data.main()
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["demo"] is True
    assert "summary" not in payload
    assert len(payload["days"]) == 365
    day = payload["days"][-1]
    assert set(day) == {"date", "hours", "coding_hours", "keys_pressed", "lines", "tools", "languages"}
    for tool in day["tools"]:
        assert set(tool) == {"name", "seconds"}
    for lang in day.get("languages", []):
        assert set(lang) == {"name", "lines"}
