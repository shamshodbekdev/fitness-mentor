"""Storage abstraction. ``LocalStorage`` keeps files outside the repo and the web root.

An S3-compatible backend can implement the same protocol later without touching callers.
"""

from __future__ import annotations

import asyncio
import os
import re
import shutil
from collections.abc import AsyncIterator
from pathlib import Path
from typing import Protocol

_KEY_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_\-./]{0,250}$")


class InvalidKey(ValueError):
    pass


def validate_key(key: str) -> str:
    if not _KEY_RE.match(key) or ".." in key or key.startswith("/"):
        raise InvalidKey(key)
    return key


class Storage(Protocol):
    def local_path(self, key: str) -> Path: ...
    def exists(self, key: str) -> bool: ...
    def size(self, key: str) -> int: ...
    async def save_bytes(self, key: str, data: bytes) -> int: ...
    async def save_stream(self, key: str, chunks: AsyncIterator[bytes]) -> int: ...
    async def append(self, key: str, data: bytes) -> int: ...
    async def move(self, src: str, dst: str) -> None: ...
    async def delete(self, key: str) -> None: ...


class LocalStorage:
    def __init__(self, root: Path) -> None:
        self.root = root.resolve()

    def local_path(self, key: str) -> Path:
        path = (self.root / validate_key(key)).resolve()
        if self.root not in path.parents:
            raise InvalidKey(key)
        return path

    def exists(self, key: str) -> bool:
        return self.local_path(key).is_file()

    def size(self, key: str) -> int:
        return self.local_path(key).stat().st_size

    def _prepare(self, key: str) -> Path:
        path = self.local_path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    async def save_bytes(self, key: str, data: bytes) -> int:
        path = self._prepare(key)
        tmp = path.with_suffix(path.suffix + ".part")
        await asyncio.to_thread(tmp.write_bytes, data)
        await asyncio.to_thread(os.replace, tmp, path)
        return len(data)

    async def save_stream(self, key: str, chunks: AsyncIterator[bytes]) -> int:
        path = self._prepare(key)
        tmp = path.with_suffix(path.suffix + ".part")
        written = 0
        with tmp.open("wb") as fh:
            async for chunk in chunks:
                await asyncio.to_thread(fh.write, chunk)
                written += len(chunk)
        await asyncio.to_thread(os.replace, tmp, path)
        return written

    async def append(self, key: str, data: bytes) -> int:
        path = self._prepare(key)

        def _write() -> int:
            with path.open("ab") as fh:
                fh.write(data)
            return path.stat().st_size

        return await asyncio.to_thread(_write)

    async def move(self, src: str, dst: str) -> None:
        target = self._prepare(dst)
        await asyncio.to_thread(shutil.move, self.local_path(src), target)

    async def delete(self, key: str) -> None:
        path = self.local_path(key)
        await asyncio.to_thread(path.unlink, True)
