# SPDX-License-Identifier: Apache-2.0
"""Redaction of run files before they are hashed for the public export, and the post-scan of the written tree.

What is removed: machine and user fields of run manifests, absolute local paths, host names given at run time,
e-mail addresses and IP addresses. Nothing names a host in this code: host tokens come from `--redact-hosts`,
`--redact-hosts-file`, the environment (`LAWLEAN_PRIVACY_DENYLIST`, `LAWLEAN_PRIVACY_DENYLIST_FILE`) or a
`privacy-denylist.local.txt` in a directory above the workspace (the same sources as tests/test_privacy_guard.py).
The machine's own host and user name are added automatically.

Placeholders: `<workspace>/...`, `<home>/...`, `<path>`, `<host>`, `<user>`, `<email>`, `<ip>`.
Files that are neither text nor images are not redacted and not exported (`Redactor.classify` -> "binary").
"""
from __future__ import annotations

import getpass
import json
import os
import re
import socket
from dataclasses import dataclass, field
from pathlib import Path

JSON_EXT = {".json"}
JSONL_EXT = {".jsonl", ".ndjson"}
TEXT_EXT = {".jsonl", ".ndjson", ".json", ".tsv", ".csv", ".md", ".lean", ".codes", ".py", ".txt", ".toml", ".yml", ".yaml",
            ".sh", ".ps1", ".cfg", ".ini", ".html", ".xml", ".svg", ".tex", ".bib", ".log", ".rst"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico"}

# fields dropped from a run manifest (any depth), and from other JSON when the value is a string
MANIFEST_DROP = {"host", "hostname", "machine", "machine_name", "node", "nodename", "computer", "computername",
                 "user", "username", "login", "whoami", "user_home", "home"}
JSON_HOST_KEYS = {"host", "hostname", "machine"}

GENERIC_ACCOUNTS = {"root", "user", "admin", "runner", "ubuntu", "administrator", "localhost", "codespace"}
ALLOWED_USERS = {"user", "username", "name", "you", "runner"}
ALLOWED_EMAILS = {"noreply@anthropic.com", "git@github.com"}
ALLOWED_EMAIL_DOMAINS = ("example.com", "example.org", "example.net", ".example", ".invalid", ".test")
ALLOWED_IP_PREFIXES = ("127.", "0.0.0.0", "255.255.255.", "192.0.2.", "198.51.100.", "203.0.113.")
ALLOWED_PHRASES = ("apache spark", "pyspark", "spark sql")

_SEP = r"(?:\\\\|\\|/)"
_SEG = r"[^\s\"'`<>|,;()\[\]{}*?\\/]"
_TAIL = rf"(?:{_SEP}+{_SEG}+)*"
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}")
IP = re.compile(r"(?<![\w.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\w]|\.\d)")
USER_ABS = re.compile(rf"(?:\b[A-Za-z]:{_SEP}+(?i:Users)|(?:(?<![\w.}}>/])|(?<=file://))/(?:home|Users)){_SEP}+(?P<user>{_SEG}+)(?P<tail>{_TAIL})")
# system and mount roots: /root, /mnt, /scratch, /media/<user>, /Volumes/<user>, /run/media/<user>
MOUNT_ABS = re.compile(rf"(?:(?<![\w.}}>/])|(?<=file://))/(?:mnt|scratch|root|media|Volumes|run/media)(?:{_SEP}+{_SEG}+)+")
TILDE_USER = re.compile(rf"(?<![\w.}}>/~])~(?P<user>[A-Za-z_][A-Za-z0-9._-]*)(?P<tail>(?:{_SEP}+{_SEG}+)+)")
PRIVATE_HOST = re.compile(r"\b(?:[a-z0-9-]+\.)+ts\.net\b|(?://|@)(?:[a-z0-9-]+\.)+(?:lan|internal)\b", re.I)
HOST_FIELD = re.compile(r"([\"'](?:host|hostname|machine)[\"']\s*:\s*[\"'])([^\"'<>{}$]+)([\"'])")
# post-scan patterns (same kinds as tests/test_privacy_guard.py)
POST_USER_PATH = re.compile(r"(?:\b[A-Za-z]:(?:\\{1,2}|/)(?i:Users)(?:\\{1,2}|/)|(?:(?<![\w.}>])|(?<=file://))/(?:home|Users)/)([A-Za-z0-9._-]+)")
POST_MOUNT_PATH = re.compile(r"(?:(?<![\w.}>/])|(?<=file://))/(?:mnt|scratch|root|media|Volumes|run/media)/[A-Za-z0-9]")
POST_TILDE_USER = re.compile(r"(?<![\w.}>/~])~[A-Za-z_][A-Za-z0-9._-]*/")


def load_tokens(extra: list[str] | None = None, files: list[Path] | None = None, workspace: Path | None = None) -> list[str]:
    """Host/account tokens: given names, files (one per line, `#` comments), the environment, a local denylist file
    above the workspace, and this machine's own host and user name."""
    text = "\n".join(extra or []).replace(",", "\n") + "\n" + os.environ.get("LAWLEAN_PRIVACY_DENYLIST", "").replace(",", "\n")
    paths = list(files or [])
    env_file = os.environ.get("LAWLEAN_PRIVACY_DENYLIST_FILE")
    if env_file:
        paths.append(Path(env_file))
    elif workspace is not None:
        found = next((p / "privacy-denylist.local.txt" for p in [workspace, *workspace.parents]
                      if (p / "privacy-denylist.local.txt").is_file()), None)
        if found:
            paths.append(found)
    for p in paths:
        text += "\n" + Path(p).read_text(encoding="utf-8-sig")
    names = [n.strip() for n in text.splitlines() if n.strip() and not n.strip().startswith("#")]
    try:
        names += [n for n in (socket.gethostname().split(".")[0], getpass.getuser())
                  if len(n) >= 4 and n.lower() not in GENERIC_ACCOUNTS]
    except (OSError, KeyError):
        pass
    return sorted(set(names), key=str.lower)


def _token_re(names: list[str]) -> re.Pattern | None:
    if not names:
        return None
    alt = "|".join(re.escape(n) for n in sorted(set(names), key=len, reverse=True))
    return re.compile(rf"(?<![A-Za-z0-9])(?:{alt})(?![A-Za-z0-9])", re.I)


def _allowed_email(m: str) -> bool:
    low = m.lower()
    return low in ALLOWED_EMAILS or low.endswith(ALLOWED_EMAIL_DOMAINS)


_PHRASE_RX = [re.compile(re.escape(ph)) for ph in ALLOWED_PHRASES]      # compiled once (was re-escaped per line)


def _phrase_spans(line: str) -> list[tuple[int, int]]:
    low = line.lower()
    return [(m.start(), m.end()) for rx in _PHRASE_RX for m in rx.finditer(low)]


def _segments(tail: str) -> list[str]:
    return [s for s in re.split(r"[\\/]+", tail) if s]


@dataclass
class FileResult:
    kind: str                 # text | image | binary
    changed: bool = False
    note: str = ""


@dataclass
class Redactor:
    workspace: Path | None = None
    home: Path | None = None
    tokens: list[str] = field(default_factory=list)
    extra_roots: list[Path] = field(default_factory=list)
    own_user: str = ""
    stats: dict = field(default_factory=lambda: {"files": 0, "changed": 0, "binary": 0})

    def __post_init__(self) -> None:
        self.home = self.home or Path.home()
        if not self.own_user:
            try:
                self.own_user = getpass.getuser()
            except (OSError, KeyError):
                self.own_user = ""
        self._tok = _token_re(self.tokens)
        self._roots = [self._root_re(r, "<workspace>") for r in ([self.workspace] if self.workspace else []) + list(self.extra_roots)]
        self._roots.append(self._root_re(self.home, "<home>"))
        self._roots = [r for r in self._roots if r]

    # ---- text
    @staticmethod
    def _root_re(root: Path | None, placeholder: str):
        if not root:
            return None
        parts = [p for p in re.split(r"[\\/]+", str(root)) if p and p != ":"]
        if not parts:
            return None
        body = (_SEP + "+").join(re.escape(p) for p in parts)
        lead = r"(?:/)?" if str(root).startswith("/") else ""
        rx = re.compile(rf"(?<![\w.}}>]){lead}{body}(?P<tail>{_TAIL})", re.I)
        return rx, placeholder

    def _user_path(self, m: re.Match) -> str:
        segs = _segments(m.group("tail"))
        low = [s.lower() for s in segs]
        user = m.group("user")
        if low[:2] == ["documents", "lawlean"]:
            return "<workspace>" + "".join("/" + s for s in segs[2:])
        if low[:1] == ["lawlean"]:
            return "<workspace>" + "".join("/" + s for s in segs[1:])
        if user.lower() in ALLOWED_USERS:
            return m.group(0)
        if self.own_user and user.lower() == self.own_user.lower():
            return "<home>" + "".join("/" + s for s in segs)
        return "<path>"

    def text(self, s: str) -> str:
        """Redact one string (a line, or a JSON string value)."""
        if not s:
            return s
        for rx, ph in self._roots:
            s = rx.sub(lambda m, ph=ph: ph + "".join("/" + x for x in _segments(m.group("tail"))), s)
        s = USER_ABS.sub(self._user_path, s)
        s = MOUNT_ABS.sub("<path>", s)
        s = TILDE_USER.sub(lambda m: "<home>" + "".join("/" + x for x in _segments(m.group("tail"))), s)
        s = HOST_FIELD.sub(lambda m: m.group(1) + "<host>" + m.group(3), s)
        s = PRIVATE_HOST.sub(lambda m: m.group(0)[: len(m.group(0)) - len(m.group(0).lstrip("/@"))] + "<host>", s)
        s = EMAIL.sub(lambda m: m.group(0) if _allowed_email(m.group(0)) else "<email>", s)
        s = IP.sub(lambda m: m.group(0) if m.group(0).startswith(ALLOWED_IP_PREFIXES) else "<ip>", s)
        if self._tok and self._tok.search(s):          # the phrase spans are only needed when a token matches
            spans = _phrase_spans(s)
            s = self._tok.sub(lambda m: m.group(0) if any(a <= m.start() and m.end() <= b for a, b in spans) else "<host>", s)
        return s

    def obj(self, o, manifest: bool = False):
        """Redact a parsed JSON value; returns (new value, changed)."""
        if isinstance(o, str):
            n = self.text(o)
            return n, n != o
        if isinstance(o, list):
            out, ch = [], False
            for x in o:
                v, c = self.obj(x, manifest)
                out.append(v)
                ch |= c
            return out, ch
        if isinstance(o, dict):
            out, ch = {}, False
            for k, x in o.items():
                kl = str(k).lower()
                if manifest and kl in MANIFEST_DROP:
                    ch = True
                    continue
                if not manifest and kl in JSON_HOST_KEYS and isinstance(x, str) and x and not (x.startswith("<") and x.endswith(">")):
                    out[k], ch = "<host>", True
                    continue
                nk = self.text(k) if isinstance(k, str) else k
                v, c = self.obj(x, manifest)
                out[nk] = v
                ch |= c or nk != k
            return out, ch
        return o, False

    # ---- files
    @staticmethod
    def classify(path: Path) -> str:
        ext = path.suffix.lower()
        if ext in IMAGE_EXT:
            return "image"
        if ext in TEXT_EXT:
            return "text"
        with path.open("rb") as fh:
            head = fh.read(8192)
        if not head:
            return "text"
        if b"\0" in head:
            return "binary"
        try:
            head.decode("utf-8")
        except UnicodeDecodeError as e:
            if e.start < len(head) - 4:
                return "binary"
        return "text"

    def _line(self, raw: bytes) -> bytes:
        return self.text(raw.decode("utf-8", "surrogateescape")).encode("utf-8", "surrogateescape")

    def _jsonl_line(self, raw: bytes) -> bytes:
        body = raw.rstrip(b"\r\n")
        eol = raw[len(body):]
        if not body.strip():
            return raw
        try:
            doc = json.loads(body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return self._line(raw)
        new, changed = self.obj(doc)
        if not changed:
            return raw
        sep = (", ", ": ") if b'": ' in body else (",", ":")
        return json.dumps(new, ensure_ascii=False, separators=sep).encode("utf-8") + eol

    def file(self, src: Path, dst: Path, rel: str) -> FileResult:
        """Write the redacted copy of `src` to `dst` (parent exists). `changed` False means dst is a plain copy and the
        caller may keep using src."""
        kind = self.classify(src)
        self.stats["files"] += 1
        if kind == "binary":
            self.stats["binary"] += 1
            return FileResult("binary")
        if kind == "image":
            return FileResult("image")
        ext = src.suffix.lower()
        manifest = rel == "manifest.json"
        changed = False
        if ext in JSON_EXT:
            raw = src.read_bytes()
            try:
                if raw.startswith(b"\xef\xbb\xbf"):
                    raise ValueError("bom")
                doc = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                doc = None
            if doc is not None:
                new, changed = self.obj(doc, manifest)
                if changed:
                    txt = raw.decode("utf-8")
                    second = txt.split("\n", 2)[1] if txt.count("\n") > 1 else ""
                    indent = (len(second) - len(second.lstrip(" ")) or None) if txt[:2] in ("{\n", "[\n") else None
                    if txt[:2] in ("{\n", "[\n") and second.startswith("\t"):
                        indent = "\t"
                    out = json.dumps(new, ensure_ascii=False, indent=indent)
                    if txt.endswith("\n"):
                        out += "\n"
                    dst.write_bytes(out.encode("utf-8"))
                    self.stats["changed"] += 1
                    return FileResult("text", True)
                return FileResult("text", False)
        changed = self.lines(src, dst, ext)
        if changed:
            self.stats["changed"] += 1
        return FileResult("text", changed)

    def lines(self, src: Path, dst: Path, ext: str, start: int = 0, end: int | None = None) -> bool:
        """Redact the lines of `src` that start in the byte range [start, end) (the whole file by default) into `dst`;
        True when any line changed. A range begins at the first line start at or after `start`, so consecutive
        ranges cut at the same offsets cover every line exactly once."""
        fn = self._jsonl_line if ext in JSONL_EXT else self._line
        changed = False
        with src.open("rb") as fin, dst.open("wb") as fout:
            pos = start
            if start:
                fin.seek(start - 1)
                pos = start - 1 + len(fin.readline())        # the line crossing `start` belongs to the previous range
            for raw in fin:
                if end is not None and pos >= end:
                    break
                pos += len(raw)
                new = fn(raw)
                changed |= new != raw
                fout.write(new)
        return changed

    # ---- post-scan
    def check_line(self, line: str) -> list[str]:
        kinds = []
        m = POST_USER_PATH.search(line)
        while m:
            if m.group(1).lower() not in ALLOWED_USERS:
                kinds.append("user-path")
                break
            m = POST_USER_PATH.search(line, m.end())
        if POST_MOUNT_PATH.search(line):
            kinds.append("mount-path")
        if POST_TILDE_USER.search(line):
            kinds.append("tilde-user")
        if any(not _allowed_email(e) for e in EMAIL.findall(line)):
            kinds.append("email")
        if any(not i.startswith(ALLOWED_IP_PREFIXES) for i in IP.findall(line)):
            kinds.append("ip")
        if PRIVATE_HOST.search(line):
            kinds.append("private-host")
        if HOST_FIELD.search(line):
            kinds.append("host-field")
        if self._tok and self._tok.search(line):
            spans = _phrase_spans(line)
            if any(not any(a <= t.start() and t.end() <= b for a, b in spans) for t in self._tok.finditer(line)):
                kinds.append("host-token")
        return kinds


_S: dict = {}
SCAN_BATCH_BYTES = 16 << 20
SCAN_BATCH_FILES = 200
SCAN_RANGE_BYTES = 4 << 20       # a text file of at least twice this is scanned in line ranges by several tasks


def _init_scan(args: dict | None) -> None:
    _S["red"] = Redactor(**args) if args is not None else None


def _scan_lines(red: Redactor, lines, limit: int) -> tuple:
    """-> (rows seen, hits kept (at most `limit`: line within the given lines, kind), hit count)."""
    hits, total, n = [], 0, 0
    for n, raw in enumerate(lines, 1):
        for kind in red.check_line(raw.decode("utf-8", "surrogateescape")):
            total += 1
            if len(hits) < limit:
                hits.append((n, kind))
    return n, hits, total


def _t_scan(task: tuple) -> list:
    """("files", root, [rel...], limit) -> [(is text, hits, count) per file]; ("range", root, rel, start, end, limit)
    -> [(rows, hits, count)] of the lines starting in the byte range."""
    from . import par
    red, cur = _S["red"], ""
    try:
        if task[0] == "range":
            _, root, cur, start, end, limit = task
            return [_scan_lines(red, par.range_lines(Path(root) / cur, start, end), limit)]
        _, root, rels, limit = task
        out = []
        for cur in rels:
            p = Path(root) / cur
            if red.classify(p) != "text":
                out.append((False, [], 0))
                continue
            with p.open("rb") as fh:
                rows, hits, total = _scan_lines(red, fh, limit)
            out.append((True, hits, total))
        return out
    except Exception as e:
        raise PostScanWorkerError(f"post-scan of {cur}: {type(e).__name__}: {e}") from None


class PostScanWorkerError(RuntimeError):
    """A file of the tree could not be scanned."""


def scan_tree(root: Path, red: Redactor, limit: int = 200, workers: int = 1) -> dict:
    """Post-scan of an output tree. Findings carry file (relative), line and kind only, never the text. The files are
    scanned by `workers` processes (small ones in batches, big text files in line ranges whose row counts give the
    line numbers); the findings are merged in walk order, so the result does not depend on the worker count."""
    from lawlean.platform import parallel
    from . import par
    files = []
    for dp, _, fns in os.walk(root):
        for fn in sorted(fns):
            p = Path(dp) / fn
            files.append((p.relative_to(root).as_posix(), p.stat().st_size))
    tasks: list[tuple] = []            # ("files", ...) | ("range", ...), in walk order
    cur, nbytes = [], 0
    for rel, size in files:
        if size >= 2 * SCAN_RANGE_BYTES and red.classify(root / rel) == "text":
            if cur:
                tasks.append(("files", str(root), cur, limit))
                cur, nbytes = [], 0
            for a, b in par.cuts(size, SCAN_RANGE_BYTES):
                tasks.append(("range", str(root), rel, a, b, limit))
            continue
        if cur and (nbytes + size > SCAN_BATCH_BYTES or len(cur) >= SCAN_BATCH_FILES):
            tasks.append(("files", str(root), cur, limit))
            cur, nbytes = [], 0
        cur.append(rel)
        nbytes += size
    if cur:
        tasks.append(("files", str(root), cur, limit))
    args = dict(workspace=red.workspace, home=red.home, tokens=list(red.tokens), extra_roots=list(red.extra_roots),
                own_user=red.own_user)
    findings, binary, total = [], 0, 0
    offset: dict[str, int] = {}                      # rows of the earlier ranges of the file being merged
    for task, res in zip(tasks, parallel.pmap(_t_scan, tasks, workers, initializer=_init_scan, initargs=(args,),
                                              chunksize=1, quiet=True)):
        if task[0] == "range":
            rel = task[2]
            rows, hits, count = res[0]
            total += count
            for n, kind in hits:
                if len(findings) < limit:
                    findings.append({"file": rel, "line": offset.get(rel, 0) + n, "kind": kind})
            offset[rel] = offset.get(rel, 0) + rows
            continue
        for rel, (text, hits, count) in zip(task[2], res):
            if not text:
                binary += 1
                continue
            total += count
            for n, kind in hits:
                if len(findings) < limit:
                    findings.append({"file": rel, "line": n, "kind": kind})
    return {"files_scanned": len(files) - binary, "binary_skipped": binary, "findings": findings, "finding_count": total}


class PostScanError(RuntimeError):
    def __init__(self, result: dict):
        super().__init__(f"post-scan found {result['finding_count']} remaining hit(s)")
        self.result = result
