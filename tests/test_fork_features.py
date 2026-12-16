from __future__ import annotations

import pathlib
import re
import unittest
from types import SimpleNamespace

from bcsfe import core
from bcsfe.cli.edits import max_all

PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[1]
LOCALE_ROOT = PROJECT_ROOT / "src" / "bcsfe" / "files" / "locales" / "en"
SRC_ROOT = PROJECT_ROOT / "src" / "bcsfe"


def load_locale_keys() -> dict[str, list[str]]:
    keys: dict[str, list[str]] = {}
    for path in LOCALE_ROOT.rglob("*.properties"):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line or line.startswith("#") or "=" not in line:
                continue
            key = line.split("=", 1)[0]
            keys.setdefault(key, []).append(str(path.relative_to(PROJECT_ROOT)))
    return keys


class TestCatSelectors(unittest.TestCase):
    def test_collab_ids_are_unique_and_valid(self):
        seen: set[int] = set()
        for name, ids in core.COLLAB_CATS.items():
            self.assertTrue(name.strip(), "collab name must not be empty")
            self.assertTrue(ids, f"{name} must have at least one cat")
            for cat_id in ids:
                self.assertGreaterEqual(cat_id, 0)
                self.assertNotIn(
                    cat_id, seen, f"cat {cat_id} is in more than one collab group"
                )
                seen.add(cat_id)

    def test_collab_selection(self):
        cats = core.Cats([core.Cat.init(i) for i in [1, 64, 288, 866, 999]])
        selected = cats.get_cats_collab(["Princess Punt Sweets", "PAC-MAN"])
        self.assertIsNotNone(selected)
        assert selected is not None
        self.assertEqual([cat.id for cat in selected], [64, 866])
        self.assertIsNone(cats.get_cats_collab(["Not a collab"]))

    def test_limited_selection(self):
        picture_book = core.NyankoPictureBook.__new__(core.NyankoPictureBook)
        picture_book.cats = [
            SimpleNamespace(cat_id=1, limited=False),
            SimpleNamespace(cat_id=64, limited=True),
            SimpleNamespace(cat_id=288, limited=True),
        ]
        self.assertEqual(
            [cat.cat_id for cat in picture_book.get_limited_cats() or []],
            [64, 288],
        )

        cats = core.Cats([core.Cat.init(i) for i in [1, 64, 288, 999]])
        cats.nyanko_picture_book = picture_book
        selected = cats.get_cats_limited(SimpleNamespace())
        self.assertIsNotNone(selected)
        assert selected is not None
        self.assertEqual([cat.id for cat in selected], [64, 288])


class TestLocales(unittest.TestCase):
    def test_duplicate_locale_keys(self):
        duplicates = {key: paths for key, paths in load_locale_keys().items() if len(paths) > 1}
        self.assertEqual(duplicates, {})

    def test_required_locale_keys_exist(self):
        keys = load_locale_keys()
        required = {
            "edit_special_stages",
            "unclear_all",
            "unknown_map",
            "invalid_git_repo",
            "theme_cancelled",
            "rerun_game_confirm",
            "select_cats_limited",
            "select_cats_collab",
            "select_collab",
            "game_data_version",
            "select_game_data_version",
            "game_data_version_auto",
            "game_data_version_set",
            "game_data_version_auto_set",
            "game_data_version_not_available",
        }
        missing = sorted(key for key in required if key not in keys)
        self.assertEqual(missing, [])

    def test_no_missing_literal_locale_keys(self):
        keys = load_locale_keys()
        patterns = [
            r'color_(?:print|input)_key\(\s*["\']([^"\']+)["\']',
            r'localize\(\s*["\']([^"\']+)["\']',
            r'yes_no_key\(\s*["\']([^"\']+)["\']',
            r'new_key\(\s*["\']([^"\']+)["\']',
            r'add_new_key\(\s*["\']([^"\']+)["\']',
            r'int_input_key\(\s*["\']([^"\']+)["\']',
            r'str_input_key\(\s*["\']([^"\']+)["\']',
            r'single_select_key\(\s*["\']([^"\']+)["\']',
            r'basic_pick_key\(\s*["\']([^"\']+)["\']',
        ]
        used: set[str] = set()
        for path in SRC_ROOT.rglob("*.py"):
            text = path.read_text(encoding="utf-8")
            for pattern in patterns:
                used.update(re.findall(pattern, text))

        feature_handler = (SRC_ROOT / "cli" / "feature_handler.py").read_text(
            encoding="utf-8"
        )
        used.update(re.findall(r'^\s*"([a-z0-9_]+)":', feature_handler, re.M))

        missing = sorted(key for key in used if key not in keys)
        self.assertEqual(missing, [])


class TestMaxAllHelpers(unittest.TestCase):
    def test_event_ticket_helpers(self):
        save = SimpleNamespace(
            event_capsules=[0, 5],
            lucky_tickets=[10],
            event_capsules_2=[],
        )
        self.assertEqual(max_all._event_ticket_values(save), [0, 5, 10])

    def test_max_energy_updates_penalty_timestamp(self):
        save = SimpleNamespace(current_energy=0, energy_penalty_timestamp=0.0)
        max_all.max_energy(save)
        self.assertEqual(save.current_energy, max_all.basic_items.MAX_ENERGY)
        self.assertGreater(save.energy_penalty_timestamp, 0)


if __name__ == "__main__":
    unittest.main()
