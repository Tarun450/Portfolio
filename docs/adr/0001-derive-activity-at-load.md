# Derive activity at load; writers emit raw measurements

Writers (ActivityWatch sync, demo data) previously computed display fields — weekday, long_date, hour/tool/language labels, heatmap level/active, and the 30-day summary — and stored them in `data/activity.json`, duplicating that derivation in every writer (the demo writer's language labels already drifted from the sync writer's). We decided writers emit raw measurements only and the content load seam (`content.py`) derives everything display-shaped once, at load; `scripts/levels.py` was deleted because re-deriving stored fields in place no longer has a purpose. The trade-off accepted: the committed `activity.json` shape is raw measurements plus provenance, and a reader that bypasses the load seam sees no labels or levels.

## Considered Options

- Keep writers deriving and let the loader validate on top: smaller diff, but derivation stays duplicated across writers and drift remains possible.
- Derive at load (chosen): one derivation site, one test surface; costs a one-time rewrite of the committed data files and the loss of the standalone re-level script.
