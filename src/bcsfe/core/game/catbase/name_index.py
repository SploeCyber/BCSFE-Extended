"""Cache all evolution names next to the installed game version."""
from __future__ import annotations

import hashlib
import json
from difflib import get_close_matches
from pathlib import Path
from bcsfe import core
from bcsfe.core.io.history import atomic_write


def search(cats: list[core.Cat], save: core.SaveFile, query: str) -> list[core.Cat]:
    getter = core.core_data.get_game_data_getter(save)
    lang = core.core_data.get_lang(save)
    folder = getter.get_version_path()
    cache = None
    names = {}
    if folder and getter.has_downloaded():
        key = "|".join([getter.repo_url(), save.cc.get_code(), getter.lang, lang])
        token = hashlib.sha256(key.encode()).hexdigest()[:16]
        cache = Path(folder.path) / f".names-{token}.json"
        try:
            data = json.loads(cache.read_text(encoding="utf-8"))
            if isinstance(data, dict) and all(isinstance(v, list) and
                    all(isinstance(n, str) for n in v) for v in data.values()):
                names = data
        except (OSError, ValueError):
            pass
    dirty = False
    for cat in cats:
        key = str(cat.id)
        if key in names:
            cat.names = names[key]
        else:
            values = cat.get_names_cls(save)
            if values:
                names[key] = values
                dirty = True
    if cache and dirty:
        try:
            atomic_write(cache, json.dumps(names, ensure_ascii=False).encode())
        except OSError:
            pass
    terms = [s.strip().casefold() for s in query.split(";") if s.strip()]
    exact = [s for s in terms if not s.startswith("~")]
    fuzzy = [s[1:] for s in terms if s.startswith("~") and len(s) > 1]
    def matches(cat: core.Cat) -> bool:
        forms = [s.casefold() for s in cat.names or [] if s]
        return (any(term in form for term in exact for form in forms)
                or any(get_close_matches(term, forms, n=1, cutoff=0.78) for term in fuzzy))
    return [cat for cat in cats if matches(cat)]
