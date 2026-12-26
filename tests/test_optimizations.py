import io
import tempfile
import tarfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from bcsfe import core
from bcsfe.cli import storage
from bcsfe.core.io.history import History, atomic_write
from bcsfe.core.server import data_cache


class Optimizations(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_history_roundtrip(self):
        save = core.SaveFile(cc=core.CountryCode("en"), gv=core.GameVersion(160000))
        path = self.root / "save.temp"
        history = History(save, path)
        original = save.xp
        history.record(save)
        self.assertFalse(history.move(save, False))
        save.xp += 42
        history.record(save)
        self.assertIn(f"xp    {original} -> {original+42}", history.changes(save))
        self.assertTrue(history.move(save, False))
        self.assertEqual(path.read_bytes(), history.initial)
        self.assertEqual(save.xp, original)
        self.assertTrue(history.move(save, True))
        self.assertEqual(save.xp, original+42)
        self.assertTrue(history.move(save, False))
        save.xp += 1
        history.record(save)
        self.assertFalse(history.move(save, True))
        self.assertTrue(core.SaveFile(core.Data(path.read_bytes())).verify_hash())

    def test_interrupted_write(self):
        path = self.root / "save"
        path.write_bytes(b"previous")
        with patch("os.replace", side_effect=OSError), self.assertRaises(OSError):
            atomic_write(path, b"next")
        self.assertEqual(path.read_bytes(), b"previous")
        self.assertEqual(list(self.root.iterdir()), [path])

    def test_cleanup(self):
        for i in range(6):
            folder = self.root / "en" / f"16.0.{i}"
            (folder / "DataLocal").mkdir(parents=True)
            (folder / "DataLocal/test.csv").write_bytes(b"data")
            (folder / "downloaded").touch()
        (self.root / "en/16.0.1/SAVE_DATA").write_bytes(b"do not remove")
        config = Mock()
        config.get_str.return_value = "16.0.2"
        getter = SimpleNamespace(version="16.0.3", _local_fallback=None)
        state = SimpleNamespace(config=config, get_game_data_getter=lambda _: getter)
        save = SimpleNamespace(game_version=core.GameVersion(160004))
        with patch.object(core, "core_data", state), patch.object(
            core.GameDataGetter, "get_game_data_dir", return_value=core.Path(str(self.root))
        ), patch.object(storage.dialog_creator, "multi_select_indexes_key", return_value=[0]), patch.object(
            storage.dialog_creator, "yes_no_key", side_effect=[False, True]
        ), patch.object(storage.color, "color_print_key"):
            storage.cleanup(save)
            self.assertTrue((self.root / "en/16.0.0").exists())
            storage.cleanup(save)
        self.assertEqual(sorted(p.name for p in (self.root / "en").iterdir()),
                         [f"16.0.{i}" for i in range(1, 6)])

    def test_compact(self):
        source = self.root / "sample.tar.xz"
        with tarfile.open(source, "w:xz") as tar:
            for name in ("DataLocal/x.csv", "resLocal/x.csv", "resLocal_th/x.csv"):
                member = tarfile.TarInfo("./" + name)
                member.size = 3
                tar.addfile(member, io.BytesIO(b"abc"))
        folder = self.root / "data"
        folder.mkdir()
        self.assertEqual(data_cache.unpack(source, folder, compact=True), 3)
        self.assertFalse((folder / "resLocal_th/x.csv").exists())
        self.assertEqual(data_cache.read_language(folder, "resLocal_th", "x.csv"), b"abc")
        self.assertEqual((folder / "resLocal/x.csv").read_bytes(), b"abc")

    def test_pool(self):
        self.assertEqual(core.thread_run_many([lambda: 1, lambda: 2], max_threads=1), [1, 2])
        with self.assertRaises(ZeroDivisionError):
            core.thread_run_many([lambda: 1/0])

    def test_names_and_ids(self):
        cats = core.Cats([core.Cat.init(i) for i in [3, 8]])
        self.assertEqual(cats.get_cat_by_id(8).id, 8)
        self.assertEqual([c.id for c in cats.get_cats_by_ids([8, 3, 3])], [3, 8])
        getter = Mock(lang="en")
        getter.get_version_path.return_value = core.Path(str(self.root))
        getter.repo_url.return_value = "test"
        state = SimpleNamespace(get_game_data_getter=lambda _: getter, get_lang=lambda _: "en")
        save = SimpleNamespace(cc=core.CountryCode("en"))
        with patch.object(core, "core_data", state), patch.object(
            core.Cat, "get_names", side_effect=[["One", "Moonlight"], ["Sunny"]]
        ) as read:
            self.assertEqual(cats.get_cats_name(save, "MOON;sun"), cats.cats)
            for c in cats.cats:
                c.names = None
            self.assertEqual(cats.get_cats_name(save, "~moonligt"), cats.cats[:1])
            self.assertEqual(read.call_count, 2)
