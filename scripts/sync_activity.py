"""Sync your real activity into data/activity.json.

Sources:
  * ActivityWatch (local, free)  -> active hours, per-app time, keystrokes
  * git history                  -> lines written per day and per language

Nothing leaves this machine. Run it whenever you want to refresh the page:

    python scripts/sync_activity.py

ActivityWatch must be installed and running (https://activitywatch.net).
If it is not reachable, the script refuses to write and leaves the existing
data/activity.json untouched, so the site never shows invented numbers.

Optional config: data/tracker.json

    {
      "repos": ["C:/Users/you/code/project-a", "C:/Users/you/code/project-b"],
      "scan_root": "C:/Users/you/code",
      "timezone": "Asia/Kolkata",
      "coding_apps": ["Fleet", "Zed"],
      "app_aliases": { "zed.exe": "Zed" },
      "tools": ["VS Code", "OpenCode"],
      "tool_title_rules": { "unsloth": "Unsloth" }
    }

Every key is optional; without it the script auto-discovers git repos under
the portfolio's parent folder and uses your system timezone.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date, datetime, time, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = DATA / "activity.json"
CONFIG = DATA / "tracker.json"

AW_DEFAULT = "http://127.0.0.1:5600"
AW_DOWNLOAD = "https://activitywatch.net/downloads/"

# Apps that count as focused coding time. Extend via config "coding_apps".
CODING_APPS = {
    "VS Code", "Cursor", "Android Studio", "IntelliJ IDEA", "PyCharm",
    "Sublime Text", "Visual Studio", "Windows Terminal", "PowerShell",
    "Command Prompt", "Termux", "Vim", "Neovim", "Emacs", "Jupyter",
    "Xcode", "Fleet", "Zed", "OpenCode", "Warp", "iTerm",
}

APP_ALIASES = {
    "code": "VS Code",
    "code.exe": "VS Code",
    "code - insiders": "VS Code",
    "cursor": "Cursor",
    "cursor.exe": "Cursor",
    "studio64.exe": "Android Studio",
    "android studio": "Android Studio",
    "idea64.exe": "IntelliJ IDEA",
    "pycharm64.exe": "PyCharm",
    "sublime_text.exe": "Sublime Text",
    "sublime text": "Sublime Text",
    "devenv.exe": "Visual Studio",
    "windowsterminal.exe": "Windows Terminal",
    "windows terminal": "Windows Terminal",
    "wt.exe": "Windows Terminal",
    "powershell.exe": "PowerShell",
    "pwsh.exe": "PowerShell",
    "cmd.exe": "Command Prompt",
    "conhost.exe": "Command Prompt",
    "termux": "Termux",
    "com.termux": "Termux",
    "chrome.exe": "Chrome",
    "google chrome": "Chrome",
    "msedge.exe": "Edge",
    "firefox.exe": "Firefox",
    "explorer.exe": "File Explorer",
    "notepad.exe": "Notepad",
    "notepad++.exe": "Notepad++",
    "discord.exe": "Discord",
    "spotify.exe": "Spotify",
    "obsidian.exe": "Obsidian",
    "notion.exe": "Notion",
    "postman.exe": "Postman",
    "docker desktop.exe": "Docker",
    "figma.exe": "Figma",
    "zoom.exe": "Zoom",
}

LANGUAGE_BY_EXT = {
    ".py": "Python", ".java": "Java", ".c": "C", ".h": "C",
    ".cpp": "C++", ".cc": "C++", ".hpp": "C++", ".cs": "C#",
    ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript",
    ".html": "HTML/CSS", ".css": "HTML/CSS", ".scss": "HTML/CSS",
    ".kt": "Kotlin", ".dart": "Dart", ".go": "Go", ".rs": "Rust",
    ".rb": "Ruby", ".php": "PHP", ".sh": "Shell", ".sql": "SQL",
    ".swift": "Swift", ".lua": "Lua",
}

SKIP_DIRS = {
    "node_modules", "vendor", "dist", "build", ".venv", "venv",
    "__pycache__", ".git", "target", "out", "bin", "obj",
}

SKIP_FILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock",
    "cargo.lock", "composer.lock", "gemfile.lock",
}


# ---------------------------------------------------------------- helpers

def resolve_tz(name: str | None):
    if name:
        try:
            from zoneinfo import ZoneInfo

            return ZoneInfo(name)
        except Exception:
            print(f"! Unknown timezone {name!r}; using the system timezone.")
    return datetime.now().astimezone().tzinfo


def fetch_json(url: str):
    with urllib.request.urlopen(url, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def merge_intervals(intervals: list[tuple[float, float]]) -> list[tuple[float, float]]:
    merged: list[tuple[float, float]] = []
    for start, end in sorted(intervals):
        if end <= start:
            continue
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def split_by_day(start: datetime, end: datetime, tz) -> list[tuple[date, float]]:
    """Split a UTC instant range into (local date, seconds) pieces."""
    start_local = start.astimezone(tz)
    end_local = end.astimezone(tz)
    pieces: list[tuple[date, float]] = []
    cursor = start_local
    while cursor < end_local:
        next_midnight = datetime.combine(cursor.date() + timedelta(days=1), time.min, tz)
        piece_end = min(end_local, next_midnight)
        seconds = (piece_end - cursor).total_seconds()
        if seconds > 0:
            pieces.append((cursor.date(), seconds))
        cursor = piece_end
    return pieces


def clip(events: list[tuple], active: list[tuple[float, float]] | None) -> list[tuple]:
    """Intersect events with active (not-AFK) intervals. None means always active.

    Events are tuples of (start, end, *payload) and stay in that shape.
    """
    if active is None:
        return events
    events = sorted(events, key=lambda e: e[0])
    out: list[tuple] = []
    j = 0
    for event in events:
        start, end = event[0], event[1]
        payload = event[2:]
        while j < len(active) and active[j][1] <= start:
            j += 1
        k = j
        while k < len(active) and active[k][0] < end:
            a_start, a_end = active[k]
            overlap_start = max(start, a_start)
            overlap_end = min(end, a_end)
            if overlap_end > overlap_start:
                out.append((overlap_start, overlap_end, *payload))
            k += 1
    return out


def fmt_minutes(seconds: float) -> str:
    minutes = int(round(seconds / 60))
    if minutes < 60:
        return f"{minutes}m"
    return f"{minutes / 60:.1f}h"


def fmt_hours(hours: float) -> str:
    if hours >= 1:
        return f"{hours:.1f}h"
    return f"{int(round(hours * 60))}m"


def level_for(keys: int, lines: int) -> int:
    score = keys / 1000 + lines / 1000
    if score <= 0:
        return 0
    if score < 18:
        return 1
    if score < 34:
        return 2
    if score < 50:
        return 3
    return 4


def normalise_app(raw: str, aliases: dict[str, str]) -> str:
    key = (raw or "").strip()
    if not key:
        return "Unknown"
    lowered = key.lower()
    if lowered in aliases:
        return aliases[lowered]
    if lowered in APP_ALIASES:
        return APP_ALIASES[lowered]
    # "Code.exe" -> "Code", but keep names that only look like a path.
    if lowered.endswith(".exe"):
        return key[:-4]
    return key


# ---------------------------------------------------------------- activitywatch

def aw_buckets(base: str) -> dict:
    return fetch_json(f"{base}/api/0/buckets/")


def aw_events(base: str, bucket_id: str, start: datetime, end: datetime) -> list[dict]:
    query = urllib.parse.urlencode({
        "start": start.isoformat(),
        "end": end.isoformat(),
        "limit": -1,
    })
    bucket = urllib.parse.quote(bucket_id, safe="")
    return fetch_json(f"{base}/api/0/buckets/{bucket}/events?{query}")


def collect_activitywatch(base: str, start: datetime, end: datetime, tz,
                          coding_apps: set[str], aliases: dict[str, str],
                          tool_filter: set[str] | None = None,
                          title_rules: dict[str, str] | None = None):
    buckets = aw_buckets(base)

    window_buckets = [b for b in buckets.values() if b.get("type") == "currentwindow"]
    afk_buckets = [b for b in buckets.values() if b.get("type") == "afkstatus"]
    input_buckets = [
        b for b in buckets.values()
        if "input" in str(b.get("type", "")).lower()
    ]

    # --- window events (app + title)
    windows: list[tuple[float, float, str, str]] = []
    for bucket in window_buckets:
        for event in aw_events(base, bucket["id"], start, end):
            try:
                event_start = parse_ts(event["timestamp"])
                duration = float(event.get("duration") or 0)
            except (KeyError, ValueError):
                continue
            if duration <= 0:
                continue
            data = event.get("data") or {}
            app = normalise_app(data.get("app", ""), aliases)
            title = str(data.get("title") or "")
            windows.append((event_start.timestamp(),
                            event_start.timestamp() + duration,
                            app, title))

    # --- AFK intervals (not-afk only)
    active: list[tuple[float, float]] | None = None
    afk_raw: list[tuple[float, float]] = []
    for bucket in afk_buckets:
        for event in aw_events(base, bucket["id"], start, end):
            if (event.get("data") or {}).get("status") != "not-afk":
                continue
            try:
                event_start = parse_ts(event["timestamp"])
                duration = float(event.get("duration") or 0)
            except (KeyError, ValueError):
                continue
            afk_raw.append((event_start.timestamp(),
                            event_start.timestamp() + duration))
    if afk_raw:
        active = merge_intervals(afk_raw)

    # --- keystrokes
    keys_by_day: dict[date, int] = defaultdict(int)
    for bucket in input_buckets:
        for event in aw_events(base, bucket["id"], start, end):
            data = event.get("data") or {}
            presses = data.get("presses", data.get("keystrokes", 0))
            try:
                presses = int(presses or 0)
                event_start = parse_ts(event["timestamp"])
            except (TypeError, ValueError):
                continue
            if presses:
                keys_by_day[event_start.astimezone(tz).date()] += presses

    # --- per-day seconds from window events, clipped to active time
    active_by_day: dict[date, float] = defaultdict(float)
    if active is not None:
        for interval_start, interval_end in active:
            for day, seconds in split_by_day(
                datetime.fromtimestamp(interval_start, tz),
                datetime.fromtimestamp(interval_end, tz),
                tz,
            ):
                active_by_day[day] += seconds
    else:
        for event_start, event_end, _app, _title in windows:
            for day, seconds in split_by_day(
                datetime.fromtimestamp(event_start, tz),
                datetime.fromtimestamp(event_end, tz),
                tz,
            ):
                active_by_day[day] += seconds

    tool_seconds: dict[date, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    coding_seconds: dict[date, float] = defaultdict(float)

    def tool_name(app: str, title: str) -> str:
        """Map a window to the tool we show. Title rules win (Unsloth runs in a browser)."""
        low = title.lower()
        for needle, label in (title_rules or {}).items():
            if needle in low:
                return label
        return app

    for event_start, event_end, app, title in clip(windows, active):
        name = tool_name(app, title)
        if tool_filter is not None and name not in tool_filter:
            name = None
        for day, seconds in split_by_day(
            datetime.fromtimestamp(event_start, tz),
            datetime.fromtimestamp(event_end, tz),
            tz,
        ):
            if name is not None:
                tool_seconds[day][name] += seconds
            if app in coding_apps:
                coding_seconds[day] += seconds

    return {
        "active_by_day": active_by_day,
        "tool_seconds": tool_seconds,
        "coding_seconds": coding_seconds,
        "keys_by_day": keys_by_day,
        "window_count": len(windows),
        "bucket_count": len(window_buckets) + len(afk_buckets) + len(input_buckets),
    }


# ---------------------------------------------------------------- git

def discover_repos(scan_root: Path) -> list[Path]:
    found: list[Path] = []
    scan_root = scan_root.resolve()
    for path in scan_root.rglob(".git"):
        if not path.is_dir():
            continue
        repo = path.parent
        if any(part in SKIP_DIRS for part in repo.parts):
            continue
        if len(repo.relative_to(scan_root).parts) > 5:
            continue
        found.append(repo)

    # Drop nested repos: a parent repo already counts their files.
    found.sort(key=lambda p: len(p.parts))
    unique: list[Path] = []
    for repo in found:
        if any(parent == repo or parent in repo.parents for parent in unique):
            continue
        unique.append(repo)
    return unique


def language_for(path: str) -> str | None:
    parts = path.replace("\\", "/").split("/")
    if any(part in SKIP_DIRS for part in parts[:-1]):
        return None
    name = parts[-1].lower()
    if name in SKIP_FILES or name.endswith(".min.js"):
        return None
    return LANGUAGE_BY_EXT.get(Path(name).suffix.lower())


def detect_authors(repos: list[Path]) -> list[str]:
    """Emails that count as you, so cloned repos don't inflate your line count."""
    authors: list[str] = []
    try:
        result = subprocess.run(
            ["git", "config", "--global", "user.email"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if result.returncode == 0 and result.stdout.strip():
            authors.append(result.stdout.strip())
    except OSError:
        pass
    for repo in repos:
        try:
            result = subprocess.run(
                ["git", "-C", str(repo), "config", "user.email"],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
            )
            if result.returncode == 0 and result.stdout.strip():
                authors.append(result.stdout.strip())
        except OSError:
            pass
    return list(dict.fromkeys(authors))


def git_activity(repos: list[Path], start: date, end: date, tz, authors: list[str]):
    """Return (lines_by_day, lines_by_day_and_language)."""
    lines_by_day: dict[date, int] = defaultdict(int)
    lang_by_day: dict[date, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    skipped: list[str] = []

    since = datetime.combine(start, time.min, tz).isoformat()
    until = datetime.combine(end + timedelta(days=1), time.min, tz).isoformat()
    author_args = [f"--author={email}" for email in authors]

    for repo in repos:
        if not (repo / ".git").exists():
            skipped.append(str(repo))
            continue
        try:
            result = subprocess.run(
                [
                    "git", "-C", str(repo), "log",
                    f"--since={since}", f"--until={until}",
                    *author_args,
                    "--numstat", "--pretty=format:\x01%aI",
                ],
                capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=120,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            skipped.append(f"{repo} ({exc})")
            continue
        if result.returncode != 0:
            skipped.append(f"{repo} ({result.stderr.strip()[:80]})")
            continue

        commit_day: date | None = None
        for line in result.stdout.splitlines():
            if line.startswith("\x01"):
                try:
                    commit_day = parse_ts(line[1:].strip()).astimezone(tz).date()
                except ValueError:
                    commit_day = None
                continue
            if commit_day is None or not line.strip():
                continue
            fields = line.split("\t")
            if len(fields) != 3:
                continue
            added, _deleted, path = fields
            if not added.isdigit():
                continue  # binary file
            count = int(added)
            if count <= 0:
                continue
            lines_by_day[commit_day] += count
            language = language_for(path)
            if language:
                lang_by_day[commit_day][language] += count

    return lines_by_day, lang_by_day, skipped


# ---------------------------------------------------------------- build

def build_payload(days: int, aw_url: str, repos: list[Path], tz,
                  coding_apps: set[str], aliases: dict[str, str],
                  authors: list[str],
                  tool_filter: set[str] | None = None,
                  title_rules: dict[str, str] | None = None) -> dict:
    end_day = date.today()
    start_day = end_day - timedelta(days=days - 1)
    start_dt = datetime.combine(start_day, time.min, tz)
    end_dt = datetime.combine(end_day + timedelta(days=1), time.min, tz)

    aw = collect_activitywatch(
        aw_url,
        start_dt.astimezone(tz),
        end_dt.astimezone(tz),
        tz, coding_apps, aliases, tool_filter, title_rules,
    )
    git_lines, git_langs, skipped = git_activity(repos, start_day, end_day, tz, authors)

    if aw["window_count"] == 0 and not git_lines and not aw["keys_by_day"]:
        return {
            "empty": True,
            "reason": "ActivityWatch returned no window events and git found no commits.",
            "skipped_repos": skipped,
        }

    entries = []
    day = start_day
    while day <= end_day:
        active_seconds = aw["active_by_day"].get(day, 0.0)
        coding = aw["coding_seconds"].get(day, 0.0)
        keys = aw["keys_by_day"].get(day, 0)
        lines = git_lines.get(day, 0)

        tools = sorted(
            aw["tool_seconds"].get(day, {}).items(),
            key=lambda kv: kv[1],
            reverse=True,
        )[:5]
        languages = sorted(
            git_langs.get(day, {}).items(),
            key=lambda kv: kv[1],
            reverse=True,
        )[:4]

        hours = round(active_seconds / 3600, 1)
        entries.append({
            "date": day.isoformat(),
            "weekday": day.strftime("%a"),
            "long_date": f"{day.strftime('%B')} {day.day}, {day.year}",
            "hours": hours,
            "hours_label": fmt_hours(hours),
            "coding_hours": round(coding / 3600, 1),
            "keys_pressed": int(keys),
            "lines": int(lines),
            "tools": [{"name": name, "label": fmt_minutes(secs)} for name, secs in tools],
            "languages": [
                {"name": name, "label": f"{count:,} lines"} for name, count in languages
            ],
            "level": level_for(int(keys), int(lines)),
        })
        day += timedelta(days=1)

    last30 = entries[-30:]
    summary = {
        "days": len(entries),
        "window_days": 30,
        "hours": round(sum(d["hours"] for d in last30), 1),
        "coding_hours": round(sum(d["coding_hours"] for d in last30), 1),
        "keys_pressed": sum(d["keys_pressed"] for d in last30),
        "lines": sum(d["lines"] for d in last30),
        "active_days": sum(1 for d in last30 if d["hours"] > 0),
        "best_day": max(last30, key=lambda d: d["hours"])["date"] if any(
            d["hours"] > 0 for d in last30
        ) else None,
    }

    return {
        "empty": False,
        "payload": {
            "generated": end_day.isoformat(),
            "generated_at": datetime.now(tz).isoformat(timespec="seconds"),
            "source": "activitywatch+git",
            "demo": False,
            "note": "Live data synced from ActivityWatch and local git history.",
            "summary": summary,
            "days": entries,
        },
        "skipped_repos": skipped,
        "window_count": aw["window_count"],
    }


def load_config() -> dict:
    if not CONFIG.exists():
        return {}
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"! Could not read {CONFIG.name}: {exc}")
        return {}


def display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync ActivityWatch + git into data/activity.json")
    parser.add_argument("--aw-url", default=AW_DEFAULT, help="ActivityWatch server (default: %(default)s)")
    parser.add_argument("--repo", action="append", default=[], help="git repo to scan (repeatable)")
    parser.add_argument("--scan-root", help="folder to auto-discover git repos under")
    parser.add_argument("--days", type=int, default=365, help="days of history (default: 365)")
    parser.add_argument("--dry-run", action="store_true", help="print the summary, write nothing")
    parser.add_argument("--allow-empty", action="store_true", help="write even if no activity was found")
    parser.add_argument("--tools", help="comma-separated tool whitelist, e.g. \"VS Code,OpenCode\"")
    parser.add_argument("--out", type=Path, default=OUT, help="output file (default: data/activity.json)")
    args = parser.parse_args()

    config = load_config()
    tz = resolve_tz(config.get("timezone"))

    aliases = {str(k).lower(): v for k, v in (config.get("app_aliases") or {}).items()}
    coding_apps = set(CODING_APPS) | {str(a) for a in (config.get("coding_apps") or [])}

    raw_tools = args.tools if args.tools else config.get("tools")
    if isinstance(raw_tools, str):
        raw_tools = raw_tools.split(",")
    tool_filter = {str(t).strip() for t in (raw_tools or []) if str(t).strip()} or None
    title_rules = {
        str(k).lower(): str(v)
        for k, v in (config.get("tool_title_rules") or {}).items()
    }

    repos = [Path(p).expanduser() for p in (args.repo or config.get("repos") or [])]
    if not repos:
        scan_root = Path(args.scan_root or config.get("scan_root") or ROOT.parent).expanduser()
        repos = discover_repos(scan_root)
    if not repos:
        print(f"! No git repositories found. Pass --repo PATH or set scan_root in {CONFIG.name}.")

    authors = [str(a) for a in (config.get("authors") or [])]
    if not authors:
        authors = detect_authors(repos)
    if not authors:
        print("! No git author email found; every author in those repos will be counted.")

    try:
        result = build_payload(
            max(1, args.days), args.aw_url.rstrip("/"), repos, tz, coding_apps, aliases,
            authors, tool_filter, title_rules,
        )
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as exc:
        print(f"! ActivityWatch is not reachable at {args.aw_url}  ({exc})")
        print(f"  Install it from {AW_DOWNLOAD}, start it, then run this again.")
        print(f"  Nothing was written; {display_path(args.out)} is unchanged.")
        return 2

    for repo in result.get("skipped_repos", []):
        print(f"! Skipped repo: {repo}")

    if result["empty"] and not args.allow_empty:
        print(f"! {result['reason']}")
        print("  Nothing was written. Install/start ActivityWatch, do some work, then rerun.")
        print("  (Use --allow-empty to write a zero-filled file anyway.)")
        return 3

    payload = result.get("payload")
    if payload is None:  # --allow-empty with no data
        payload = {
            "generated": date.today().isoformat(),
            "generated_at": datetime.now(tz).isoformat(timespec="seconds"),
            "source": "activitywatch+git",
            "demo": False,
            "note": "Live data synced from ActivityWatch and local git history.",
            "summary": {
                "days": args.days, "window_days": 30, "hours": 0, "coding_hours": 0,
                "keys_pressed": 0, "lines": 0, "active_days": 0, "best_day": None,
            },
            "days": [],
        }

    summary = payload["summary"]
    print(f"Window: last {args.days} days · {len(payload['days'])} day records")
    print(f"Repos:  {len(repos)}")
    for repo in repos:
        print(f"  - {repo}")
    print(f"Author: {', '.join(authors) if authors else '(every author)'}")
    print(f"Active: {summary['hours']}h · coding {summary['coding_hours']}h "
          f"in the last 30 days")
    print(f"Keys:   {summary['keys_pressed']:,} · lines: {summary['lines']:,} "
          f"· active days: {summary['active_days']}")

    if args.dry_run:
        print("Dry run: nothing written.")
        return 0

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {display_path(args.out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
