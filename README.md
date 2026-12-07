# Tarun — Portfolio

A server-rendered personal portfolio built with Flask + Jinja, vanilla JavaScript, and Chart.js.
No build step, no framework, no trackers. Content lives in `data/*.json`.

## Run

```bash
pip install -r requirements.txt
python app.py
# open http://127.0.0.1:5000
```

## Structure

```
app.py                  routes, GitHub cache, visitor counter, sitemap/robots
data/
  profile.json          name, bio, education, skills, timeline, certs, links
  projects.json         featured projects + experiments
  activity.json         demo coding telemetry (365 days)
  dsa.json              LeetCode history, topics, goal
  opencode.json         AI tooling / OpenCode work log
  visitors.json         first-party visit counter (starts at 0)
  tracker.json          sync config: repos, author email, timezone
templates/
  base.html             shell: sidebar, mobile nav, meta, JSON-LD
  _macros.html          project card + status chip macros
  home.html             hero, about, skills, projects, achievements, contact
  projects.html         all projects + experiments
  activity.html         coding heatmap/chart, DSA, OpenCode tabs
  404.html              not-found page
static/
  css/                  theme tokens, layout, components, per-page styles
  js/                   theme, reveal, visitor, chart, heatmap, modal, tabs
  img/                  SVG artwork + PNG social cover
scripts/
  generate_demo_data.py regenerates the demo data/activity.json
  sync_activity.py      pulls real ActivityWatch + git data into data/activity.json
  make_assets.py        regenerates the SVG thumbnails and avatar
  make_og.py            rasterises the 1200x630 OG cover to PNG
update_activity.bat     double-click refresh of the activity data
```

## Updating content

- **Text and facts** → edit `data/profile.json` and `data/projects.json`.
- **Activity** → run `python scripts/sync_activity.py` (see "Real activity data" above). To import
  your own export instead, replace `data/activity.json`; the shape is:

  ```json
  {
    "generated": "2026-12-05",
    "source": "activitywatch+git",
    "demo": false,
    "summary": { "hours": 0, "coding_hours": 0, "keys_pressed": 0, "lines": 0, "active_days": 0 },
    "days": [
      {
        "date": "2026-12-05", "weekday": "Sat", "long_date": "December 5, 2026",
        "hours": 9.1, "hours_label": "9.1h", "coding_hours": 6.4,
        "keys_pressed": 16472, "lines": 6664, "level": 2,
        "tools": [{ "name": "VS Code", "label": "3.4h" }],
        "languages": [{ "name": "Java", "label": "2.6h" }]
      }
    ]
  }
  ```

  `level` is 0–4 and controls the heatmap intensity. The chart, tiles, and day cards derive
  everything else from these fields. 365 days fills the heatmap the way a contribution graph
  should; the summary tiles always describe the last 30 days.

- **DSA** → `data/dsa.json`. The count is labelled "self-reported" in the UI; only claim what is true.
- **OpenCode** → `data/opencode.json` (entries + tool list).

## Real activity data (ActivityWatch + git)

The activity page ships with **demo data** until you run the sync. The amber "Demo data"
chip is driven by `"demo": true` in `data/activity.json`; syncing writes `"demo": false`
and the page switches to a green "Live" chip automatically.

1. **Install ActivityWatch** — https://activitywatch.net/downloads/ — and leave it running.
   It records which window is focused and whether you are AFK.

2. **Keystroke counts (optional).** ActivityWatch does not bundle `aw-watcher-input`, so install
   it from source. It counts key presses only — never which keys:

   ```bash
   python -m pip install aw-client pynput click tzdata
   python -m pip install "git+https://github.com/ActivityWatch/aw-watcher-afk.git"
   python -m pip install "git+https://github.com/ActivityWatch/aw-watcher-input.git"
   ```

   Then start it hidden: `pythonw -m aw_watcher_input`. On this machine it is already installed
   and a shortcut in the Startup folder launches it at login.

3. **Run the sync** from this folder:

   ```bash
   python scripts/sync_activity.py
   ```

   It reads ActivityWatch's local API (`http://127.0.0.1:5600`), scans your git repos for
   commits in the last 365 days, and rewrites `data/activity.json`. Nothing leaves the machine.

   Double-clicking `update_activity.bat` does the same thing.

4. **It also syncs itself.** Opening `/activity` checks whether the data is older than 10 minutes
   and, if so, runs the sync in a background thread while the page renders from the previous
   snapshot. The next visit shows the fresh numbers. Set `AUTO_SYNC=0` to turn this off.

   The **Refresh data** button next to the Live chip runs the sync immediately
   (`POST /api/sync`) and reloads the page when it finishes.

   Task Scheduler is optional (creating a task needs admin rights). If you want one anyway:
   daily trigger, program `python`, arguments pointing at `scripts/sync_activity.py`, start-in
   this folder.

Useful flags: `--days 365`, `--dry-run`, `--repo PATH` (repeatable), `--scan-root PATH`,
`--aw-url URL`, `--tools "VS Code,OpenCode"`, `--out FILE`.

If ActivityWatch is not running, the script **exits without writing**, so the site never
shows invented numbers. If it finds no activity at all, it also refuses unless you pass
`--allow-empty`.

### Optional config: `data/tracker.json`

```json
{
  "repos": ["C:/Users/tarun/code/project-a"],
  "scan_root": "C:/Users/tarun/Documents",
  "authors": ["you@example.com"],
  "timezone": "Asia/Kolkata",
  "coding_apps": ["Zed", "Fleet"],
  "app_aliases": { "zed.exe": "Zed" },
  "tools": ["VS Code", "Antigravity", "Unsloth AI Studio", "OpenCode", "Android Studio"],
  "tool_title_rules": { "unsloth": "Unsloth AI Studio", "opencode": "OpenCode" }
}
```

The file that ships here scans `C:/Users/tarun/Documents`, so all local project repos are
included. `authors` is important: cloned repos contain other people's commits, and without the
filter their lines would be counted as yours. It defaults to your `git config user.email`.

`coding_apps` extends the built-in editor/terminal list used for "coding time"; `app_aliases`
maps executable names to friendly labels.

`tools` is a whitelist for the "Time per tool" list on the day cards and day modal. When set,
every other app (browser, explorer, chat…) is dropped and only those names are written to
`data/activity.json`. Leave it out to show the top 5 apps of every day instead.

`tool_title_rules` maps a window-title substring to a tool name. This is what lets tools that run
inside another window show up on their own: Unsloth in a browser tab, OpenCode in a terminal.
The rule is checked before the app name, and then the whitelist is applied. Override the
whitelist per run with `--tools "VS Code,Android Studio"`.

### How each number is produced

| Field | Source |
|---|---|
| Active time | ActivityWatch `not-afk` intervals (falls back to window durations) |
| Coding time | Same intervals, limited to editor/terminal apps |
| Time per tool | Window events clipped to active time, grouped by app |
| Keys pressed | `aw-watcher-input` press counts |
| Lines written | `git log --numstat` additions across your repos |
| Languages | Additions grouped by file extension |
| Heatmap level | Same formula as the demo generator, from keys + lines |

## Configuration

- `SITE_URL` — set to your production origin (e.g. `https://tarun.dev`) so canonical, OG, and
  sitemap URLs are absolute. Until it is set, OG tags fall back to the request origin and the
  canonical link is omitted entirely (no made-up domain).
- `GITHUB_TOKEN` — optional; raises the GitHub API rate limit for the live stats card.
  If the API is unreachable, the card falls back to a link instead of breaking.

## Notes on honesty

The site intentionally labels demo data, pending projects, and self-reported DSA counts.
Keep those labels accurate when you update the content — the design is built around them.

---

## Deploy to a free host (Railway / Render / Fly.io / Koyeb)

The same Flask app runs on any host that can run `gunicorn app:app`. The deployed instance
**does not** have your ActivityWatch, so it simply serves the committed `data/activity.json`
until you upload a fresh one.

### One-time setup

1. Create a **new repository** containing only the `portfolio/` folder (or copy it into your
   existing site repo).  
   ```bash
   git init
   git add .
   git commit -m "initial portfolio"
   git remote add origin https://github.com/you/portfolio.git
   git push -u origin main
   ```

2. Add the repo to **Railway / Render / Fly.io / Koyeb** — they all auto-detect the `Procfile`
   and run `gunicorn app:app`. No Dockerfile needed.

3. Set the environment variable `SITE_URL=https://your-app.up.railway.app` (or whatever your
   host gives you) so OG/sitemap/canonical URLs are absolute.

### Daily workflow — upload your real activity

You said you're ready to update the data every day. The simplest way:

```bash
# 1. On your machine, run the sync (reads local ActivityWatch + git):
python scripts/sync_activity.py

# 2. Commit the updated JSON and push — the live site picks it up automatically:
git add data/activity.json
git commit -m "chore: daily activity update 2026-12-05"
git push
```

**Or just double-click `push_update.bat`** — it runs the sync, commits if anything changed,
and pushes in one go. (It only works once the folder is its own git repo.)

What happens on the deployed site:
- The Activity page reads `data/activity.json` from the repo — exactly the numbers you just
  synced.
- The green chip says **Live · ActivityWatch + git** and the "Updated" line shows the date
  from the JSON (e.g. `Updated 2026-12-05`).
- The **Refresh data** button is hidden (no ActivityWatch on the server). Visitors see the
  snapshot you uploaded.
- If you skip a day, the site just keeps showing the last uploaded data — honest and simple.

### What does NOT run on the hosted site (by design)

| Feature | Why |
|---|---|
| Auto-sync on page load | No ActivityWatch reachable; disabled automatically. |
| "Refresh data" button | Calls `POST /api/sync` which needs ActivityWatch; returns 409 with a friendly message. |
| Visitor counter writes | On ephemeral filesystems (Vercel, Render free tier) the write silently no-ops; the read still works. |
| GitHub stats card | Works if you set `GITHUB_TOKEN` in the host's env vars. |

### If you use Vercel instead

Vercel doesn't run Flask natively; you'd need `@vercel/python` or convert to a static export.
Railway/Render/Fly/Koyeb are the frictionless path — they run the exact same `gunicorn app:app`
that you run locally.
