from __future__ import annotations

import pathlib
import re
import unittest
from types import SimpleNamespace

from bcsfe import core
from bcsfe.cli.edits import clear_stages, max_all
from bcsfe.core.game.map.event import (
    EventChapterGroup,
    EventChapters,
    EventSubChapter,
    EventSubChapterStars,
)
from bcsfe.core.game.map.outbreaks import Chapter as OutbreakChapter
from bcsfe.core.game.map.outbreaks import Outbreak
from bcsfe.core.game.map.outbreaks import Outbreaks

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
    def test_clear_all_stages_clears_every_star_and_keeps_counts(self):
        stars = []
        for _ in range(3):
            sub = EventSubChapter(0, 2)
            stars.append(EventSubChapterStars([sub]))
        chapters = EventChapters([EventChapterGroup(stars)])
        stars[0].chapters[0].stages[0].clear_amount = 7
        save = SimpleNamespace(
            story=SimpleNamespace(get_real_chapters=lambda: []),
            event_stages=chapters,
            uncanny=SimpleNamespace(chapters=core.Chapters([])),
            catamin_stages=SimpleNamespace(chapters=core.Chapters([])),
            legend_quest=SimpleNamespace(chapters=[]),
            tower=SimpleNamespace(chapters=core.Chapters([])),
            gauntlets=SimpleNamespace(chapters=[]),
            collab_gauntlets=SimpleNamespace(chapters=[]),
            enigma_clears=SimpleNamespace(chapters=[]),
            behemoth_culling=SimpleNamespace(chapters=[]),
            zero_legends=SimpleNamespace(chapters=[]),
            dojo_chapters=SimpleNamespace(chapters=[]),
            ex_stages=SimpleNamespace(chapters=[]),
            outbreaks=SimpleNamespace(chapters={}),
            aku=SimpleNamespace(chapters=[]),
        )

        clear_stages.clear_all_stages(save, 1)

        self.assertEqual(
            [stage.clear_amount for stage in stars[0].chapters[0].stages],
            [7, 1],
        )
        for star in stars[1:]:
            self.assertEqual(
                [stage.clear_amount for stage in star.chapters[0].stages],
                [1, 1],
            )
        cleared, total = clear_stages.count_all_stages(save)
        self.assertEqual((cleared, total), (6, 6))

    def test_ex_stages_and_outbreaks_are_cleared(self):
        save = SimpleNamespace(
            ex_stages=SimpleNamespace(
                chapters=[
                    SimpleNamespace(
                        stages=[
                            SimpleNamespace(clear_amount=0),
                            SimpleNamespace(clear_amount=3),
                        ]
                    )
                ]
            ),
            outbreaks=Outbreaks(
                {
                    0: OutbreakChapter(0, {0: Outbreak(False), 1: Outbreak(True)}),
                }
            ),
        )
        save.outbreaks.current_outbreaks = {
            0: OutbreakChapter(0, {0: Outbreak(True)})
        }

        self.assertEqual(clear_stages._clear_ex_stages(save, 1), 2)
        self.assertEqual(clear_stages._count_ex_stages(save), (2, 2))
        self.assertEqual(
            [s.clear_amount for s in save.ex_stages.chapters[0].stages], [1, 3]
        )

        self.assertEqual(clear_stages._clear_outbreaks(save, 1), 2)
        self.assertEqual(clear_stages._count_outbreaks(save), (2, 2))
        self.assertTrue(save.outbreaks.chapters[0].outbreaks[0].cleared)
        self.assertFalse(save.outbreaks.current_outbreaks[0].outbreaks[0].cleared)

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
