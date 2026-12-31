"""Background/manual activity sync orchestration.

Hides the lock, throttle, ActivityWatch probe cache, and subprocess runner
behind three calls: ``can_sync``, ``maybe_sync`` (background, throttled),
and ``force_sync`` (foreground, returns a ``SyncResult``). The runner and
probe are injected — tests substitute fakes instead of spawning processes
or requiring a local ActivityWatch.

Behavior preserved from the original app.py implementation:
- Opening /activity refreshes stale data in the background; the page always
  renders immediately from disk.
- ActivityWatch is probed once per process and cached; ``AUTO_SYNC=0``
  hard-disables it. Free hosts (no ActivityWatch) never spawn threads.
- Demo data is never overwritten automatically.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

SYNC_EVERY = 600  # seconds
AW_URL = "http://127.0.0.1:5600/api/0/info"
BASE_DIR = Path(__file__).resolve().parent


def _default_probe() -> bool:
    if os.environ.get("AUTO_SYNC", "") == "0":
        return False  # hard-disable switch
    try:
        with urllib.request.urlopen(AW_URL, timeout=1) as res:
            return res.status == 200
    except OSError:
        return False


def _subprocess_runner(timeout: int = 180) -> tuple[bool, str]:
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


@dataclass(frozen=True)
class SyncResult:
    status: str  # "ok" | "unreachable" | "busy" | "failed"
    message: str = ""


class ActivitySync:
    """``runner``: callable(timeout) -> (ok, message). ``probe``: callable() -> bool."""

    def __init__(self, runner=None, probe=None, clock=time.time, sync_every: float = SYNC_EVERY, timeout: int = 180):
        self._runner = runner or _subprocess_runner
        self._probe = probe or _default_probe
        self._clock = clock
        self._sync_every = sync_every
        self._timeout = timeout
        self._lock = threading.Lock()
        self._last_attempt = 0.0
        self._reachable: bool | None = None  # probed once, then cached

    def can_sync(self) -> bool:
        """True when a local ActivityWatch answers (i.e. we can run syncs)."""
        if self._reachable is None:
            self._reachable = bool(self._probe())
        return self._reachable

    def activity_is_stale(self, activity: dict) -> bool:
        if activity.get("demo", True):
            return False  # never overwrite demo data automatically
        stamp = activity.get("generated_at")
        if not stamp:
            return True
        try:
            generated = datetime.fromisoformat(stamp)
        except ValueError:
            return True
        return self._clock() - generated.timestamp() > self._sync_every

    def maybe_sync(self, activity: dict) -> None:
        """Run a sync once in the background if the on-disk data is old."""
        if not self.can_sync():
            return
        if not self.activity_is_stale(activity):
            return
        if self._clock() - self._last_attempt < self._sync_every:
            return
        if not self._lock.acquire(blocking=False):
            return
        self._last_attempt = self._clock()

        def run() -> None:
            try:
                self._runner(self._timeout)
            finally:
                self._lock.release()

        threading.Thread(target=run, name="activity-sync", daemon=True).start()

    def force_sync(self) -> SyncResult:
        """Run a sync now (the "Refresh data" button)."""
        if not self.can_sync():
            return SyncResult("unreachable", "No local ActivityWatch — upload data manually instead.")
        if not self._lock.acquire(blocking=False):
            return SyncResult("busy", "A sync is already running. Try again in a moment.")
        try:
            self._last_attempt = self._clock()
            ok, message = self._runner(self._timeout)
        finally:
            self._lock.release()
        if not ok:
            return SyncResult("failed", message)
        return SyncResult("ok")
