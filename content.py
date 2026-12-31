"""Site content loaded from data/*.json.

One seam for all content files: callers learn a single ``load_all()``
interface returning a ``Content`` snapshot, instead of knowing file names.
Reads are deliberately uncached — editing a JSON file is reflected on the
next request, as before. Testable with a tmp directory of fixture JSON
(local-substitutable, no Adapter needed at this Interface).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Content:
    profile: dict
    projects: dict
    activity: dict
    dsa: dict
    opencode: dict

    def featured_projects(self) -> list[dict]:
        by_slug = {p["slug"]: p for p in self.projects["projects"]}
        return [by_slug[s] for s in self.projects["featured"] if s in by_slug]


class ContentStore:
    def __init__(self, data_dir: Path):
        self._data_dir = Path(data_dir)

    def load_all(self) -> Content:
        return Content(
            profile=self._load("profile.json"),
            projects=self._load("projects.json"),
            activity=self._load("activity.json"),
            dsa=self._load("dsa.json"),
            opencode=self._load("opencode.json"),
        )

    def _load(self, name: str) -> dict:
        with open(self._data_dir / name, encoding="utf-8") as fh:
            return json.load(fh)
