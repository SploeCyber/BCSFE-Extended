"""Local save checkpoints. Keep serialized bytes off worker threads."""
from __future__ import annotations

import os
from pathlib import Path
import tempfile
from typing import Any

from bcsfe import core


def atomic_write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(content)
            out.flush()
            os.fsync(out.fileno())
        except BaseException:
            out.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def snapshot(save: core.SaveFile) -> bytes:
    data = bytes(save.to_data())
    if not save.verify_hash():
        raise core.FailedToSaveError("Invalid save checksum")
    return data


def describe(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    lines = []
    for key in sorted(before.keys() | after.keys()):
        a, b = before.get(key), after.get(key)
        if a == b:
            continue
        if key in {"xp", "catfood", "current_energy", "rare_tickets", "np",
                   "leadership", "normal_tickets", "game_version", "tutorial_state"}:
            lines.append(f"{key}    {a} -> {b}")
        else:
            lines.append(key)
    return lines


class History:
    def __init__(self, save: core.SaveFile, path: Path):
        self.path = path
        self.initial = self.current = snapshot(save)
        self.past: list[bytes] = []
        self.future: list[bytes] = []
        atomic_write(path, self.current)

    def record(self, save: core.SaveFile) -> None:
        new = snapshot(save)
        if new == self.current:
            return
        atomic_write(self.path, new)
        self.past = self.past[-19:] + [self.current]
        self.future.clear()
        self.current = new

    def move(self, save: core.SaveFile, redo: bool) -> bool:
        source, target = (self.future, self.past) if redo else (self.past, self.future)
        if not source:
            return False
        data = source[-1]
        restored = core.SaveFile(core.Data(data), package_name=save.package_name)
        if snapshot(restored) != data:
            raise core.FailedToLoadError("Checkpoint failed round-trip validation")
        restored.save_path = save.save_path
        atomic_write(self.path, data)
        save.__dict__.clear()
        save.__dict__.update(restored.__dict__)
        target.append(self.current)
        self.current = source.pop()
        return True

    def changes(self, save: core.SaveFile) -> list[str]:
        return describe(core.SaveFile(core.Data(self.initial)).to_dict(), save.to_dict())
