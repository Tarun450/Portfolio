"""Tarun's portfolio — a small Flask app.

All content lives in data/*.json so the site can be updated without touching
templates. Run with:  python app.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime
from pathlib import Path

from flask import Flask, Response, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

# Optional: set SITE_URL in production so canonical/OG/sitemap URLs are absolute.
SITE_URL = os.environ.get("SITE_URL", "").rstrip("/")
GITHUB_USER = "Tarun450"
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")


def load_json(name: str) -> dict:
    with open(DATA_DIR / name, encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------- data access

def get_profile() -> dict:
    return load_json("profile.json")


def get_projects() -> dict:
    return load_json("projects.json")


def get_activity() -> dict:
    return load_json("activity.json")


def get_dsa() -> dict:
    return load_json("dsa.json")


def get_opencode() -> dict:
    return load_json("opencode.json")


def featured_projects(projects: dict) -> list[dict]:
    by_slug = {p["slug"]: p for p in projects["projects"]}
    return [by_slug[s] for s in projects["featured"] if s in by_slug]


def build_heatmap(days: list[dict]) -> dict:
    """Group consecutive days into Monday-aligned week columns + month labels."""
    from datetime import date as _date

    if not days:
        return {"weeks": [], "months": []}

    parsed = [(d, _date.fromisoformat(d["date"])) for d in days]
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


def day_is_active(day: dict) -> bool:
    """Any tracked activity — hours, keystrokes or commits.

    Separate from ``level`` so git-only days (before ActivityWatch was
    installed) keep their detail card while showing as an empty cell.
    """
    return bool(day.get("active", day["level"] > 0))


def latest_days(days: list[dict], count: int = 7) -> list[dict]:
    active = [d for d in days if day_is_active(d)]
    return list(reversed(active[-count:]))


# ---------------------------------------------------------------- auto sync

# Opening the activity page refreshes the data in the background when it is
# older than this. The page always renders immediately from what is on disk.
SYNC_EVERY = 600  # seconds
_sync_lock = threading.Lock()
_sync_last_attempt = 0.0


def activity_is_stale(activity: dict) -> bool:
    if activity.get("demo", True):
        return False  # never overwrite demo data automatically
    stamp = activity.get("generated_at")
    if not stamp:
        return True
    try:
        generated = datetime.fromisoformat(stamp)
    except ValueError:
        return True
    return time.time() - generated.timestamp() > SYNC_EVERY


def run_sync(timeout: int = 180) -> tuple[bool, str]:
    """Run scripts/sync_activity.py. Returns (ok, message)."""
    try:
        result = subprocess.run(
            [sys.executable, str(BASE_DIR / "scripts" / "sync_activity.py")],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return False, "Sync timed out."
    except (OSError, subprocess.SubprocessError) as exc:
        return False, str(exc)
    if result.returncode != 0:
        lines = [ln.strip() for ln in (result.stderr or result.stdout or "").splitlines() if ln.strip()]
        return False, lines[-1] if lines else f"Sync exited with code {result.returncode}."
    return True, "ok"


# Local syncs only work where ActivityWatch is running. Free hosts have no
# ActivityWatch, so we probe for it once and cache the answer.
AW_URL = "http://127.0.0.1:5600/api/0/info"
_aw_cache: dict = {"checked": False, "ok": False}


def activitywatch_reachable() -> bool:
    """True when a local ActivityWatch answers (i.e. we can run syncs)."""
    if _aw_cache["checked"]:
        return _aw_cache["ok"]
    if os.environ.get("AUTO_SYNC", "") == "0":
        ok = False  # hard-disable switch
    else:
        try:
            with urllib.request.urlopen(AW_URL, timeout=1) as res:
                ok = res.status == 200
        except OSError:
            ok = False
    _aw_cache["checked"] = True
    _aw_cache["ok"] = ok
    return ok


def maybe_sync_activity(activity: dict) -> None:
    """Run scripts/sync_activity.py once in the background if data is old.

    Only runs when a local ActivityWatch answers, so free hosts (which have
    none) never spawn failing background threads — they just serve the
    committed data/activity.json until the next manual upload.
    """
    global _sync_last_attempt
    if not activitywatch_reachable():
        return
    if not activity_is_stale(activity):
        return
    if time.time() - _sync_last_attempt < SYNC_EVERY:
        return
    if not _sync_lock.acquire(blocking=False):
        return
    _sync_last_attempt = time.time()

    def run() -> None:
        try:
            run_sync()
        finally:
            _sync_lock.release()

    threading.Thread(target=run, name="activity-sync", daemon=True).start()


# ---------------------------------------------------------------- github cache

_gh_cache: dict = {"at": 0.0, "data": None}
_gh_lock = threading.Lock()
GH_TTL = 600  # 10 minutes


def fetch_github() -> dict | None:
    """Best-effort public GitHub stats. Returns None when unavailable."""
    with _gh_lock:
        if _gh_cache["data"] is not None and time.time() - _gh_cache["at"] < GH_TTL:
            return _gh_cache["data"]

    headers = {"Accept": "application/vnd.github+json", "User-Agent": "tarun-portfolio"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"

    try:
        def get(url: str):
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=4) as res:
                return json.loads(res.read().decode("utf-8"))

        user = get(f"https://api.github.com/users/{GITHUB_USER}")
        repos = get(f"https://api.github.com/users/{GITHUB_USER}/repos?sort=pushed&per_page=30")
        data = {
            "user": {
                "login": user.get("login"),
                "name": user.get("name"),
                "bio": user.get("bio"),
                "avatar_url": user.get("avatar_url"),
                "html_url": user.get("html_url"),
                "public_repos": user.get("public_repos", 0),
                "followers": user.get("followers", 0),
                "following": user.get("following", 0),
            },
            "repos": [
                {
                    "name": r["name"],
                    "description": r.get("description"),
                    "html_url": r["html_url"],
                    "language": r.get("language"),
                    "stars": r.get("stargazers_count", 0),
                    "forks": r.get("forks_count", 0),
                    "updated_at": r.get("pushed_at") or r.get("updated_at"),
                    "fork": r.get("fork", False),
                }
                for r in repos
                if not r.get("fork")
            ][:8],
        }
        with _gh_lock:
            _gh_cache.update(at=time.time(), data=data)
        return data
    except Exception:
        with _gh_lock:
            if _gh_cache["data"] is not None:
                return _gh_cache["data"]  # stale is better than nothing
        return None


# ---------------------------------------------------------------- visitor store

VISITORS_FILE = DATA_DIR / "visitors.json"
_visit_lock = threading.Lock()


def _load_visitors() -> dict:
    try:
        with open(VISITORS_FILE, encoding="utf-8") as fh:
            data = json.load(fh)
            return {"unique": int(data.get("unique", 0)), "views": int(data.get("views", 0))}
    except (OSError, ValueError):
        return {"unique": 0, "views": 0}


def _save_visitors(data: dict) -> None:
    try:
        with open(VISITORS_FILE, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
    except OSError:
        pass  # read-only filesystems still serve the count


# ---------------------------------------------------------------- routes

@app.template_filter("datelabel")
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


@app.context_processor
def inject_globals():
    return {
        "site_url": SITE_URL,
        "current_year": time.gmtime().tm_year,
        "profile": get_profile(),
        "can_sync": activitywatch_reachable(),
    }


@app.route("/")
def home():
    profile = get_profile()
    projects = get_projects()
    github = fetch_github()
    return render_template(
        "home.html",
        page="home",
        title=f"{profile['name']} — {profile['title']}",
        description=profile["tagline"],
        featured=featured_projects(projects),
        experiments=projects["experiments"],
        github=github,
        activity=get_activity(),
    )


@app.route("/projects")
def projects_page():
    projects = get_projects()
    return render_template(
        "projects.html",
        page="projects",
        title="Projects — Tarun Tripuragiri",
        description="Web apps, Android experiments, and AI automation projects built by Tarun Tripuragiri.",
        all_projects=projects["projects"],
        experiments=projects["experiments"],
    )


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


@app.route("/activity")
def activity_page():
    activity = get_activity()
    maybe_sync_activity(activity)
    return render_template(
        "activity.html",
        page="activity",
        title="Activity — Tarun Tripuragiri",
        description="Coding activity, DSA progress, and OpenCode experiments.",
        activity=activity,
        days_json=compact_days(activity["days"]),
        heatmap=build_heatmap(activity["days"]),
        latest=latest_days(activity["days"], 7),
        dsa=get_dsa(),
        opencode=get_opencode(),
    )


@app.post("/api/visit")
def api_visit():
    payload = request.get_json(silent=True) or {}
    first = bool(payload.get("first"))
    with _visit_lock:
        data = _load_visitors()
        data["views"] += 1
        if first:
            data["unique"] += 1
        _save_visitors(data)
    return jsonify(count=data["unique"], views=data["views"])


@app.post("/api/sync")
def api_sync():
    """Force a sync now (the "Refresh data" button on /activity)."""
    global _sync_last_attempt
    if not activitywatch_reachable():
        return jsonify(ok=False, error="No local ActivityWatch — upload data manually instead."), 409
    if not _sync_lock.acquire(blocking=False):
        return jsonify(ok=False, error="A sync is already running. Try again in a moment."), 429
    try:
        _sync_last_attempt = time.time()
        ok, message = run_sync()
    finally:
        _sync_lock.release()
    if not ok:
        return jsonify(ok=False, error=message), 502
    return jsonify(ok=True)


@app.route("/robots.txt")
def robots():
    base = SITE_URL or request.url_root.rstrip("/")
    body = f"User-agent: *\nAllow: /\n\nSitemap: {base}/sitemap.xml\n"
    return Response(body, mimetype="text/plain")


@app.route("/sitemap.xml")
def sitemap():
    base = SITE_URL or request.url_root.rstrip("/")
    pages = [
        ("", "1.0", "weekly"),
        ("/projects", "0.8", "monthly"),
        ("/activity", "0.6", "weekly"),
    ]
    urls = "".join(
        f"<url><loc>{base}{path}</loc><changefreq>{freq}</changefreq><priority>{prio}</priority></url>"
        for path, prio, freq in pages
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"{urls}</urlset>"
    )
    return Response(xml, mimetype="application/xml")


@app.errorhandler(404)
def not_found(_err):
    return render_template(
        "404.html",
        page="404",
        title="Page not found — Tarun Tripuragiri",
        description="That page does not exist.",
    ), 404


if __name__ == "__main__":
    app.run(debug=True, port=5000)
