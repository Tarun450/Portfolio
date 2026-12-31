from datetime import date

import activity as A


def test_level_cuts():
    assert [A.level_for_hours(h) for h in (0, 0.5, 1.9, 2, 3.9, 4, 5.9, 6, 20)] == [0, 1, 1, 2, 2, 3, 3, 4, 4]


def test_active_day_is_any_measurement():
    assert A.is_active({"hours": 0, "keys_pressed": 0, "lines": 7}) is True
    assert A.is_active({"hours": 0, "keys_pressed": 5, "lines": 0}) is True
    assert A.is_active({"hours": 0, "keys_pressed": 0, "lines": 0}) is False


def test_summarize_counts_active_days_by_any_measurement():
    days = [
        {"date": "2026-01-05", "hours": 2.0, "coding_hours": 1.0, "keys_pressed": 0, "lines": 0},
        {"date": "2026-01-06", "hours": 0, "coding_hours": 0, "keys_pressed": 0, "lines": 9},
        {"date": "2026-01-07", "hours": 0, "coding_hours": 0, "keys_pressed": 0, "lines": 0},
    ]
    s = A.summarize(days)
    assert s["active_days"] == 2
    assert s["lines"] == 9


def test_raw_day_shape():
    raw = A.raw_day(
        date(2026, 1, 5), hours=2.25, coding_hours=1.0, keys_pressed=42, lines=7,
        tools=[{"name": "VS Code", "seconds": 5400}],
        languages=[{"name": "Python", "lines": 7}],
    )
    assert raw == {
        "date": "2026-01-05", "hours": 2.2, "coding_hours": 1.0,
        "keys_pressed": 42, "lines": 7,
        "tools": [{"name": "VS Code", "seconds": 5400}],
        "languages": [{"name": "Python", "lines": 7}],
    }
    assert "level" not in raw and "weekday" not in raw and "hours_label" not in raw


def test_heatmap_monday_aligned():
    hm = A.build_heatmap([
        {"date": "2026-01-05", "long_date": "January 5, 2026"},  # Monday
        {"date": "2026-01-06", "long_date": "January 6, 2026"},
    ])
    assert hm["weeks"][0][0]["date"] == "2026-01-05"
    assert hm["months"] == [{"label": "Jan", "span": 1}]
