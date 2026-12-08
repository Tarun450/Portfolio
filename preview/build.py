#!/usr/bin/env python3
"""Phase 1 preview builder — static HTML only, never imported by the Flask app.

Every content string is read from the same files the live site reads
(data/*.json, plus the nav/footer strings that live in templates/base.html).
Nothing is rewritten, shortened or invented.

Run:  python preview/build.py
Then open preview/index.html (or serve the repo root and visit /preview/).
"""

from __future__ import annotations

import html
import json
import shutil
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / "data"
YEAR = 2026  # matches current_year on the live build (Dec 2026)


# --------------------------------------------------------------------- utils

def esc(text) -> str:
    return html.escape(str(text), quote=False)


def load(name: str) -> dict:
    with open(DATA / name, encoding="utf-8") as fh:
        return json.load(fh)


def icon(name: str) -> str:
    paths = {
        "home": '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/>',
        "projects": '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
        "activity": '<path d="M3 12h4l3-8 4 16 3-8h4"/>',
        "contact": '<path d="M4 5h16v14H4z"/><path d="m4 7 8 6 8-6"/>',
        "github": '<path d="M9 19c-4 1.5-4-2.5-6-3m12 6v-3.9a3.4 3.4 0 0 0-.9-2.6c3-.3 6.2-1.5 6.2-6.7A5.2 5.2 0 0 0 18.8 4a4.9 4.9 0 0 0-.1-3.7S17.6 0 15 1.7a13.4 13.4 0 0 0-7 0C5.4 0 4.3.3 4.3.3A4.9 4.9 0 0 0 4.2 4 5.2 5.2 0 0 0 2.7 7.8c0 5.2 3.2 6.4 6.2 6.7a3.4 3.4 0 0 0-.9 2.6V21"/>',
        "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
        "external": '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><path d="M15 3h6v6"/><path d="M10 14 21 3"/>',
        "cert": '<circle cx="12" cy="8" r="6"/><path d="M8.2 13.5 7 22l5-3 5 3-1.2-8.5"/>',
        "info": '<circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16h.01"/>',
        "spark": '<path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1"/>',
        "chev-l": '<path d="M15 6l-6 6 6 6"/>',
        "chev-r": '<path d="M9 6l6 6-6 6"/>',
        "close": '<path d="M6 6l12 12M18 6 6 18"/>',
        "discord": '<path d="M21 11.5a8.4 8.4 0 0 1-9 8.4 9.6 9.6 0 0 1-3.3-.6L3 21l1.7-4.5A8.4 8.4 0 1 1 21 11.5z"/><path d="M8 10h.01M16 10h.01"/>',
        "leetcode": '<path d="M14 3 6 11l4 4 8-8"/><path d="m10 15 3 3 8-8"/>',
        "highlight": '<path d="M12 3v3M12 18v3M3 12h3M18 12h3"/><circle cx="12" cy="12" r="3"/>',
        "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/>',
        "moon": '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>',
    }
    return (
        f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        f'stroke-linecap="round" aria-hidden="true">{paths[name]}</svg>'
    )


def chip(text, kind: str = "", dot: bool = False) -> str:
    cls = "chip" + (f" chip-{kind}" if kind else "")
    inner = '<span class="chip-dot" aria-hidden="true"></span>' if dot else ""
    return f'<span class="{cls}">{inner}{esc(text)}</span>'


def status_kind(status: str) -> str:
    return {
        "Live": "good",
        "Awarded": "good",
        "In progress": "info",
        "Experiment": "warn",
        "Details pending": "",
    }.get(status, "")


def status_chip(status: str) -> str:
    return chip(status, status_kind(status), dot=True)


# --------------------------------------------------------------------- shell

def head(title: str, description: str, page_id: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en" data-preview>
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="{html.escape(description, quote=True)}">
  <meta name="theme-color" content="#f3f0e7" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#0d0f12" media="(prefers-color-scheme: dark)">
  <link rel="icon" href="../static/img/avatar.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:ital,wdth,wght@0,100..125,400..700;1,100..125,400..700&amp;family=JetBrains+Mono:wght@400;500&amp;display=swap">
  <link rel="stylesheet" href="assets/style.css">
  <script>
    (function () {{
      try {{
        var t = localStorage.getItem("tt_theme");
        if (t === "dark") document.documentElement.setAttribute("data-theme", "dark");
      }} catch (e) {{}}
      document.documentElement.classList.add("no-theme-transition");
      document.documentElement.classList.add("js");
    }})();
  </script>
</head>
<body class="page-{page_id}">"""


def rail(profile: dict, active: str) -> str:
    nav = [
        ("Home", "index.html", "home"),
        ("Projects", "projects.html", "projects"),
        ("Activity", "activity.html", "activity"),
        ("Contact", "index.html#contact", "contact"),
    ]
    links = []
    for label, href, ic in nav:
        cls = "rail-link active" if label.lower() == active else "rail-link"
        links.append(f'<a class="{cls}" href="{href}">{icon(ic)}{label}</a>')
    links.append(
        f'<a class="rail-link" href="{profile["links"]["github"]}" target="_blank" rel="noopener noreferrer">'
        f'{icon("github")}GitHub<span class="rail-arrow" aria-hidden="true">↗</span></a>'
    )
    return f"""
  <aside class="rail">
    <div class="me">
      <img class="me-photo" src="../static/img/avatar.png" width="92" height="92" alt="Portrait of {esc(profile['name'])}">
      <div>
        <div class="me-name">{esc(profile['name'])}</div>
        <div class="me-role">{esc(profile['tagline'])}</div>
      </div>
      <button class="themebtn" id="themeToggle" type="button" aria-label="Toggle dark mode" title="Toggle dark mode">
        <span class="tt-sun">{icon('sun')}</span>
        <span class="tt-moon">{icon('moon')}</span>
      </button>
    </div>

    <div class="rail-block" aria-label="Currently">
      <div class="rail-label">Currently</div>
      <div class="rail-list">
        <div class="rail-item">Learning dynamic programming</div>
        <div class="rail-item">Local LLM command assistant</div>
      </div>
    </div>

    <nav class="rail-nav" aria-label="Main">
      {''.join(links)}
    </nav>

    <div class="rail-foot" aria-label="Visitors" title="Visitors">
      <span class="vc-eye" aria-hidden="true"></span>
      <span data-visitor-count>–</span>
    </div>
  </aside>"""


def dock(active: str) -> str:
    items = [
        ("Home", "index.html", "home"),
        ("Projects", "projects.html", "projects"),
        ("Activity", "activity.html", "activity"),
    ]
    out = []
    for label, href, ic in items:
        cls = "dock-link active" if label.lower() == active else "dock-link"
        out.append(f'<a class="{cls}" href="{href}">{icon(ic)}<span>{label}</span></a>')
    out.append(
        f'<a class="dock-link" href="{PROFILE["links"]["github"]}" target="_blank" rel="noopener noreferrer">'
        f'{icon("github")}<span>GitHub</span></a>'
    )
    return f"""
  <nav class="dock" aria-label="Mobile">
    {''.join(out)}
  </nav>"""


def foot(profile: dict) -> str:
    return f"""
      <footer class="foot">
        <span>© {YEAR} {esc(profile['name'])}</span>
        <span>Flask &amp; Jinja · hand-written CSS</span>
        <a href="{profile['links']['github']}" target="_blank" rel="noopener noreferrer">github.com/{esc(profile['handle'])}</a>
      </footer>"""


def page(title: str, description: str, body: str, active: str,
         extra_scripts: str = "", page_id: str = "home") -> str:
    return (
        head(title, description, page_id)
        + f"""
<a class="skip" href="#main">Skip to content</a>

<div class="shell">"""
        + rail(PROFILE, active)
        + f"""
  <main class="main" id="main">
{body}
{foot(PROFILE)}
  </main>
</div>
"""
        + dock(active)
        + f"""
  <script src="assets/js/theme.js"></script>
  <script src="assets/js/nav.js"></script>
  <script src="assets/js/visitor.js"></script>
{extra_scripts}
</body>
</html>
"""
    )


# ---------------------------------------------------------------- components

def project_card(p: dict, detailed: bool = False) -> str:
    if p.get("thumb"):
        media = (
            f'<img src="../static/img/{p["thumb"]}" alt="Preview artwork for {esc(p["title"])}" '
            'loading="lazy" width="640" height="400">'
        )
    else:
        media = '<div class="thumb-empty">Preview pending</div>'

    links = []
    if p["links"].get("live"):
        links.append(
            f'<a class="plink" href="{p["links"]["live"]}" target="_blank" rel="noopener noreferrer">'
            f'{icon("external")}{"Live site" if detailed else "Live"}</a>'
        )
    if p["links"].get("repo"):
        links.append(
            f'<a class="plink" href="{p["links"]["repo"]}" target="_blank" rel="noopener noreferrer">'
            f'{icon("github")}{"Repository" if detailed else "Code"}</a>'
        )
    if not links:
        links.append('<span class="plink is-pending">Links pending</span>')

    title_tag = "h2" if detailed else "h3"
    body = [
        '<div class="pcard-top">',
        f'  {status_chip(p["status"])}',
        f'  <span class="pcard-year">{esc(p["year"])}</span>',
        "</div>",
        f'<{title_tag} class="pcard-title">{esc(p["title"])}</{title_tag}>',
        f'<p class="pcard-summary">{esc(p["summary"])}</p>',
    ]
    if detailed:
        body.append(f'<p class="pcard-desc">{esc(p["desc"])}</p>')
        if p.get("highlight"):
            body.append(
                f'<div class="pcard-note">{icon("highlight")}<span>{esc(p["highlight"])}</span></div>'
            )
    body.append('<div class="tag-row">'
                + "".join(f'<span class="chip">{esc(t)}</span>' for t in p["stack"])
                + "</div>")
    body.append('<div class="pcard-foot">')
    body.append(f'  <div class="plinks">{"".join(links)}</div>')
    if p.get("badge"):
        body.append(f'  <span class="chip">{esc(p["badge"])}</span>')
    body.append("</div>")

    return (
        '<article class="pcard reveal">'
        f'<div class="pcard-media">{media}</div>'
        f'<div class="pcard-body">{"".join(body)}</div>'
        "</article>"
    )


def sec_head(index: str, title: str, sub: str = "", link: str = "") -> str:
    """Unused helper kept out of the page flow."""
    return ""


def slug(text: str) -> str:
    return {
        "About": "about",
        "Skills": "skills",
        "Featured projects": "work",
        "Experience & achievements": "ach",
        "GitHub": "gh",
        "Learning journey": "learning",
        "Interests": "interests",
        "Experiments & ideas": "exp",
    }.get(text, "sec")


# ------------------------------------------------------------------- home

def build_home() -> str:
    p = PROFILE
    projects = load("projects.json")
    by_slug = {x["slug"]: x for x in projects["projects"]}
    featured = [by_slug[s] for s in projects["featured"] if s in by_slug]
    snapshot = json.loads((HERE / "_github_snapshot.json").read_text(encoding="utf-8"))

    facts = [
        ("Based in", p["location"]),
        ("Studying", f'B.Tech CSE · {p["education"]["year"]}'),
        ("Graduating", p["education"]["graduation"]),
    ]
    facts_html = "".join(
        f'<div class="fact"><dt class="fact-k">{esc(k)}</dt><dd class="fact-v">{esc(v)}</dd></div>'
        for k, v in facts
    )

    terminal = """
        <div class="console" role="img" aria-label="Terminal showing Tarun's profile summary">
          <div class="console-bar">
            <span class="cdot"></span><span class="cdot"></span><span class="cdot"></span>
            <span class="console-title">tarun@portfolio:~</span>
          </div>
          <div class="console-body">
            <div><span class="t-prompt">$</span> <span class="t-cmd">whoami</span></div>
            <div class="t-out">tarun — developer, CS student</div>
            <div><span class="t-prompt">$</span> <span class="t-cmd">cat focus.txt</span></div>
            <div class="t-out"><span class="t-key">web</span> · <span class="t-key">ai</span> · <span class="t-key">automation</span></div>
            <div><span class="t-prompt">$</span> <span class="t-cmd">ls projects/</span></div>
            <div class="t-out">scam-simulator/&nbsp; wifi-chat/</div>
            <div class="t-out">metrolist/&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; reddit-finder/</div>
            <div class="t-out">n8n-android/&nbsp;&nbsp;&nbsp; olive-oak/</div>
            <div><span class="t-prompt">$</span> <span class="t-cmd">open activity</span> <span class="t-cursor" aria-hidden="true"></span></div>
          </div>
        </div>"""

    hero = f"""
    <section class="hero" aria-labelledby="hero-title">
      <div class="hero-main enter">
        <div><span class="eyebrow">Portfolio — 2026</span></div>
        <h1 class="hero-name" id="hero-title">Tarun <br><em>Tripuragiri</em></h1>
        <p class="hero-lede">{esc(p['intro'])}</p>
        <div class="hero-actions">
          <a class="btn btn-solid" href="projects.html">View projects {icon('arrow')}</a>
          <a class="btn btn-line" href="#contact">Get in touch</a>
          <a class="btn btn-line btn-icon" href="{p['links']['github']}" target="_blank" rel="noopener noreferrer" aria-label="GitHub profile" title="GitHub">
            {icon('github')}<span class="btn-icon-label">GitHub</span>
          </a>
        </div>
      </div>

      <dl class="facts enter enter-3">
        {facts_html}
      </dl>

      <div class="hero-side enter enter-2">
        {terminal}
      </div>
    </section>
"""

    about = f"""
    <section class="sec reveal" id="about" aria-labelledby="about-title">
      <div class="sec-head">
        <span class="sec-no" aria-hidden="true">01</span>
        <div class="sec-title-group">
          <h2 class="sec-h" id="about-title">About</h2>
        </div>
      </div>

      <div class="about">
        <div>
          <div class="prose">
            {''.join(f'<p>{esc(x)}</p>' for x in p['bio'])}
          </div>
          <div class="tag-row" style="padding-top: 18px;">
            {''.join(f'<span class="chip">{esc(f)}</span>' for f in p['focus'])}
          </div>
        </div>

        <div class="spec">
          <div class="spec-head">Education</div>
          <div class="spec-school">{esc(p['education']['college'])}</div>
          <dl class="spec-rows">
            <div class="spec-row"><dt class="spec-k">Degree</dt><dd class="spec-v">{esc(p['education']['degree'])}</dd></div>
            <div class="spec-row"><dt class="spec-k">Year</dt><dd class="spec-v">{esc(p['education']['year'])}</dd></div>
            <div class="spec-row"><dt class="spec-k">Graduating</dt><dd class="spec-v">{esc(p['education']['graduation'])}</dd></div>
            <div class="spec-row"><dt class="spec-k">CGPA</dt><dd class="spec-v">{esc(p['education']['cgpa'])}</dd></div>
          </dl>
        </div>
      </div>
    </section>
"""

    groups = []
    for name, items in p["skills"].items():
        rows = "".join(
            f'<li class="sg-row"><span class="sg-skill">{esc(s["name"])}</span>'
            f'<span class="sg-level" data-level="{html.escape(str(s["level"]).lower(), quote=True)}">{esc(s["level"])}</span></li>'
            for s in items
        )
        groups.append(f"""
        <div class="skillgroup">
          <div class="sg-head">
            <h3 class="sg-name">{esc(name)}</h3>
            <span class="sg-count">{len(items)} items</span>
          </div>
          <ul class="sg-list">{rows}</ul>
        </div>""")

    skills = f"""
    <section class="sec reveal" id="skills" aria-labelledby="skills-title">
      <div class="sec-head">
        <span class="sec-no" aria-hidden="true">02</span>
        <div class="sec-title-group">
          <h2 class="sec-h" id="skills-title">Skills</h2>
          <p class="sec-sub">Honest levels — what I can actually work with today, not a wish list.</p>
        </div>
      </div>
      <div class="skills">{''.join(groups)}</div>
    </section>
"""

    work = f"""
    <section class="sec reveal" id="work" aria-labelledby="work-title">
      <div class="sec-head">
        <span class="sec-no" aria-hidden="true">03</span>
        <div class="sec-title-group">
          <h2 class="sec-h" id="work-title">Featured projects</h2>
        </div>
        <a class="sec-link" href="projects.html">All projects {icon('arrow')}</a>
      </div>
      <div class="project-grid">
        {''.join(project_card(x) for x in featured)}
      </div>
    </section>
"""

    certs = "".join(f"""
          <div class="cert">
            <span class="cert-icon" aria-hidden="true">{icon('cert')}</span>
            <div>
              <div class="cert-name">{esc(c['name'])}</div>
              <div class="cert-issuer">{esc(c['issuer'])}</div>
            </div>
          </div>""" for c in p["certs"])

    timeline = "".join(f"""
            <div class="tl-item{' is-now' if i == len(p['timeline']) - 1 else ''}">
              <span class="tl-year">{esc(t['year'])}</span>
              <div>
                <div class="tl-title">{esc(t['title'])}</div>
                <p class="tl-desc">{esc(t['desc'])}</p>
              </div>
            </div>""" for i, t in enumerate(p["timeline"]))

    ach = p["achievements"][0]
    achievements = f"""
    <section class="sec reveal" id="achievements" aria-labelledby="ach-title">
      <div class="sec-head">
        <span class="sec-no" aria-hidden="true">04</span>
        <div class="sec-title-group">
          <h2 class="sec-h" id="ach-title">Experience &amp; achievements</h2>
        </div>
      </div>

      <div class="split">
        <div class="stack-left">
          <div class="award">
            <span class="award-kicker">Hackathon · 2025</span>
            <div class="award-place">3<sup>rd</sup> place</div>
            <h3 class="award-title">{esc(ach['title'])}</h3>
            <p class="award-detail">{esc(ach['detail'])}</p>
            <div class="tag-row">
              <span class="chip chip-accent">Team lead</span>
              <span class="chip">4 members</span>
              <span class="chip">HackerRank</span>
              <span class="chip">MVGR</span>
            </div>
          </div>

          <div>
            <span class="mono muted">Certifications</span>
            <div class="certs">{certs}</div>
          </div>
        </div>

        <div class="tl-panel">
          <div class="tl-head">Timeline</div>
          <div class="timeline">{timeline}</div>
        </div>
      </div>
    </section>
"""

    stats = "".join(f"""
          <div class="gh-stat">
            <span class="gh-num">{esc(s['value'])}</span>
            <span class="gh-label">{esc(s['label'])}</span>
          </div>""" for s in snapshot["stats"])

    repos = "".join(f"""
            <a class="repo" href="{html.escape(r['href'], quote=True)}" target="_blank" rel="noopener noreferrer">
              <span class="repo-name">{esc(r['name'])}</span>
              <span class="repo-meta">
                {f"<span>{esc(r['language'])}</span>" if r.get('language') else ""}
                <span>★ {esc(r['stars'])}</span>
              </span>
            </a>""" for r in snapshot["repos"])

    github = f"""
    <section class="sec reveal" id="github" aria-labelledby="gh-title">
      <div class="sec-head">
        <span class="sec-no" aria-hidden="true">05</span>
        <div class="sec-title-group">
          <h2 class="sec-h" id="gh-title">GitHub</h2>
        </div>
        <a class="sec-link" href="{p['links']['github']}" target="_blank" rel="noopener noreferrer">@Tarun450 ↗</a>
      </div>

      <div class="gh">
        <div class="gh-stats">{stats}
        </div>
        <div class="repos">{repos}
        </div>
      </div>
    </section>
"""

    learn_kind = {"building": "good", "learning": "warn", "exploring": "info"}
    learning = "".join(f"""
        <div class="learn-item">
          {chip(l['status'], learn_kind.get(l['status'], ''))}
          <span class="learn-topic">{esc(l['topic'])}</span>
          <span class="learn-note">{esc(l['note'])}</span>
        </div>""" for l in p["learning"])

    interests = "".join(f"""
        <span class="interest">{icon('spark')}{esc(i)}</span>""" for i in p["interests"])

    contact = f"""
    <section class="sec reveal" id="contact" aria-labelledby="contact-title">
      <div class="contact">
        <span class="eyebrow">Contact</span>
        <h2 class="contact-title" id="contact-title">Let's build something <em>useful.</em></h2>
        <p class="contact-lede">
          I'm open to collaborations, open-source work, and interesting problems. The fastest way to reach me
          is GitHub or Discord — no contact form, no fake inbox.
        </p>
        <div class="contact-links">
          <a class="clink" href="{p['links']['github']}" target="_blank" rel="noopener noreferrer">
            {icon('github')}
            <span>
              <span class="clink-name">GitHub</span><br>
              <span class="clink-handle">@Tarun450</span>
            </span>
          </a>
          <a class="clink" href="{p['links']['discord']}" target="_blank" rel="noopener noreferrer">
            {icon('discord')}
            <span>
              <span class="clink-name">Discord</span><br>
              <span class="clink-handle">Profile link</span>
            </span>
          </a>
          <a class="clink" href="{p['links']['leetcode']}" target="_blank" rel="noopener noreferrer">
            {icon('leetcode')}
            <span>
              <span class="clink-name">LeetCode</span><br>
              <span class="clink-handle">Tarun_4509</span>
            </span>
          </a>
        </div>
      </div>
    </section>
"""

    body = hero + about + skills + work + achievements + github + f"""
    <section class="sec reveal" id="learning" aria-labelledby="learning-title">
      <div class="sec-head">
        <span class="sec-no" aria-hidden="true">06</span>
        <div class="sec-title-group">
          <h2 class="sec-h" id="learning-title">Learning journey</h2>
          <p class="sec-sub">What I'm actively working through right now.</p>
        </div>
      </div>
      <div class="learn">{learning}
      </div>
    </section>

    <section class="sec reveal" id="interests" aria-labelledby="interests-title">
      <div class="sec-head">
        <span class="sec-no" aria-hidden="true">07</span>
        <div class="sec-title-group">
          <h2 class="sec-h" id="interests-title">Interests</h2>
        </div>
      </div>
      <div class="interests">{interests}
      </div>
    </section>
""" + contact

    return page(
        "Tarun Tripuragiri — Developer",
        p["tagline"],
        body,
        active="home",
        page_id="home",
    )


# ------------------------------------------------------------------ projects

def build_projects() -> str:
    projects = load("projects.json")
    cards = "".join(project_card(x, detailed=True) for x in projects["projects"])

    experiments = "".join(f"""
        <div class="experiment">
          <span class="experiment-num">{i:02d}</span>
          <div>
            <div class="experiment-title">{esc(e['title'])}</div>
            <p class="experiment-desc">{esc(e['desc'])}</p>
          </div>
        </div>""" for i, e in enumerate(projects["experiments"], start=1))

    body = f"""
    <header class="page-head">
      <div class="page-head-main">
        <span class="eyebrow">Work</span>
        <h1 class="page-title">Projects</h1>
        <p class="page-sub">
          Everything here is real and statuses are accurate. Finished work, active builds, and
          experiments are labelled separately — no inflated claims.
        </p>
      </div>
    </header>

    <section class="projects-wrap" aria-label="All projects">
      <div class="project-grid project-grid--detailed">
        {cards}
      </div>
    </section>

    <section class="sec" aria-labelledby="exp-title">
      <div class="sec-head">
        <span class="sec-no" aria-hidden="true">+</span>
        <div class="sec-title-group">
          <h2 class="sec-h" id="exp-title">Experiments &amp; ideas</h2>
          <p class="sec-sub">Concepts and side explorations — not finished products.</p>
        </div>
      </div>
      <div class="experiments">{experiments}
      </div>
    </section>
"""
    return page(
        "Projects — Tarun Tripuragiri",
        "Web apps, Android experiments, and AI automation projects built by Tarun Tripuragiri.",
        body,
        active="projects",
        page_id="projects",
    )


# ------------------------------------------------------------------ activity

def build_heatmap(days: list[dict]) -> dict:
    if not days:
        return {"weeks": [], "months": []}
    parsed = [(d, date.fromisoformat(d["date"])) for d in days]
    lead = parsed[0][1].weekday()
    cells = [None] * lead + [d for d, _ in parsed]
    while len(cells) % 7:
        cells.append(None)
    weeks = [cells[i:i + 7] for i in range(0, len(cells), 7)]

    months = []
    prev = None
    for week in weeks:
        first = next((d for d in week if d), None)
        if not first:
            continue
        month = first["date"][:7]
        if month != prev:
            months.append({"label": first["long_date"].split(" ")[0][:3], "span": 1})
            prev = month
        else:
            months[-1]["span"] += 1
    return {"weeks": weeks, "months": months}


def build_activity() -> str:
    activity = load("activity.json")
    dsa = load("dsa.json")
    opencode = load("opencode.json")
    heatmap = build_heatmap(activity["days"])
    active = [d for d in activity["days"] if d["level"] > 0]
    latest = list(reversed(active[-7:]))
    s = activity["summary"]

    months = "".join(
        f'<span class="hm-month" style="width: {m["span"] * 14}px">{esc(m["label"])}</span>'
        for m in heatmap["months"]
    )

    weeks = []
    for week in heatmap["weeks"]:
        cells = []
        for day in week:
            if day:
                cls = "hm-cell" + (" has-detail" if day["level"] > 0 else "")
                cells.append(
                    f'<button type="button" class="{cls}" data-level="{day["level"]}" '
                    f'data-date="{day["date"]}" data-time="{esc(day["hours_label"])} active" '
                    f'data-long-date="{esc(day["long_date"])}" '
                    f'aria-label="{esc(day["long_date"])}: {esc(day["hours_label"])} active, '
                    f'{day["keys_pressed"]} keys, {day["lines"]} lines" tabindex="-1"></button>'
                )
            else:
                cells.append('<span class="hm-cell" style="visibility: hidden;"></span>')
        weeks.append('<div class="hm-week">' + "".join(cells) + "</div>")

    legend = "".join(
        f'<span class="hm-cell" data-level="{n}"></span>' for n in range(5)
    )

    day_cards = "".join(f"""
          <article class="idx-card">
            <header class="idx-strip">
              <span class="mono">{esc(d['date'])}</span>
              <span>{esc(d['weekday'])}</span>
            </header>
            <div class="idx-body">
              <ul class="day-list">
                <li>Active for <span class="mono">{esc(d['hours'])}h</span>.</li>
                <li>Coding for <span class="mono">{esc(d['coding_hours'])}h</span>.</li>
                <li>Pressed <span class="mono">{d['keys_pressed']:,}</span> keys.</li>
                <li>Wrote <span class="mono">{d['lines']:,}</span> lines.</li>
              </ul>
              {'<div class="tool-breakdown"><div class="tool-title">Time per tool</div><ul class="tool-list">' + "".join(f'<li><span class="tool-name">{esc(t["name"])}</span><span class="tool-time mono">{esc(t["label"])}</span></li>' for t in d["tools"][:4]) + '</ul></div>' if d.get("tools") else ''}
              <div style="margin-top: 12px;">
                <button type="button" class="hm-view" data-open-day="{esc(d['date'])}">View day</button>
              </div>
            </div>
          </article>""" for d in latest)

    topics_done = "".join(f'<span class="topic is-done">{esc(t)}</span>' for t in dsa["topics_done"])
    topics_learning = "".join(f'<span class="topic is-learning">{esc(t)}</span>' for t in dsa["topics_learning"])

    oc_kind = {"Building": "good", "Exploring": "warn", "Planned": "warn"}
    oc_cards = "".join(f"""
          <article class="oc-card">
            <div class="oc-top">
              <span class="mono muted">{esc(e['kind'])}</span>
              {chip(e['status'], oc_kind.get(e['status'], 'info'))}
            </div>
            <h3 class="oc-title">{esc(e['title'])}</h3>
            <p class="oc-desc">{esc(e['desc'])}</p>
            <div class="oc-tools">
              {''.join(f'<span class="chip">{esc(t)}</span>' for t in e['tags'])}
            </div>
          </article>""" for e in opencode["entries"])

    tools = "".join(f'<span class="chip">{esc(t)}</span>' for t in opencode["tools"])

    days_payload = json.dumps(
        [{
            "date": d["date"], "weekday": d["weekday"], "hours": d["hours"],
            "coding_hours": d["coding_hours"], "keys_pressed": d["keys_pressed"],
            "lines": d["lines"], "tools": d.get("tools", []),
            "languages": d.get("languages", []),
        } for d in activity["days"]],
        separators=(",", ":"),
    ).replace("</", "<\\/")

    active_label = "active day" if s["active_days"] == 1 else "active days"

    body = f"""
    <header class="page-head">
      <div class="page-head-main">
        <span class="eyebrow">Activity</span>
        <h1 class="page-title">What I'm actually doing</h1>
        <p class="page-sub">
          Coding telemetry, DSA progress, and AI-tool experiments — with a clear label on what's live
          and what's sample data.
        </p>
      </div>
      <div class="page-head-side">
        <span class="chip chip-good"><span class="chip-dot" aria-hidden="true"></span>Live · ActivityWatch + git</span>
        <span class="sync-note">Updated {esc(activity['generated'])}</span>
      </div>
    </header>

    <div class="stats reveal">
      <div class="stat">
        <span class="stat-k">Active time</span>
        <span class="stat-v">{esc(s['hours'])}<small>h</small></span>
        <span class="stat-sub">Last 30 days · {s['active_days']} {active_label}</span>
      </div>
      <div class="stat">
        <span class="stat-k">Coding time</span>
        <span class="stat-v">{esc(s['coding_hours'])}<small>h</small></span>
        <span class="stat-sub">Last 30 days · focused editor time</span>
      </div>
      <div class="stat">
        <span class="stat-k">Keys pressed</span>
        <span class="stat-v">{s['keys_pressed']:,}</span>
        <span class="stat-sub">Last 30 days</span>
      </div>
      <div class="stat">
        <span class="stat-k">Lines written</span>
        <span class="stat-v">{s['lines']:,}</span>
        <span class="stat-sub">Last 30 days</span>
      </div>
    </div>

    <div class="folder reveal">
      <div class="folder-nav" role="tablist" aria-label="Activity sections">
        <button class="folder-tab" role="tab" id="tab-coding" aria-controls="panel-coding" aria-selected="true" tabindex="0">Coding activity</button>
        <button class="folder-tab" role="tab" id="tab-dsa" aria-controls="panel-dsa" aria-selected="false" tabindex="-1">DSA</button>
        <button class="folder-tab" role="tab" id="tab-opencode" aria-controls="panel-opencode" aria-selected="false" tabindex="-1">OpenCode</button>
      </div>

      <div class="fpanels">
        <!-- ================= coding ================= -->
        <section class="fpanel" role="tabpanel" id="panel-coding" aria-labelledby="tab-coding" tabindex="0">
          <div class="hm-card card">
            <div class="hm-head">
              <span class="hm-title">Daily heatmap</span>
              <span class="hm-legend" aria-hidden="true">
                Less
                {legend}
                More
              </span>
            </div>

            <div class="hm-scroll">
              <div class="hm-inner">
                <div class="hm-months" aria-hidden="true">{months}</div>
                <div class="hm-grid" role="group" aria-label="Daily coding activity, darker means more keys and lines">
                  {''.join(weeks)}
                </div>
              </div>
            </div>

            <div class="hm-caption" hidden></div>
            <div class="hm-tip" hidden></div>
          </div>

          <div class="chart-card card">
            <div class="chart-head">
              <span class="chart-title">Trend</span>
              <div class="ranges" role="group" aria-label="Chart range">
                <button type="button" class="range-pill" data-range="30" aria-pressed="true">30d</button>
                <button type="button" class="range-pill" data-range="90" aria-pressed="false">90d</button>
                <button type="button" class="range-pill" data-range="all" aria-pressed="false">All</button>
              </div>
            </div>
            <div class="chart-wrap">
              <canvas id="activityChart" aria-label="Line chart of keys pressed, lines written, hours and coding hours" role="img"></canvas>
            </div>
          </div>

          <div class="idx-carousel">
            <div class="idx-head">
              <span class="chart-title">Latest day cards</span>
              <div class="idx-arrows">
                <button class="idx-arrow idx-arrow--prev" type="button" aria-label="Previous day card">
                  {icon('chev-l')}
                </button>
                <button class="idx-arrow idx-arrow--next" type="button" aria-label="Next day card">
                  {icon('chev-r')}
                </button>
              </div>
            </div>
            <div class="idx-cards">{day_cards}
            </div>
          </div>

          <p class="note">
            {icon('info')}
            <span>
              Synced {esc(activity['generated'])} from ActivityWatch and local git history — hours and tools from
              your desktop activity, lines from your commits. It refreshes automatically when this page is
              opened (or run <code>python scripts/sync_activity.py</code>).
            </span>
          </p>
        </section>

        <!-- ================= DSA ================= -->
        <section class="fpanel is-inactive" role="tabpanel" id="panel-dsa" aria-labelledby="tab-dsa" tabindex="0">
          <div class="dsa-grid">
            <div class="dsa-main">
              <span class="mono muted">LeetCode · {esc(dsa['username'])}</span>
              <div class="dsa-big">{dsa['reported_total']}<span>+</span></div>
              <p class="dsa-caption">problems solved — self-reported history</p>

              <div class="goal">
                <div class="goal-labels">
                  <span>{dsa['reported_total']} solved</span>
                  <span>Goal {dsa['goal']}</span>
                </div>
                <div class="goal-track" role="progressbar" aria-valuemin="0" aria-valuemax="{dsa['goal']}" aria-valuenow="{dsa['reported_total']}" aria-label="LeetCode goal progress">
                  <div class="goal-fill" style="width: {int(dsa['reported_total'] / dsa['goal'] * 100 // 1)}%;"></div>
                </div>
              </div>

              <p class="dsa-caption">{esc(dsa['focus'])}</p>

              <a class="btn btn-line btn-sm" href="{dsa['url']}" target="_blank" rel="noopener noreferrer">
                LeetCode profile
                {icon('external')}
              </a>
            </div>

            <div class="dsa-topics">
              <div class="topic-group">
                <span class="topic-label">Topics explored</span>
                <div class="topic-list">{topics_done}</div>
              </div>
              <div class="topic-group">
                <span class="topic-label">Currently learning</span>
                <div class="topic-list">{topics_learning}</div>
              </div>
              <p class="note">
                {icon('info')}
                <span>{esc(dsa['note'])}</span>
              </p>
            </div>
          </div>
        </section>

        <!-- ================= OpenCode ================= -->
        <section class="fpanel is-inactive" role="tabpanel" id="panel-opencode" aria-labelledby="tab-opencode" tabindex="0">
          <p class="lead">{esc(opencode['summary'])}</p>

          <div class="oc-grid">{oc_cards}
          </div>

          <div>
            <div class="mono muted" style="margin-bottom: 8px;">Tools in the stack</div>
            <div class="tag-row">{tools}</div>
          </div>
        </section>
      </div>
    </div>

    <div class="tool-modal" id="toolModal" aria-hidden="true">
      <div class="tool-modal-card" role="dialog" aria-modal="true" aria-labelledby="toolModalTitle">
        <div class="tool-modal-head">
          <span id="toolModalTitle">Day card</span>
          <button class="tool-modal-close" type="button" aria-label="Close day card">
            {icon('close')}
          </button>
        </div>
        <div class="tool-modal-body"></div>
      </div>
    </div>

    <script>
      const initialDaysData = {days_payload};
    </script>
"""

    scripts = """
  <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js" defer></script>
  <script src="assets/js/activity_chart.js" defer></script>
  <script src="assets/js/activity_heatmap.js" defer></script>
  <script src="assets/js/activity_modal.js" defer></script>
  <script src="assets/js/activity_tabs.js" defer></script>
  <script src="assets/js/day_card_carousel.js" defer></script>
"""
    return page(
        "Activity — Tarun Tripuragiri",
        "Coding activity, DSA progress, and OpenCode experiments.",
        body,
        active="activity",
        extra_scripts=scripts,
        page_id="activity",
    )


# ---------------------------------------------------------------------- 404

def build_404() -> str:
    body = """
    <div class="page-head" style="border-bottom: 0; padding-top: 48px;">
      <div class="page-head-main">
        <span class="eyebrow">404</span>
        <h1 class="page-title" style="max-width: 18ch;">That page took a different route.</h1>
        <p class="page-sub">
          The URL doesn't match anything on this site. The sidebar and bottom navigation still work.
        </p>
        <div class="hero-actions" style="margin-top: 18px;">
          <a class="btn btn-solid" href="index.html">Back home</a>
          <a class="btn btn-line" href="projects.html">See projects</a>
        </div>
      </div>
    </div>
"""
    return page("Page not found — Tarun Tripuragiri", "That page does not exist.", body, active="", page_id="404")


# -------------------------------------------------------------------- build

def copy_js() -> None:
    src = ROOT / "static" / "js"
    dst = HERE / "assets" / "js"
    dst.mkdir(parents=True, exist_ok=True)
    for name in [
        "theme.js", "nav.js", "activity_tabs.js",
        "activity_heatmap.js", "activity_modal.js", "day_card_carousel.js",
    ]:
        shutil.copyfile(src / name, dst / name)

    # visitor.js talks to the Flask endpoint; the static preview has no server,
    # so it keeps the dash instead of logging a failed POST. Nothing else changes.
    visitor = (src / "visitor.js").read_text(encoding="utf-8").replace(
        "  if (!els.length) return;",
        "  if (!els.length) return;\n"
        "  // PREVIEW ONLY: static build with no /api/visit endpoint.\n"
        "  if (document.documentElement.hasAttribute(\"data-preview\")) return;",
        1,
    )
    (dst / "visitor.js").write_text(visitor, encoding="utf-8")

    # visual-only adaptation: series colours come from the new tokens
    chart = (src / "activity_chart.js").read_text(encoding="utf-8")
    chart = chart.replace(
        """  var SERIES = {
    keys: "#f59e0b",
    lines: "#3b82f6",
    hours: "#8b5cf6",
    coding: "#10b981"
  };""",
        """  var SERIES = {
    keys: "#a33311",
    lines: "#274b8c",
    hours: "#7a4a05",
    coding: "#1b5a42"
  };""",
    )
    chart = chart.replace(
        """  function applyTheme() {
    if (!chart) return;
    var text = cssVar("--ink");""",
        """  function applyTheme() {
    if (!chart) return;
    SERIES.keys = cssVar("--accent") || SERIES.keys;
    SERIES.lines = cssVar("--info") || SERIES.lines;
    SERIES.hours = cssVar("--warn") || SERIES.hours;
    SERIES.coding = cssVar("--good") || SERIES.coding;
    chart.data.datasets[0].pointBackgroundColor = SERIES.keys;
    chart.data.datasets[0].pointBorderColor = SERIES.keys;
    chart.data.datasets[1].borderColor = SERIES.lines;
    chart.data.datasets[2].borderColor = SERIES.hours;
    chart.data.datasets[3].borderColor = SERIES.coding;
    var text = cssVar("--ink");""",
    )
    chart = chart.replace(
        """  document.addEventListener("DOMContentLoaded", function () {
    var canvas = document.getElementById("activityChart");""",
        """  document.addEventListener("DOMContentLoaded", function () {
    if (typeof Chart !== "undefined") {
      Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
      Chart.defaults.font.size = 11;
    }
    var canvas = document.getElementById("activityChart");""",
    )
    (dst / "activity_chart.js").write_text(chart, encoding="utf-8")


PROFILE = load("profile.json")


def main() -> None:
    copy_js()
    pages = {
        "index.html": build_home(),
        "projects.html": build_projects(),
        "activity.html": build_activity(),
        "404.html": build_404(),
    }
    for name, markup in pages.items():
        (HERE / name).write_text(markup, encoding="utf-8")
        print(f"wrote preview/{name} ({len(markup):,} bytes)")


if __name__ == "__main__":
    main()
