from __future__ import annotations
import re
from pathlib import Path
from threading import Lock
from typing import Any, Callable

from bcsfe import core
from bcsfe.cli import color, dialog_creator
from . import data_cache

_download_lock = Lock()

class GameDataGetter:
    @staticmethod
    def repo_url() -> str:
        return core.core_data.config.get_game_data_repo()

    def __init__(
        self, cc: core.CountryCode, gv: core.GameVersion, do_print: bool = True,
        *, exact: bool = False,
    ):
        self.print = do_print
        self.lang = "en"
        self.cc = cc.get_cc_lang()
        self.real_cc = cc
        self.gv = gv
        self.cc = self.cc if not self.cc.is_lang() else self.real_cc

        self.all_versions = None
        self.url = None
        self.filepath = None
        self.metadata = None
        self.version: str | None = None

        self._local_fallback: str | None = None
        config = core.core_data.config
        requested = gv.to_string()
        pinned = config.get_str(core.ConfigKey.GAME_DATA_VERSION).strip()
        if exact or pinned.lower() == "auto":
            pinned = ""
        latest = not exact and config.get_bool(core.ConfigKey.LATEST_GAME_DATA_PATCH)
        local = {v.to_string() for v in self.get_downloaded_versions_region(self.cc)}
        if pinned in local:
            self.version = pinned
            return
        if not pinned and not latest and requested in local:
            self.version = requested
            return

        cached = self.choose_version(requested, local, latest)
        self.metadata = self.get_metadata(show_alt=cached is None and self.print)
        if self.metadata is None:
            self.version = cached
            return
        self.all_versions = self.get_versions(self.metadata)
        self.url = self.metadata.get("base_url")
        region = self.cc.get_code()
        available = self.all_versions.get(region, {})
        if pinned and pinned in available:
            self.version = pinned
        else:
            if pinned and self.print:
                color.color_print_key(
                    "game_data_version_not_available", version=pinned, cc=region
                )
            self.version = self.choose_version(requested, local.union(available), latest)
            if self.version not in local:
                self._local_fallback = cached
        if self.version is not None:
            self.filepath = available.get(self.version)

    @staticmethod
    def choose_version(requested: str, versions: set[str], latest: bool) -> str | None:
        if not latest:
            return requested if requested in versions else None
        prefix = requested.rsplit(".", 1)[0] + "."
        patches = (v for v in versions if v.startswith(prefix)
                   and re.fullmatch(r"[0-9]+", v[len(prefix):]))
        return max(patches, key=lambda v: int(v[len(prefix):]), default=None)

    def does_save_version_match(self, save_file: core.SaveFile) -> bool:
        if self.version is None:
            return False

        return save_file.game_version == self.version

    @staticmethod
    def possible_versions(cc: core.CountryCode) -> list[str] | None:
        metadata = GameDataGetter.get_metadata()

        if metadata is None:
            return None

        return [
            gv for gv in GameDataGetter.get_versions(metadata).get(cc.get_code(), {})
        ]

    @staticmethod
    def possible_versions_all() -> list[str] | None:
        metadata = GameDataGetter.get_metadata()

        if metadata is None:
            return None

        versions: set[str] = set()
        for cc_versions in GameDataGetter.get_versions(metadata).values():
            versions.update(cc_versions.keys())
        return sorted(versions, key=lambda v: core.GameVersion.from_string(v).game_version, reverse=True)

    @staticmethod
    def get_metadata(show_alt: bool = True) -> dict[str, Any] | None:
        response = data_cache.index(
            GameDataGetter.repo_url(),
            Path(core.Path.get_data_folder().path) / "indexes",
            data_cache.valid_metadata,
        )
        if response is None:
            if (
                GameDataGetter.repo_url()
                == core.core_data.config.get_default(core.ConfigKey.GAME_DATA_REPO)
                and show_alt
            ):
                alt = "https://gitlab.com/fieryhenry/bcdata/-/raw/main/metadata.json"
                res = dialog_creator.yes_no_key("use_alternative_repo", repo=alt)
                if res:
                    core.core_data.config.set(core.ConfigKey.GAME_DATA_REPO, alt)
                    return GameDataGetter.get_metadata(show_alt=False)

            return None
        return response

    @staticmethod
    def get_versions(metdata: dict[str, Any]) -> dict[str, dict[str, str]]:
        return metdata.get("versions", {})

    def get_packname(self, packname: str) -> str:
        if packname != "resLocal":
            return packname
        if self.cc != core.CountryCodeType.EN:
            return packname
        langs = core.CountryCode.get_langs()
        if self.lang in langs:
            return f"{packname}_{self.lang}"
        return packname

    @staticmethod
    def get_game_data_dir() -> core.Path:
        path = core.get_game_data_path()
        if path is None:
            return core.Path.get_data_folder().add("game_data")
        return path

    def get_file_path(self, pack_name: str, file_name: str) -> core.Path | None:
        pack_name = self.get_packname(pack_name)
        path = self.get_version_path()
        if path is None:
            return None
        return path.add(pack_name).add(file_name)

    def download_version_data(self):
        if self.url is None or self.filepath is None or self.version is None:
            return None
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)*", self.version):
            return None
        url = self.url + self.filepath
        region = self.cc.get_code()
        dest = Path(self.get_game_data_dir().path) / region / self.version
        with _download_lock:
            if (dest / "downloaded").exists():
                return True
            if self.print:
                color.color_print_key("downloading_compressed_data", url=url)
            expected = None
            if self.repo_url() == data_cache.DEFAULT_INDEX:
                expected = data_cache.checksum(
                    self.repo_url().rsplit("/", 1)[0] + "/checksums.json",
                    Path(core.Path.get_data_folder().path) / "indexes", region, self.version)
                if expected is None:
                    if self.print:
                        print("Cannot verify game data. Missing checksum for", region, self.version)
                    return None
            try:
                data_cache.install(url, dest, expected, core.RequestHandler.timeout())
            except (OSError, ValueError) as exc:
                if self.print:
                    print("Game data download failed:", exc)
                return None
            return True

    def get_version_path(self) -> core.Path | None:
        if self.version is None:
            return None
        return (
            GameDataGetter.get_game_data_dir().add(self.cc.get_code()).add(self.version)
        )

    def has_downloaded(self) -> bool:
        path = self.get_version_path()
        if path is None:
            return False
        return path.add("downloaded").exists()

    def get_file(self, pack_name: str, file_name: str) -> core.Data | bool:
        path = self.get_file_path(pack_name, file_name)
        if path is None:
            return False

        if path.exists():
            return path.read()
        else:
            res = self.try_download()
            if res is not None:
                return res
            path = self.get_file_path(pack_name, file_name)
            if path is None:
                return False

            if path.exists():
                return path.read()
            return self.has_downloaded()

    def try_download(self) -> bool | None:
        if self.has_downloaded():
            return True
        if self.download_version_data() is None:
            if self._local_fallback is None:
                return False
            self.version = self._local_fallback
            self.filepath = None
            self._local_fallback = None

    def save_file(self, pack_name: str, file_name: str) -> core.Data | bool:
        pack_name = self.get_packname(pack_name)
        data = self.get_file(pack_name, file_name)
        if isinstance(data, bool):
            return data

        path = self.get_file_path(pack_name, file_name)
        if path is None:
            return False
        path.parent().generate_dirs()
        data.to_file(path)
        return data

    def save_file_data(
        self, pack_name: str, file_name: str, data: core.Data
    ) -> core.Data | None:
        pack_name = self.get_packname(pack_name)

        path = self.get_file_path(pack_name, file_name)
        if path is None:
            return None
        path.parent().generate_dirs()
        data.to_file(path)
        return data

    def is_downloaded(self, pack_name: str, file_name: str) -> bool:
        pack_name = self.get_packname(pack_name)
        path = self.get_file_path(pack_name, file_name)
        if path is None:
            return False
        return path.exists()

    def download_from_path(
        self, path: str, retries: int = 2, display_text: bool = True
    ) -> core.Data | None:
        pack_name, file_name = path.split("/")
        pack_name = self.get_packname(pack_name)
        return self.download(pack_name, file_name, retries, display_text)

    def download(
        self,
        pack_name: str,
        file_name: str,
        retries: int = 2,
        display_text: bool = True,
    ) -> core.Data | None:
        retries -= 1
        pack_name = self.get_packname(pack_name)

        if self.is_downloaded(pack_name, file_name):
            path = self.get_file_path(pack_name, file_name)
            if path is None:
                return None
            try:
                return path.read()
            except FileNotFoundError:
                return None

        if retries == 0:
            return None

        version = self.version

        if version is None:
            if display_text:
                self.print_no_file(pack_name, file_name)
            return None

        if display_text and not self.has_downloaded():
            color.color_print_key(
                "downloading",
                file_name=file_name,
                pack_name=pack_name,
                country_code=self.cc.get_code(),
                version=version,
            )
        data = self.save_file(pack_name, file_name)
        if isinstance(data, bool):
            if not data and display_text:
                self.print_no_file(pack_name, file_name)
            return None

        data = self.download(pack_name, file_name, retries, display_text)
        if data is None:
            if display_text:
                self.print_no_file(pack_name, file_name)
            return None
        return data

    def download_all(
        self,
        pack_name: str,
        file_names: list[str],
        display_text: bool = True,
    ) -> list[tuple[str, core.Data] | None]:
        pack_name = self.get_packname(pack_name)

        callables: list[Callable[..., Any]] = []
        args: list[tuple[str, str, int, bool]] = []
        for file_name in file_names:
            callables.append(self.download)
            args.append((pack_name, file_name, 2, display_text))
        core.thread_run_many(callables, args)
        data_list: list[tuple[str, core.Data] | None] = []
        for file_name in file_names:
            path = self.get_file_path(pack_name, file_name)
            if path is None:
                data_list.append(None)
            elif not path.exists():
                data_list.append(None)
            else:
                data_list.append((file_name, path.read()))
        return data_list

    @staticmethod
    def get_downloaded_versions_region(cc: core.CountryCode) -> list[core.GameVersion]:
        versions: list[core.GameVersion] = []
        cc_str = cc.get_code()
        dir = GameDataGetter.get_game_data_dir().add(cc_str)
        if not dir.exists():
            return versions
        for version in GameDataGetter.get_game_data_dir().add(cc_str).get_dirs():
            if not version.exists():
                continue
            if not version.add("downloaded").exists():
                continue
            versions.append(core.GameVersion.from_string(version.basename()))

        return versions

    @staticmethod
    def get_all_downloaded_versions() -> dict[core.CountryCode, list[core.GameVersion]]:
        versions: dict[core.CountryCode, list[core.GameVersion]] = {}
        for cc in core.CountryCode.get_all():
            versions[cc] = GameDataGetter.get_downloaded_versions_region(cc)

        return versions

    @staticmethod
    def delete(cc: core.CountryCode, gv: core.GameVersion):
        path = GameDataGetter.get_game_data_dir().add(cc.get_code()).add(gv.to_string())
        path.remove()

    @staticmethod
    def delete_region(cc: core.CountryCode):
        path = GameDataGetter.get_game_data_dir().add(cc.get_code())
        path.remove()

    @staticmethod
    def delete_old_versions(to_keep: int) -> None:
        versions = GameDataGetter.get_all_downloaded_versions()
        for cc, cc_versions in versions.items():
            cc_versions.sort(reverse=True)
            for version in cc_versions[to_keep:]:
                GameDataGetter.delete(cc, version)

    def print_no_file(self, packname: str, file_name: str) -> None:
        if self.version is None:
            color.color_print_key("failed_to_get_game_versions")
        else:
            color.color_print_key(
                "failed_to_download_game_data",
                file_name=file_name,
                pack_name=packname,
                country_code=self.cc.get_code(),
                version=self.version,
                url=self.url,
            )
