# SPDX-License-Identifier: Apache-2.0
"""``lawlean-gui``: find or start the local daemon, locate the Electron shell, open it detached.

The daemon and the shell both outlive this command: closing the window never stops a job.

Where the shell is looked for (first hit wins):

1. ``--shell`` / ``LAWLEAN_GUI_BIN`` / ``[gui] shell`` in lawlean.toml: an executable of a packaged build.
2. A packaged build of a lawlean-desktop checkout (``dist/<os>-unpacked``) or installed for the user.
3. The development build of a lawlean-desktop checkout (``npm ci`` and ``npm run build:ui`` done), run with its own
   Electron. The checkout is ``--desktop`` / ``LAWLEAN_DESKTOP`` / ``[gui] desktop``, else
   ``<workspace>/lawlean-desktop``, else ``lawlean-desktop`` beside this checkout. The former layout (a
   lawlean-viewer checkout with the shell in ``desktop/``) is still accepted as a fallback, through ``--viewer`` /
   ``LAWLEAN_VIEWER`` / ``[gui] viewer`` or the same places.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

from lawlean.daemon import client as daemon_client
from lawlean.platform import config

EXE = "Lawlean.exe" if sys.platform == "win32" else "Lawlean"


@dataclass
class Shell:
    argv: list[str]
    cwd: Path | None
    kind: str          # "packaged" | "dev"

    def describe(self) -> str:
        return f"{self.kind}: {' '.join(self.argv)}"


class ShellNotFound(Exception):
    pass


def gui_settings(cfg: config.Config) -> dict:
    """[gui] of the user config and lawlean.toml (the workspace one wins)."""
    out: dict = {}
    for f in (config.user_config_file(), cfg.workspace / "lawlean.toml"):
        try:
            with f.open("rb") as fh:
                out.update(tomllib.load(fh).get("gui", {}))
        except (OSError, tomllib.TOMLDecodeError):
            pass
    return out


def desktop_checkouts(cfg: config.Config, explicit: str | None, settings: dict) -> list[Path]:
    """Directories that may hold the shell: a lawlean-desktop checkout itself, or ``desktop/`` of a former
    lawlean-viewer checkout."""
    wanted = (explicit or os.environ.get("LAWLEAN_DESKTOP") or settings.get("desktop")
              or os.environ.get("LAWLEAN_VIEWER") or settings.get("viewer"))
    if wanted:
        return [shell_dir(Path(wanted).expanduser().resolve())]
    repo = config.repo_root()
    places = [cfg.workspace / "lawlean-desktop", repo.parent / "lawlean-desktop",
              cfg.workspace / "lawlean-viewer", repo.parent / "lawlean-viewer"]
    return [shell_dir(p) for p in places]


def shell_dir(checkout: Path) -> Path:
    """The folder with ``renderer/``, ``dist/`` and ``node_modules/``: the checkout, or ``desktop/`` of an old one."""
    if (checkout / "shell" / "main.js").is_file() or not (checkout / "desktop" / "package.json").is_file():
        return checkout
    return checkout / "desktop"


def packaged_in(desktop: Path) -> list[Path]:
    dist = desktop / "dist"
    if sys.platform == "win32":
        return [dist / "win-unpacked" / EXE]
    if sys.platform == "darwin":
        return [p / "Lawlean.app" / "Contents" / "MacOS" / "Lawlean" for p in sorted(dist.glob("mac*"))]
    return [dist / "linux-unpacked" / "lawlean-gui", dist / "linux-unpacked" / "lawlean"]


def installed() -> list[Path]:
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA")
        return [Path(base) / "Programs" / "Lawlean" / EXE] if base else []
    if sys.platform == "darwin":
        return [Path("/Applications/Lawlean.app/Contents/MacOS/Lawlean"),
                Path.home() / "Applications" / "Lawlean.app" / "Contents" / "MacOS" / "Lawlean"]
    return []


def dev_electron(desktop: Path) -> Path:
    name = "electron.exe" if sys.platform == "win32" else "electron"
    return desktop / "node_modules" / "electron" / "dist" / name


def find_shell(cfg: config.Config, shell: str | None = None, desktop: str | None = None,
               viewer: str | None = None) -> Shell:
    settings = gui_settings(cfg)
    explicit = shell or os.environ.get("LAWLEAN_GUI_BIN") or settings.get("shell")
    if explicit:
        path = Path(explicit).expanduser()
        if not path.is_file():
            raise ShellNotFound(f"the configured shell {path} does not exist")
        return Shell([str(path.resolve())], None, "packaged")
    desktops = desktop_checkouts(cfg, desktop or viewer, settings)
    for path in [*(p for d in desktops for p in packaged_in(d)), *installed()]:
        if path.is_file():
            return Shell([str(path)], None, "packaged")
    for desktop in desktops:
        electron = dev_electron(desktop)
        if electron.is_file() and (desktop / "renderer" / "index.html").is_file():
            return Shell([str(electron), str(desktop)], desktop, "dev")
    tried = ", ".join(str(d) for d in desktops)
    raise ShellNotFound(
        "no desktop shell found. Either build the packaged app (in the lawlean-desktop checkout: "
        "npm ci, npm run build:ui, npm run package) or prepare the development build there "
        "(npm ci, npm run build:ui). Point lawlean-gui at it with --shell <executable>, --desktop <checkout>, "
        "LAWLEAN_GUI_BIN, LAWLEAN_DESKTOP, or [gui] shell/desktop in lawlean.toml. "
        f"Looked in: {tried}")


def launch(shell: Shell, cfg: config.Config, port: int) -> subprocess.Popen:
    """Start the shell detached from this console and job object, output to out/logs/gui.log."""
    log = cfg.out / "logs" / "gui.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "LAWLEAN_WORKSPACE": str(cfg.workspace), "LAWLEAN_OUT": str(cfg.out),
           "LAWLEAN_DATA": str(cfg.data)}
    env.pop("ELECTRON_RUN_AS_NODE", None)              # set by some editors; it would turn Electron into plain node
    with log.open("ab") as fh:
        kw = {"stdin": subprocess.DEVNULL, "stdout": fh, "stderr": subprocess.STDOUT, "env": env,
              "cwd": shell.cwd, "close_fds": True}
        if sys.platform != "win32":
            return subprocess.Popen(shell.argv, start_new_session=True, **kw)
        flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        try:
            return subprocess.Popen(shell.argv, creationflags=flags | subprocess.CREATE_BREAKAWAY_FROM_JOB, **kw)
        except OSError:                                              # the job forbids breakaway
            return subprocess.Popen(shell.argv, creationflags=flags, **kw)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="lawlean-gui", description="Open the lawlean desktop GUI on the local daemon.")
    ap.add_argument("--workspace", help="workspace folder (default: the usual lookup, see lawlean.toml)")
    ap.add_argument("--shell", help="executable of a packaged desktop app")
    ap.add_argument("--desktop", help="lawlean-desktop checkout holding the desktop app")
    ap.add_argument("--viewer", help="former layout: lawlean-viewer checkout holding the shell in desktop/")
    ap.add_argument("--check", action="store_true", help="only say which daemon and shell would be used")
    ap.add_argument("--wait", action="store_true", help="stay until the window is closed (the daemon keeps running)")
    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    cfg = config.load(Path(a.workspace) if a.workspace else None)
    try:
        shell = find_shell(cfg, a.shell, a.desktop, a.viewer)
    except ShellNotFound as e:
        print(f"lawlean-gui: {e}", file=sys.stderr)
        return 1
    if a.check:
        running = daemon_client.discover(cfg, "gui")
        print(f"workspace: {cfg.workspace}")
        print(f"daemon: {'running on port ' + str(running.port) if running else 'not running (would be started)'}")
        print(f"shell: {shell.describe()}")
        if running:
            running.close()
        return 0
    try:
        client = daemon_client.ensure(cfg, "gui")
    except daemon_client.DaemonError as e:
        print(f"lawlean-gui: {e}", file=sys.stderr)
        return 1
    port = client.port
    client.close()
    proc = launch(shell, cfg, port)
    print(f"daemon on 127.0.0.1:{port}; opening the window ({shell.kind} shell). Closing it leaves jobs running.")
    if a.wait:
        return proc.wait()
    return 0


if __name__ == "__main__":
    sys.exit(main())
