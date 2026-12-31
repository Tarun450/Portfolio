"""Visitor counter store.

One Interface — ``record(first) -> {"unique": ..., "views": ...}`` — with
two Adapters at the seam: ``JsonVisitorStore`` (production, file-backed)
and ``InMemoryVisitorStore`` (tests). Callers never touch the file format
or locking.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path


class JsonVisitorStore:
    def __init__(self, path: Path):
        self._path = Path(path)
        self._lock = threading.Lock()

    def record(self, first: bool) -> dict:
        with self._lock:
            data = self._load()
            data["views"] += 1
            if first:
                data["unique"] += 1
            self._save(data)
            return dict(data)

    def _load(self) -> dict:
        try:
            with open(self._path, encoding="utf-8") as fh:
                data = json.load(fh)
                return {"unique": int(data.get("unique", 0)), "views": int(data.get("views", 0))}
        except (OSError, ValueError):
            return {"unique": 0, "views": 0}

    def _save(self, data: dict) -> None:
        try:
            with open(self._path, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2)
        except OSError:
            pass  # read-only filesystems still serve the count


class InMemoryVisitorStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._data = {"unique": 0, "views": 0}

    def record(self, first: bool) -> dict:
        with self._lock:
            self._data["views"] += 1
            if first:
                self._data["unique"] += 1
            return dict(self._data)
