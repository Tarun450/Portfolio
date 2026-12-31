"""Tarun's portfolio — Flask routes only.

All behavior lives in deep Modules behind small interfaces:
``content`` (data/*.json), ``activity`` (heatmap shaping),
``github`` (cached GitHub stats), ``syncing`` (background sync),
``visitors`` (counter store). This file is the composition root that
wires them to routes. Run with:  python app.py
"""

from __future__ import annotations

import os
import time
from pathlib import Path

from flask import Flask, Response, g, jsonify, render_template, request

from activity import build_heatmap, compact_days, datelabel, latest_days
from content import ContentStore
from github import GitHubClient
from syncing import ActivitySync
from visitors import JsonVisitorStore

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

# Optional: set SITE_URL in production so canonical/OG/sitemap URLs are absolute.
SITE_URL = os.environ.get("SITE_URL", "").rstrip("/")
GITHUB_USER = "Tarun450"
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")

# Composition root: one Adapter per seam, reachable via app.extensions.
app.extensions["content_store"] = ContentStore(DATA_DIR)
app.extensions["github_client"] = GitHubClient(GITHUB_USER, token=GITHUB_TOKEN)
app.extensions["activity_sync"] = ActivitySync()
app.extensions["visitor_store"] = JsonVisitorStore(DATA_DIR / "visitors.json")


def get_content():
    """Content snapshot for this request (fresh from disk each request)."""
    if not hasattr(g, "content"):
        g.content = app.extensions["content_store"].load_all()
    return g.content


@app.template_filter("datelabel")
def datelabel_filter(value) -> str:
    return datelabel(value)


@app.context_processor
def inject_globals():
    return {
        "site_url": SITE_URL,
        "current_year": time.gmtime().tm_year,
        "profile": get_content().profile,
        "can_sync": app.extensions["activity_sync"].can_sync(),
    }


@app.route("/")
def home():
    content = get_content()
    profile = content.profile
    return render_template(
        "home.html",
        page="home",
        title=f"{profile['name']} — {profile['title']}",
        description=profile["tagline"],
        featured=content.featured_projects(),
        experiments=content.projects["experiments"],
        github=app.extensions["github_client"].fetch(),
        activity=content.activity,
    )


@app.route("/projects")
def projects_page():
    projects = get_content().projects
    return render_template(
        "projects.html",
        page="projects",
        title="Projects — Tarun Tripuragiri",
        description="Web apps, Android experiments, and AI automation projects built by Tarun Tripuragiri.",
        all_projects=projects["projects"],
        experiments=projects["experiments"],
    )


@app.route("/activity")
def activity_page():
    content = get_content()
    activity = content.activity
    app.extensions["activity_sync"].maybe_sync(activity)
    return render_template(
        "activity.html",
        page="activity",
        title="Activity — Tarun Tripuragiri",
        description="Coding activity, DSA progress, and OpenCode experiments.",
        activity=activity,
        days_json=compact_days(activity["days"]),
        heatmap=build_heatmap(activity["days"]),
        latest=latest_days(activity["days"], 7),
        dsa=content.dsa,
        opencode=content.opencode,
    )


@app.post("/api/visit")
def api_visit():
    payload = request.get_json(silent=True) or {}
    data = app.extensions["visitor_store"].record(bool(payload.get("first")))
    return jsonify(count=data["unique"], views=data["views"])


@app.post("/api/sync")
def api_sync():
    """Force a sync now (the "Refresh data" button on /activity)."""
    result = app.extensions["activity_sync"].force_sync()
    if result.status == "unreachable":
        return jsonify(ok=False, error=result.message), 409
    if result.status == "busy":
        return jsonify(ok=False, error=result.message), 429
    if result.status == "failed":
        return jsonify(ok=False, error=result.message), 502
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
