from content import ContentStore
from conftest import write_section


def test_activity_derived_at_load(data_dir):
    content = ContentStore(data_dir).load_all()
    days = content.activity["days"]
    assert len(days) == 2  # dateless day skipped
    d0, d1 = days
    assert d0["weekday"] == "Mon"
    assert d0["long_date"] == "January 5, 2026"
    assert d0["hours_label"] == "5.0h"
    assert d0["level"] == 3 and d0["active"] is True  # legacy wrong values recomputed
    assert d0["tools"] == [{"name": "VS Code", "label": "1.5h"}]
    assert d0["languages"] == [{"name": "Python", "label": "10 lines"}]
    # git-only day: Active day (any measurement), level stays 0
    assert d1["active"] is True and d1["level"] == 0
    # legacy label-only entries tolerated
    assert d1["tools"] == [{"name": "Legacy", "label": "2.0h"}]
    assert d1["languages"] == [{"name": "Java", "label": "1,234 lines"}]
    # summary recomputed (not the bogus stored one); git-only day counts
    s = content.activity["summary"]
    assert s["active_days"] == 2 and s["hours"] == 5.0 and s["best_day"] == "2026-01-05"
    assert "bogus" not in s


def test_missing_and_malformed_sections_degrade(data_dir):
    (data_dir / "dsa.json").unlink()
    write_section(data_dir, "opencode.json", "{malformed")
    content = ContentStore(data_dir).load_all()
    assert content.dsa["reported_total"] == 0 and content.dsa["goal"] >= 1  # template-safe
    assert content.opencode == {"summary": "", "entries": [], "tools": []}
    assert content.profile["name"] == "Test"  # other sections unaffected


def test_missing_activity_degrades_to_zeroed_shape(data_dir):
    (data_dir / "activity.json").unlink()
    content = ContentStore(data_dir).load_all()
    assert content.activity["days"] == []
    assert content.activity["summary"]["active_days"] == 0
    assert content.activity["summary"]["best_day"] is None


def test_missing_profile_degrades_to_template_safe_shape(data_dir):
    (data_dir / "profile.json").unlink()
    p = ContentStore(data_dir).load_all().profile
    for key in ("name", "title", "tagline", "intro", "location", "handle"):
        assert p[key] == ""
    assert p["links"]["github"] == ""
    assert p["education"]["college"] == ""
    assert p["skills"] == {} and p["achievements"] == [] and p["certs"] == []


def test_featured_uses_slug_list_only(data_dir):
    content = ContentStore(data_dir).load_all()
    assert [p["slug"] for p in content.featured_projects()] == ["a"]


def test_status_vocabularies_normalized(data_dir):
    content = ContentStore(data_dir).load_all()
    by_slug = {p["slug"]: p for p in content.projects["projects"]}
    assert by_slug["a"]["status_class"] == "chip-good"
    assert by_slug["b"]["status_class"] == "chip-info"  # unknown -> defined fallback
    assert by_slug["c"]["status_class"] == ""  # known neutral
    entries = content.opencode["entries"]
    assert [e["status_class"] for e in entries] == ["chip-accent", "chip-warn", "chip-info"]


def test_skill_levels_normalized(data_dir):
    skills = ContentStore(data_dir).load_all().profile["skills"]["Languages"]
    assert skills[0]["data_level"] == "good"  # normalized case, known token
    assert skills[1]["data_level"] is None  # unknown token -> no attribute


def test_achievement_defaults_shaped(data_dir):
    ach = ContentStore(data_dir).load_all().profile["achievements"][0]
    assert ach["kicker"] == "" and ach["place"] == "" and ach["chips"] == []
