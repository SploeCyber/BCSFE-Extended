from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

# The packaged snapshot also supports first launch offline.
_snapshot = Path(__file__).resolve().parents[3] / "files" / "collabs.json"
COLLAB_CATS: dict[str, list[int]] = json.loads(_snapshot.read_text(encoding="utf-8"))
_next_attempt = 0.0


def valid_groups(data: Any) -> bool:
    if not isinstance(data, dict) or not data:
        return False
    seen: set[int] = set()
    for name, ids in data.items():
        if (not isinstance(name, str) or not name.strip() or not name.isprintable()
                or len(name) > 128 or not isinstance(ids, list) or not ids):
            return False
        for cat in ids:
            if type(cat) is not int or not 0 <= cat < 100000 or cat in seen:
                return False
            seen.add(cat)
    return all(set(ids).issubset(data.get(name, [])) for name, ids in COLLAB_CATS.items())


def refresh_collabs() -> None:
    from bcsfe import core
    from bcsfe.core.server import data_cache

    global _next_attempt
    if time.monotonic() < _next_attempt:
        return
    _next_attempt = time.monotonic() + 300
    url = data_cache.DEFAULT_INDEX.rsplit("/", 1)[0] + "/collabs.json"
    cache = Path(core.Path.get_data_folder().path) / "indexes"
    groups = data_cache.index(url, cache, valid_groups, ttl=86400, timeout=3)
    if groups:
        COLLAB_CATS.update(groups)
