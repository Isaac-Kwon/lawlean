# SPDX-License-Identifier: Apache-2.0
"""Remote hosts: the aliases of ``hosts.local.toml`` (or the ``[hosts]`` table of ``compute-profiles.local.toml``) in the workspace.

Both files are local and git-ignored. A host entry names how to reach a machine that holds a full copy of the workspace::

    [hosts.gpu1]
    destination = "gpu1-box"                   # anything ``ssh`` takes: an alias of ~/.ssh/config, or user@name
    workspace = "/data/lawlean"        # the workspace directory on that machine
    profile = "big-gpu"                # its compute profile (a name; the only thing a manifest records of the host)
    cli = "lawlean-cli"                # optional: the command that starts the CLI there
    daemon = "lawleand"                # optional: the command that starts the daemon there
    repo = "/data/lawlean/lawlean"     # optional: the checkout whose commit is compared (default: <workspace>/lawlean)
    out = "/data/lawlean/out"          # optional: default <workspace>/out
    ssh_options = ["-p", "2222"]       # optional: more arguments for every ssh call

Nothing of this is ever written to a committed file, a run manifest or the output of a command: commands say the alias and the
profile, never the destination or a path.
"""
from __future__ import annotations

import re
import shlex
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from lawlean.platform import config

LOCAL = "local"                     # the reserved alias of this computer
ALIAS = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")       # it names a file under out/hosts/


class HostError(Exception):
    """A host alias is unknown, or its entry is incomplete."""


@dataclass(frozen=True)
class Host:
    alias: str
    ssh: str
    workspace: str
    profile: str = ""
    cli: str = "lawlean-cli"
    daemon: str = "lawleand"
    repo: str = ""
    out: str = ""
    ssh_options: tuple = field(default_factory=tuple)

    @property
    def out_dir(self) -> str:
        return self.out or self.workspace.rstrip("/") + "/out"

    @property
    def repo_dir(self) -> str:
        return self.repo or self.workspace.rstrip("/") + "/lawlean"

    def redact(self, text: str) -> str:
        """Text from ssh with the destination and the remote paths replaced by the alias (for messages)."""
        for secret in sorted({self.ssh, self.workspace, self.out_dir, self.repo_dir}, key=len, reverse=True):
            if len(secret) > 2:
                text = text.replace(secret, f"<{self.alias}>")
        # ssh reports what ~/.ssh/config resolves the destination to, which the entry here does not say
        text = re.sub(r"(?i)(connect to host|resolve hostname) [^\s:]+", lambda m: f"{m[1]} <{self.alias}>", text)
        text = re.sub(r"[\w.+-]+@[\w.:%\[\]-]+", f"<{self.alias}>", text)
        text = re.sub(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", f"<{self.alias}>", text)
        return re.sub(r"/(?:home|Users)/[^/\s'\":]+", "<home>", text)


def _from_home(path: str) -> str:
    """``~/x`` as ``./x``: every argument of a remote command is quoted, so the shell there does not expand ``~``, and an ssh
    command starts in the home directory."""
    return "." if path == "~" else "./" + path[2:] if path.startswith("~/") else path


def _command(text: str) -> str:
    return shlex.join(_from_home(x) for x in shlex.split(text))


def _make(alias: str, e: dict) -> Host:
    if not ALIAS.fullmatch(alias):
        raise HostError(f"host {alias!r}: an alias is letters, digits, dot, dash and underscore, and starts with a letter or digit")
    if not isinstance(e, dict):
        raise HostError(f"host {alias!r}: the entry must be a table")
    e = {**e, "ssh": e.get("destination") or e.get("ssh")}
    for key, shown in (("ssh", "destination"), ("workspace", "workspace")):
        if not isinstance(e.get(key), str) or not e[key]:
            raise HostError(f"host {alias!r}: the key {shown!r} is missing in the hosts file")
    if e["ssh"].startswith("-"):
        raise HostError(f"host {alias!r}: ssh must be a destination, not an option")
    opts = e.get("ssh_options", [])
    if not isinstance(opts, list) or not all(isinstance(x, str) for x in opts):
        raise HostError(f"host {alias!r}: ssh_options must be a list of strings")
    return Host(alias, e["ssh"], _from_home(e["workspace"]), str(e.get("profile", "")), _command(str(e.get("cli", "lawlean-cli"))),
                _command(str(e.get("daemon", "lawleand"))), _from_home(str(e.get("repo", ""))), _from_home(str(e.get("out", ""))),
                tuple(opts))


def load(workspace: Path) -> dict[str, Host]:
    """Every alias of ``config.hosts(workspace)`` as a ``Host``."""
    try:
        entries = config.hosts(Path(workspace))
    except tomllib.TOMLDecodeError as e:
        raise HostError(f"a hosts file is not valid TOML: {e}") from None
    found: dict[str, Host] = {}
    for alias, entry in entries.items():
        if alias == LOCAL:
            raise HostError(f"{LOCAL!r} is the name of this computer and cannot be a host alias")
        found[alias] = _make(alias, entry)
    return found


def get(workspace: Path, alias: str) -> Host:
    hosts = load(workspace)
    if alias not in hosts:
        known = ", ".join(sorted(hosts)) or "none defined"
        raise HostError(f"unknown host {alias!r} (known: {known}); define it in hosts.local.toml of the workspace")
    return hosts[alias]


def names(workspace: Path) -> list[str]:
    try:
        return sorted(load(workspace))
    except HostError:
        return []
