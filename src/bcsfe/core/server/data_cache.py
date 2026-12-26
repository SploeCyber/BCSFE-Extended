"""Validated HTTP indexes and staged game archive installation."""
from __future__ import annotations

import hashlib
import json
import lzma
import os
import re
import shutil
import tarfile
import tempfile
import time
import zipfile
from contextlib import ExitStack
from pathlib import Path
from typing import Any, Callable


DEFAULT_INDEX = "https://raw.githubusercontent.com/SploeCyber/BCData-Auto/main/metadata.json"


def index(url: str, cache: Path, valid: Callable[[Any], bool], ttl: int = 900,
          timeout: int = 5) -> dict[str, Any] | None:
    import requests
    path = cache / (hashlib.sha256(url.encode()).hexdigest() + ".json")
    headers = {}
    old = None
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(record, dict) and valid(record.get("data")):
            old = record["data"]
            if 0 <= time.time() - path.stat().st_mtime < ttl:
                return old
            if isinstance(record.get("etag"), str) and record["etag"]:
                headers["If-None-Match"] = record["etag"]
    except (OSError, ValueError):
        pass
    try:
        with requests.get(url, headers=headers, timeout=timeout) as response:
            if response.status_code == 304 and old is not None:
                path.touch()
                return old
            response.raise_for_status()
            data = response.json()
            if not valid(data):
                return old
            record = {"etag": response.headers.get("ETag"), "data": data}
    except (OSError, ValueError, requests.RequestException):
        return old
    try:
        cache.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cache) as folder:
            tmp = Path(folder) / "index"
            tmp.write_text(json.dumps(record), encoding="utf-8")
            tmp.replace(path)
    except OSError:
        pass
    return data


def valid_metadata(data: Any) -> bool:
    return (isinstance(data, dict) and isinstance(data.get("base_url"), str)
            and isinstance(data.get("versions"), dict) and bool(data["versions"])
            and all(isinstance(items, dict) and all(
                re.fullmatch(r"[0-9]+(?:\.[0-9]+)*", ver) and isinstance(asset, str)
                for ver, asset in items.items()) for items in data["versions"].values()))


def checksum(url: str, cache: Path, region: str, version: str) -> dict[str, Any] | None:
    def valid(data: Any) -> bool:
        if not isinstance(data, dict) or not isinstance(data.get(region), dict):
            return False
        entry = data[region].get(version)
        return (isinstance(entry, dict) and isinstance(entry.get("sha256"), str)
                and bool(re.fullmatch("[a-f0-9]{64}", entry["sha256"]))
                and all(type(entry.get(k)) is int and entry[k] > 0 for k in ("size", "files")))

    data = index(url, cache, valid)
    return data[region][version] if data else None


def read_language(dest: Path, pack: str, filename: str) -> bytes | None:
    try:
        with zipfile.ZipFile(dest / "languages.zip") as bundle:
            return bundle.read(f"{pack}/{filename}")
    except (KeyError, OSError, zipfile.BadZipFile):
        return None


def unpack(source: Path, dest: Path, compact: bool = False) -> int:
    count = 0
    folders = set()
    bundle = None
    with ExitStack() as stack, tarfile.open(source, mode="r|xz") as archive:
        for member in archive:
            name = member.name
            if (name.startswith("/") or "\\" in name or ":" in name or ".." in name.split("/")
                    or not (member.isdir() or member.isfile())):
                raise ValueError("Invalid archive member")
            if member.isdir():
                continue
            target = dest / name
            if target.name in {"downloaded", "languages.zip"}:
                raise ValueError("Invalid archive path")
            if target.parent not in folders:
                if not target.parent.resolve().is_relative_to(dest.resolve()):
                    raise ValueError("Invalid archive path")
                folders.add(target.parent)
                target.parent.mkdir(parents=True, exist_ok=True)
            stream = archive.extractfile(member)
            if stream is None:
                raise ValueError("Missing archive data")
            key = target.relative_to(dest).as_posix()
            if compact and key.startswith("resLocal_"):
                if bundle is None:
                    bundle = stack.enter_context(zipfile.ZipFile(
                        dest / "languages.zip", "x", zipfile.ZIP_DEFLATED, compresslevel=1))
                if key in bundle.NameToInfo:
                    raise ValueError("Duplicate language file")
                output = bundle.open(key, "w")
            else:
                output = target.open("xb")
            with stream, output as f:
                shutil.copyfileobj(stream, f)
            count += 1
    if not count:
        raise ValueError("Empty archive")
    return count


def install(url: str, dest: Path, expected: dict[str, Any] | None, timeout: int,
            compact: bool = False) -> None:
    import requests
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as folder:
        temp = Path(folder)
        archive = temp / "data.tar.xz"
        for attempt in range(3):
            try:
                digest = hashlib.sha256()
                with requests.get(url, stream=True, timeout=timeout) as response:
                    response.raise_for_status()
                    with archive.open("wb") as f:
                        for block in response.iter_content(128 * 1024):
                            digest.update(block)
                            f.write(block)
                break
            except requests.RequestException:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        if expected and (digest.hexdigest() != expected["sha256"]
                         or archive.stat().st_size != expected["size"]):
            raise ValueError("Archive checksum or size mismatch")
        staged = temp / "data"
        staged.mkdir()
        try:
            count = unpack(archive, staged, compact)
        except (tarfile.TarError, lzma.LZMAError, EOFError) as exc:
            raise ValueError("Invalid game data archive") from exc
        if expected and count != expected["files"]:
            raise ValueError("Archive file count mismatch")
        (staged / "downloaded").touch()
        if dest.is_symlink():
            raise ValueError("Unexpected version symlink")
        if dest.exists():
            if (dest / "downloaded").exists():
                return
            # Repair partial installs without deleting unrelated local files.
            for item in dest.rglob("*"):
                if item.is_symlink() or not item.resolve().is_relative_to(dest.resolve()):
                    raise ValueError("Unsafe local game data path")
            for item in staged.rglob("*"):
                if item.is_file() and item.name != "downloaded":
                    target = dest / item.relative_to(staged)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    item.replace(target)
            (staged / "downloaded").replace(dest / "downloaded")
        else:
            staged.rename(dest)
