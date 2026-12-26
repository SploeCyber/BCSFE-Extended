import hashlib
import io
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from bcsfe import core
from bcsfe.core.game.catbase import collab
from bcsfe.core.server import data_cache as cache


def response(data, status=200):
    res = MagicMock(status_code=status, headers={"ETag": "one"})
    res.__enter__.return_value = res
    res.json.return_value = data
    return res


class DataTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)

    def test_collab_cache(self):
        data = dict(core.COLLAB_CATS, Example=[9999])
        with patch.dict(core.COLLAB_CATS), patch.object(
            core.Path, "get_data_folder", return_value=core.Path(str(self.path))
        ), patch.object(cache.requests, "get", return_value=response(data)) as get:
            collab.refresh_collabs()
            collab.refresh_collabs()
            get.assert_called_once()
            cats = core.Cats([core.Cat.init(9999), core.Cat.init(1)])
            self.assertEqual([c.id for c in cats.get_cats_collab(["Example"])], [9999])
            self.assertFalse(collab.valid_groups(dict(data, Duplicate=[9999])))
            self.assertFalse(collab.valid_groups({"Other": [123]}))

    def test_etag_and_offline(self):
        data = {"base_url": "test", "versions": {"jp": {"1.0": "abc"}}}
        with patch.object(cache.requests, "get", side_effect=[
            response(data), response(None, 304), response({}), OSError()
        ]) as get:
            for _ in range(4):
                self.assertEqual(cache.index("url", self.path, cache.valid_metadata, ttl=0), data)
            self.assertEqual(get.call_args_list[1].kwargs["headers"], {"If-None-Match": "one"})

    def test_verify_before_install(self):
        target = self.path / "jp" / "1.0"
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w:xz") as tar:
            item = tarfile.TarInfo("./DataLocal/a.csv")
            item.size = 3
            tar.addfile(item, io.BytesIO(b"abc"))
        raw = buf.getvalue()
        info = dict(sha256=hashlib.sha256(raw).hexdigest(), size=len(raw), files=1)
        res = response(None)
        res.iter_content.return_value = [raw[:4], raw[4:]]
        with patch.object(cache.requests, "get", return_value=res):
            for bad in [dict(info, sha256="0"*64), dict(info, files=2)]:
                with self.assertRaises(ValueError):
                    cache.install("test", target, bad, 1)
                self.assertFalse(target.exists())
            cache.install("test", target, info, 1)
        self.assertTrue((target / "downloaded").exists())
        self.assertEqual((target / "DataLocal/a.csv").read_bytes(), b"abc")

    def test_bad_path(self):
        archive = self.path / "test.tar.xz"
        with tarfile.open(archive, "w:xz") as tar:
            tar.addfile(tarfile.TarInfo("../escape"))
        with self.assertRaises(ValueError):
            cache.unpack(archive, self.path / "sub")
        self.assertFalse((self.path / "escape").exists())
