"""Best-effort public GitHub stats with a TTL cache.

GitHub is a true external dependency, so the transport sits behind a seam:
production uses the urllib Adapter below; tests inject a fake transport
returning fixture dicts. Callers see one method — ``fetch()`` — and never
know about headers, caching, or stale-on-error behavior.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.request

GH_TTL = 600  # 10 minutes


def _urllib_transport(url: str, headers: dict) -> dict:
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=4) as res:
        return json.loads(res.read().decode("utf-8"))


class GitHubClient:
    """``transport`` is a callable (url, headers) -> parsed JSON dict."""

    def __init__(
        self,
        username: str,
        token: str = "",
        transport=None,
        ttl: float = GH_TTL,
        clock=time.time,
    ):
        self._username = username
        self._token = token
        self._transport = transport or _urllib_transport
        self._ttl = ttl
        self._clock = clock
        self._lock = threading.Lock()
        self._cache: dict = {"at": 0.0, "data": None}

    def fetch(self) -> dict | None:
        """Cached public stats, or None when unavailable (stale beats nothing)."""
        with self._lock:
            if self._cache["data"] is not None and self._clock() - self._cache["at"] < self._ttl:
                return self._cache["data"]

        headers = {"Accept": "application/vnd.github+json", "User-Agent": "tarun-portfolio"}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"

        try:
            get = self._transport
            user = get(f"https://api.github.com/users/{self._username}", headers)
            repos = get(
                f"https://api.github.com/users/{self._username}/repos?sort=pushed&per_page=30",
                headers,
            )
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
            with self._lock:
                self._cache.update(at=self._clock(), data=data)
            return data
        except Exception:
            with self._lock:
                if self._cache["data"] is not None:
                    return self._cache["data"]  # stale is better than nothing
            return None
