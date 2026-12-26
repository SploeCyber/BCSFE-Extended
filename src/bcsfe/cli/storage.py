"""Preview and remove only recognized, inactive game downloads."""
from __future__ import annotations

import os
import re
import shutil
import stat
from pathlib import Path

from bcsfe import core
from bcsfe.cli import color, dialog_creator


def regular(entry: os.stat_result, directory: bool) -> bool:
    check = stat.S_ISDIR if directory else stat.S_ISREG
    return check(entry.st_mode) and not getattr(entry, "st_file_attributes", 0) & 1024


def inspect_version(folder: Path) -> int | None:
    if not re.fullmatch(r"[0-9]{1,2}\.[0-9]{1,2}\.[0-9]{1,2}", folder.name):
        return None
    if folder.parent.name not in {"en", "jp", "kr", "tw"}:
        return None
    if not all(regular(p.lstat(), True) for p in (folder.parent, folder)):
        return None
    if not (folder / "downloaded").is_file() or not (folder / "DataLocal").is_dir():
        return None
    size = 0
    for path in folder.iterdir():
        if path.name in {"languages.zip", "downloaded"} or re.fullmatch(
            r"\.names-[0-9a-f]{16}\.json", path.name
        ):
            info = path.lstat()
            if not regular(info, False):
                return None
            size += info.st_size
            continue
        if not re.fullmatch(r"DataLocal|resLocal(?:_[a-z]{2})?", path.name):
            return None
        if not regular(path.lstat(), True):
            return None
        with os.scandir(path) as files:
            for item in files:
                if not item.name.lower().endswith((".csv", ".json", ".tsv", ".preset")):
                    return None
                info = item.stat(follow_symlinks=False)
                if not regular(info, False):
                    return None
                size += info.st_size
    return size


def candidates(root: Path, protected: set[str]) -> dict[Path, int]:
    found = {}
    for cc in core.CountryCode.get_all_str():
        region = root / cc
        if not region.is_dir() or not regular(region.lstat(), True):
            continue
        versions = [p for p in region.iterdir() if re.fullmatch(r"\d{1,2}\.\d{1,2}\.\d{1,2}", p.name)
                    and regular(p.lstat(), True) and (p / "downloaded").is_file()]
        versions.sort(key=lambda p: tuple(map(int, p.name.split("."))), reverse=True)
        for folder in versions[1:]:
            if folder.name in protected:
                continue
            size = inspect_version(folder)
            if size is not None:
                found[folder] = size
    return found


def cleanup(save: core.SaveFile):
    root = Path(core.GameDataGetter.get_game_data_dir().path).resolve()
    active = core.core_data.get_game_data_getter(save)
    protected = {save.game_version.to_string(), active.version or "",
                 core.core_data.config.get_str(core.ConfigKey.GAME_DATA_VERSION)}
    if active._local_fallback:
        protected.add(active._local_fallback)
    found = candidates(root, protected)
    if not found:
        color.color_print_key("cleanup_empty")
        return
    items = list(found)
    labels = [f"{p.parent.name.upper()}   {p.name}    {found[p]/1048576:.2f} MiB" for p in items]
    choices = dialog_creator.multi_select_indexes_key(labels, "cleanup_select")
    if not choices:
        return
    selected = [items[i] for i in sorted(set(choices))]
    for folder in selected:
        print(folder)
    total = sum(found[p] for p in selected)
    if not dialog_creator.yes_no_key("cleanup_confirm", size=f"{total/1048576:.2f}"):
        return
    count = freed = 0
    for folder in selected:
        try:
            if folder.resolve() != folder or inspect_version(folder) != found[folder]:
                continue
            shutil.rmtree(folder)
            count += 1
            freed += found[folder]
        except OSError as exc:
            print(exc)
    color.color_print_key("cleanup_done", count=count, size=f"{freed/1048576:.2f}")
