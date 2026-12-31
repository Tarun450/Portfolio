#!/usr/bin/env python3
"""Static preview builder — snapshots the real Flask app, never re-renders.

Every page is captured through the app's own routes (``test_client``), so
the preview cannot drift from the live site the way the old hand-written
renderer did. Captured HTML is adjusted only to work as static files when
served from the repo root (or opened as ``preview/index.html``):

* ``/static/...`` and test-client absolute URLs become ``../static/...``
* in-app links become ``index.html`` / ``projects.html`` / ``activity.html``
* ``data-preview`` on ``<html>`` tells visitor.js there is no /api/visit

Run:  python preview/build.py
Then open preview/index.html (or serve the repo root and visit /preview/).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

# No background sync may fire while snapshotting.
os.environ["AUTO_SYNC"] = "0"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import app  # noqa: E402

PAGES = {
    "index.html": "/",
    "projects.html": "/projects",
    "activity.html": "/activity",
    "404.html": "/no-such-page",
}

LINK_FIXES = [
    ('href="/#contact"', 'href="index.html#contact"'),
    ('href="/projects"', 'href="projects.html"'),
    ('href="/activity"', 'href="activity.html"'),
    ('href="/"', 'href="index.html"'),
]


def make_static_ready(html: str) -> str:
    """Rewrite Flask/test-client URLs for static file serving. Asserts each fix lands."""
    out = html.replace("http://localhost/", "../")
    out = out.replace('href="/static/', 'href="../static/').replace('src="/static/', 'src="../static/')
    for old, new in LINK_FIXES:
        out = out.replace(old, new)
    out = out.replace('<html lang="en"', '<html lang="en" data-preview', 1)

    assert 'href="/static/' not in out and 'src="/static/' not in out, "unrewritten /static URL left"
    assert 'href="/projects"' not in out and 'href="/activity"' not in out, "unrewritten page link left"
    assert "data-preview" in out, "data-preview marker missing"
    assert "../static/css/style.css" in out, "stylesheet link not rewritten"
    return out


def main() -> None:
    client = app.test_client()
    for name, path in PAGES.items():
        html = make_static_ready(client.get(path).get_data(as_text=True))
        (HERE / name).write_text(html, encoding="utf-8")
        print(f"wrote preview/{name} ({len(html):,} bytes)")


if __name__ == "__main__":
    main()
