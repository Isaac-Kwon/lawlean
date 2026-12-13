# SPDX-License-Identifier: Apache-2.0
import sys
import time

import pytest

from lawlean.gui import launcher
from lawlean.platform import config


def make_viewer(root, packaged=False, dev=False, legacy=False):
    """A lawlean-desktop checkout (or, with legacy, the former lawlean-viewer/desktop layout)."""
    if legacy:
        desktop = root / "lawlean-viewer" / "desktop"
        desktop.mkdir(parents=True)
        (desktop / "package.json").write_text("{}")
    else:
        desktop = root / "lawlean-desktop"
        (desktop / "shell").mkdir(parents=True)
        (desktop / "shell" / "main.js").write_text("")
    if packaged:
        for p in launcher.packaged_in(desktop):
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("exe")
    if dev:
        electron = launcher.dev_electron(desktop)
        electron.parent.mkdir(parents=True)
        electron.write_text("electron")
        (desktop / "renderer").mkdir()
        (desktop / "renderer" / "index.html").write_text("<html>")
    return desktop


def test_nothing_found_says_what_to_do(ws):
    with pytest.raises(launcher.ShellNotFound) as e:
        launcher.find_shell(config.load())
    msg = str(e.value)
    assert "npm run package" in msg and "--shell" in msg and "LAWLEAN_DESKTOP" in msg


def test_dev_build_needs_the_built_ui(ws):
    desktop = make_viewer(ws, dev=True)
    (desktop / "renderer" / "index.html").unlink()
    with pytest.raises(launcher.ShellNotFound):
        launcher.find_shell(config.load())


def test_dev_build_is_used_and_packaged_wins(ws):
    desktop = make_viewer(ws, dev=True)
    shell = launcher.find_shell(config.load())
    assert shell.kind == "dev" and shell.argv[1] == str(desktop) and shell.cwd == desktop
    for p in launcher.packaged_in(desktop):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("exe")
    shell = launcher.find_shell(config.load())
    assert shell.kind == "packaged" and shell.argv[0] in map(str, launcher.packaged_in(desktop))


def test_explicit_settings(ws, tmp_path, monkeypatch):
    make_viewer(ws, packaged=True)
    exe = tmp_path / "mine.exe"
    exe.write_text("x")
    assert launcher.find_shell(config.load(), shell=str(exe)).argv == [str(exe.resolve())]
    monkeypatch.setenv("LAWLEAN_GUI_BIN", str(exe))
    assert launcher.find_shell(config.load()).argv == [str(exe.resolve())]
    monkeypatch.setenv("LAWLEAN_GUI_BIN", str(tmp_path / "gone.exe"))
    with pytest.raises(launcher.ShellNotFound, match="does not exist"):
        launcher.find_shell(config.load())
    monkeypatch.delenv("LAWLEAN_GUI_BIN")
    (ws / "lawlean.toml").write_text(f'[gui]\nshell = "{exe.as_posix()}"\n')
    assert launcher.find_shell(config.load()).argv == [str(exe.resolve())]


def test_desktop_option_replaces_the_default_places(ws, tmp_path):
    make_viewer(ws, packaged=True)
    other = tmp_path / "elsewhere"
    with pytest.raises(launcher.ShellNotFound):
        launcher.find_shell(config.load(), desktop=str(other))
    found = launcher.find_shell(config.load(), desktop=str(ws / "lawlean-desktop"))
    assert found.kind == "packaged"


def test_environment_and_toml_name_the_checkout(ws, tmp_path, monkeypatch):
    make_viewer(tmp_path / "elsewhere", dev=True)
    where = tmp_path / "elsewhere" / "lawlean-desktop"
    monkeypatch.setenv("LAWLEAN_DESKTOP", str(where))
    assert launcher.find_shell(config.load()).cwd == where
    monkeypatch.delenv("LAWLEAN_DESKTOP")
    (ws / "lawlean.toml").write_text(f'[gui]\ndesktop = "{where.as_posix()}"\n')
    assert launcher.find_shell(config.load()).cwd == where


def test_former_viewer_layout_is_still_found(ws):
    desktop = make_viewer(ws, dev=True, legacy=True)
    shell = launcher.find_shell(config.load())
    assert shell.kind == "dev" and shell.cwd == desktop
    assert launcher.find_shell(config.load(), viewer=str(ws / "lawlean-viewer")).cwd == desktop


def test_launch_detaches_and_logs(ws):
    cfg = config.load()
    shell = launcher.Shell([sys.executable, "-c", "import os;print('gui', os.environ['LAWLEAN_WORKSPACE'])"], None, "dev")
    proc = launcher.launch(shell, cfg, 1)
    assert proc.wait(timeout=30) == 0
    log = cfg.out / "logs" / "gui.log"
    deadline = time.time() + 5
    while "gui" not in log.read_text(encoding="utf-8") and time.time() < deadline:
        time.sleep(0.1)
    assert str(cfg.workspace) in log.read_text(encoding="utf-8")


def test_check_prints_and_starts_nothing(ws, capsys, monkeypatch):
    make_viewer(ws, packaged=True)
    monkeypatch.setattr(launcher.daemon_client, "ensure", lambda *a, **k: pytest.fail("must not start the daemon"))
    assert launcher.main(["--check"]) == 0
    out = capsys.readouterr().out
    assert "not running" in out and "shell: packaged" in out


def test_missing_shell_is_exit_1_without_starting_the_daemon(ws, capsys, monkeypatch):
    monkeypatch.setattr(launcher.daemon_client, "ensure", lambda *a, **k: pytest.fail("must not start the daemon"))
    assert launcher.main([]) == 1
    assert "no desktop shell found" in capsys.readouterr().err


def test_daemon_failure_is_exit_1(ws, capsys, monkeypatch):
    make_viewer(ws, packaged=True)

    def boom(*a, **k):
        raise launcher.daemon_client.DaemonError("the daemon did not start")

    monkeypatch.setattr(launcher.daemon_client, "ensure", boom)
    assert launcher.main([]) == 1
    assert "did not start" in capsys.readouterr().err


def test_main_uses_the_found_daemon_and_opens_the_shell(ws, capsys, monkeypatch):
    make_viewer(ws, packaged=True)

    class Fake:
        port = 4242

        def close(self):
            pass

    started = []
    monkeypatch.setattr(launcher.daemon_client, "ensure", lambda cfg, name: Fake())
    monkeypatch.setattr(launcher, "launch", lambda shell, cfg, port: started.append((shell.kind, port)))
    assert launcher.main([]) == 0
    assert started == [("packaged", 4242)]
    assert "4242" in capsys.readouterr().out
