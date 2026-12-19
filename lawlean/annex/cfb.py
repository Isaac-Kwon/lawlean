# SPDX-License-Identifier: Apache-2.0
"""A small reader for OLE2 / compound files (the container of HWP 5 documents); pure Python, read only.

Only what is needed: the directory tree and the streams (regular and mini). The data are untrusted: every chain is
bounded and a malformed file raises `CfbError`, nothing is executed."""
from __future__ import annotations

import struct

SIGNATURE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
FREE, END, FAT_SECT, DIFAT_SECT = 0xFFFFFFFF, 0xFFFFFFFE, 0xFFFFFFFD, 0xFFFFFFFC
MAX_STREAM = 256 * 1024 * 1024


class CfbError(ValueError):
    pass


class Cfb:
    def __init__(self, data: bytes) -> None:
        if len(data) < 512 or data[:8] != SIGNATURE:
            raise CfbError("not a compound file")
        self.data = data
        major, = struct.unpack_from("<H", data, 26)
        shift, mini_shift = struct.unpack_from("<HH", data, 30)
        if major not in (3, 4) or shift not in (9, 12) or mini_shift > shift:
            raise CfbError("unsupported compound file header")
        self.ss, self.mss = 1 << shift, 1 << mini_shift
        n_fat, first_dir, _, cutoff, first_mini, n_mini, first_difat, n_difat = struct.unpack_from("<IIIIIIII", data, 44)
        self.cutoff = cutoff
        difat = list(struct.unpack_from("<109I", data, 76))
        sect = first_difat
        for _ in range(min(n_difat, 4096)):
            if sect >= DIFAT_SECT:
                break
            vals = struct.unpack_from(f"<{self.ss // 4}I", self._sector(sect))
            difat += vals[:-1]
            sect = vals[-1]
        fat: list[int] = []
        for s in difat[:n_fat]:
            if s >= DIFAT_SECT:
                break
            fat += struct.unpack_from(f"<{self.ss // 4}I", self._sector(s))
        self.fat = fat
        self.mini_fat: list[int] = []
        if n_mini and first_mini < DIFAT_SECT:
            raw = self._chain(first_mini)
            self.mini_fat = list(struct.unpack_from(f"<{len(raw) // 4}I", raw))
        self.entries = self._directory(first_dir)
        self.mini_stream = self._chain(self.entries[0]["start"], self.entries[0]["size"]) if self.entries else b""

    def _sector(self, n: int) -> bytes:
        off = 512 + n * self.ss if self.ss == 512 else self.ss + n * self.ss
        chunk = self.data[off:off + self.ss]
        if len(chunk) < self.ss:
            raise CfbError("sector beyond the end of the file")
        return chunk

    def _chain(self, start: int, size: int | None = None) -> bytes:
        out, seen, s = [], set(), start
        while s < DIFAT_SECT:
            if s in seen or s >= len(self.fat) or len(seen) * self.ss > MAX_STREAM:
                raise CfbError("broken sector chain")
            seen.add(s)
            out.append(self._sector(s))
            s = self.fat[s]
        raw = b"".join(out)
        return raw if size is None else raw[:size]

    def _mini_chain(self, start: int, size: int) -> bytes:
        out, seen, s = [], set(), start
        while s < DIFAT_SECT:
            if s in seen or s >= len(self.mini_fat):
                raise CfbError("broken mini sector chain")
            seen.add(s)
            out.append(self.mini_stream[s * self.mss:(s + 1) * self.mss])
            s = self.mini_fat[s]
        return b"".join(out)[:size]

    def _directory(self, first: int) -> list[dict]:
        raw = self._chain(first)
        out = []
        for i in range(len(raw) // 128):
            e = raw[i * 128:(i + 1) * 128]
            n, = struct.unpack_from("<H", e, 64)
            kind = e[66]
            if kind == 0 or n < 2:
                out.append({"name": "", "type": 0, "left": FREE, "right": FREE, "child": FREE, "start": FREE, "size": 0})
                continue
            left, right, child = struct.unpack_from("<III", e, 68)
            start, size = struct.unpack_from("<IQ", e, 116)
            if self.ss == 512:
                size &= 0xFFFFFFFF
            out.append({"name": e[:n - 2].decode("utf-16-le", "replace"), "type": kind, "left": left, "right": right,
                        "child": child, "start": start, "size": size})
        return out

    def _siblings(self, i: int, seen: set[int]):
        if i >= len(self.entries) or i in seen:
            return
        seen.add(i)
        e = self.entries[i]
        yield from self._siblings(e["left"], seen)
        yield i
        yield from self._siblings(e["right"], seen)

    def listdir(self, dir_index: int = 0) -> list[tuple[str, int]]:
        child = self.entries[dir_index]["child"]
        return [(self.entries[i]["name"], i) for i in self._siblings(child, set())]

    def find(self, path: str) -> int | None:
        cur = 0
        for part in path.split("/"):
            hit = [i for n, i in self.listdir(cur) if n == part]
            if not hit:
                return None
            cur = hit[0]
        return cur

    def exists(self, path: str) -> bool:
        return self.find(path) is not None

    def stream(self, path: str) -> bytes:
        i = self.find(path)
        if i is None or self.entries[i]["type"] != 2:
            raise CfbError(f"no stream {path}")
        e = self.entries[i]
        if e["size"] > MAX_STREAM:
            raise CfbError("stream too large")
        if e["size"] < self.cutoff:
            return self._mini_chain(e["start"], e["size"])
        return self._chain(e["start"], e["size"])
