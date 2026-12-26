import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from bcsfe import core


class PatchSelectionTests(unittest.TestCase):
    def resolve(self, save, remote=(), local=(), enabled=True, pin="auto", exact=False):
        config = Mock()
        config.get_bool.return_value = enabled
        config.get_str.return_value = pin
        metadata = None if remote is None else {
            "base_url": "https://example.org/",
            "versions": {"en": {v: v + ".tar.xz" for v in remote}, "jp": {"16.0.9": "jp"}},
        }
        getter = core.GameDataGetter
        with patch.object(core, "core_data", SimpleNamespace(config=config)), patch.object(
            getter, "get_metadata", return_value=metadata
        ), patch.object(getter, "get_downloaded_versions_region",
                        return_value=[core.GameVersion.from_string(v) for v in local]):
            return getter(core.CountryCode("en"), core.GameVersion.from_string(save),
                          do_print=False, exact=exact)

    def test_default_and_numeric_order(self):
        self.assertIs(core.Config.get_defaults()[core.ConfigKey.LATEST_GAME_DATA_PATCH], True)
        for line in ("16.0", "15.7"):
            result = self.resolve(line + ".0", [line + ".1"], [line + ".0"])
            self.assertEqual(result.version, line + ".1")
            self.assertEqual(result.filepath, line + ".1.tar.xz")
        self.assertEqual(self.resolve("16.0.0", ["16.0.2", "16.0.10"]).version, "16.0.10")

    def test_no_cross_series(self):
        for enabled in (True, False):
            result = self.resolve("15.6.0", ["15.7.1", "15.60.1", "16.6.0"],
                                  ["15.7.0", "15.5.9"], enabled)
            self.assertIsNone(result.version)
            self.assertIsNone(result.filepath)

    def test_exact_and_manual(self):
        versions = ["16.0.0", "16.0.1"]
        self.assertEqual(self.resolve("16.0.0", versions, enabled=False).version, "16.0.0")
        self.assertIsNone(self.resolve("16.0.0", ["16.0.1"], enabled=False).version)
        self.assertEqual(self.resolve("16.0.0", versions, pin="16.0.0").version, "16.0.0")
        self.assertEqual(self.resolve("16.0.0", versions, exact=True).version, "16.0.0")

    def test_offline(self):
        self.assertEqual(self.resolve("15.7.0", None, ["15.7.1", "16.0.1"]).version, "15.7.1")
        getter = self.resolve("16.0.0", ["16.0.1"], ["16.0.0", "16.1.0"])
        with patch.object(getter, "has_downloaded", return_value=False), patch.object(
            getter, "download_version_data", return_value=None
        ):
            getter.try_download()
        self.assertEqual(getter.version, "16.0.0")
