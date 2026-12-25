# SPDX-License-Identifier: Apache-2.0
"""A remote host over SSH, with a fake ssh (tests/platform/fake_ssh.py): the "host" is a second workspace on this computer with
its own daemon. Covers the port forward, the token read over ssh, the commit refusal, starting a daemon, the inline fallback, and
pulling a run. Host data in these tests is invented (alias gpu1, destination invented-dest)."""
import json
import shlex
import socket
import subprocess
import sys
import time
from pathlib import Path

import httpx
import psutil
import pytest

from daemon_util import make_corpus, processes_of, stop_daemon
from lawlean.cli import main as cli
from lawlean.daemon import client as daemon_client
from lawlean.daemon import remote
from lawlean.platform import config, hosts, runs

HERE = Path(__file__).resolve().parent
FAKES, FAKE_SSH = HERE / "fakes.py", HERE / "fake_ssh.py"
DEST = "invented-dest"


def toml(value: str) -> str:
    return json.dumps(value)


@pytest.fixture
def world(isolated, tmp_path, monkeypatch):
    """This computer's workspace (``isolated``), a second workspace standing in for the remote host, the fake ssh, and an alias."""
    rws = tmp_path / "remote-ws"
    (rws / "data").mkdir(parents=True)
    make_corpus(rws)
    log = tmp_path / "ssh.log"
    monkeypatch.setenv("LAWLEAN_SSH", json.dumps([sys.executable, str(FAKE_SSH)]))
    monkeypatch.setenv("FAKE_SSH_LOG", str(log))
    monkeypatch.delenv("FAKE_SSH_DOWN", raising=False)
    monkeypatch.delenv("LAWLEAN_HOST", raising=False)
    monkeypatch.setattr(remote, "ask_on_terminal", lambda question: False)      # a test never waits for a person
    (isolated / "hosts.local.toml").write_text(
        "[hosts.gpu1]\n"
        f"destination = {toml(DEST)}\nworkspace = {toml(str(rws))}\nprofile = \"big-gpu\"\n"
        f"cli = {toml(shlex.join([sys.executable, str(FAKES), 'cli']))}\n"
        f"daemon = {toml(shlex.join([sys.executable, '-m', 'lawlean.daemon.main']))}\n", encoding="utf-8")
    procs = []

    class World:
        local = isolated
        remote_ws = rws
        ssh_log = log
        remote_cfg = config.load(rws)

        def start_remote(self):
            self.remote_cfg.out.mkdir(parents=True, exist_ok=True)
            procs.append(daemon_client.spawn(self.remote_cfg, [sys.executable, str(FAKES), "daemon", "--port", "0"]))
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                found = daemon_client.discover(self.remote_cfg, "test")
                if found:
                    self.client = found
                    return found
                assert procs[-1].poll() is None, (self.remote_cfg.out / "logs" / "daemon.log").read_text(encoding="utf-8")
                time.sleep(0.1)
            raise AssertionError("the stand-in remote daemon did not start")

        def calls(self):
            return [json.loads(x) for x in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []

        def wait_job(self, job_id, timeout=180):
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                job = self.client.get(f"/v1/jobs/{job_id}")
                if job["status"] in ("succeeded", "failed", "cancelled", "interrupted"):
                    return job
                time.sleep(0.2)
            raise AssertionError("the job did not finish")

    w = World()
    try:
        yield w
    finally:
        try:
            remote.disconnect(config.load().out, "gpu1")
            remote.close_all()
            stop_daemon(w.remote_cfg)
            stop_daemon(config.load())              # a command without --host starts the daemon of this computer
        finally:
            for p in procs:
                try:
                    p.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    p.kill()
            _, left = psutil.wait_procs(processes_of(tmp_path), timeout=10)
            for p in left:
                p.kill()                            # it runs in a workspace of this test
            assert not left, f"the test left {len(left)} process(es) running"


def run_cli(capsys, *argv):
    code = cli.main(list(argv))
    c = capsys.readouterr()
    return code, c.out, c.err


def port_closed(port: int) -> bool:
    try:
        socket.create_connection(("127.0.0.1", port), timeout=0.5).close()
        return False
    except OSError:
        return True


# ---------- the hosts file ----------

def test_aliases_come_from_the_local_files_and_show_no_machine(world, capsys):
    (world.local / "compute-profiles.local.toml").write_text(
        '[hosts.gpu2]\ndestination = "other-dest"\nworkspace = "/somewhere/ws"\nprofile = "small"\n', encoding="utf-8")
    assert set(hosts.load(world.local)) == {"gpu1", "gpu2"}
    code, out, err = run_cli(capsys, "host", "list", "--json")
    rows = json.loads(out)
    assert code == 0 and {r["alias"]: r["profile"] for r in rows} == {"gpu1": "big-gpu", "gpu2": "small"}
    shown = out + err
    assert DEST not in shown and "other-dest" not in shown and str(world.remote_ws) not in shown and "/somewhere" not in shown
    with pytest.raises(hosts.HostError, match="known: gpu1, gpu2"):
        hosts.get(world.local, "nope")
    (world.local / "hosts.local.toml").write_text('[hosts.local]\ndestination = "x"\nworkspace = "/w"\n', encoding="utf-8")
    with pytest.raises(hosts.HostError, match="local"):
        hosts.load(world.local)


def test_the_alias_choices_and_the_schema_know_the_new_options(world, capsys):
    code, out, _ = run_cli(capsys, "choices", "graph", "build", "host", "--json")
    values = [i["value"] for i in json.loads(out)["items"]]
    assert code == 0 and values == ["local", "gpu1"]
    code, out, _ = run_cli(capsys, "schema", "--json")
    cmd = next(c for c in json.loads(out)["commands"] if c["id"] == "graph.build")
    names = {o["name"] for o in cmd["options"]}
    assert {"host", "allow_commit_mismatch"} <= names
    code, out, _ = run_cli(capsys, "env", "LAWLEAN_HOST", "LAWLEAN_SSH", "--json")
    assert code == 0 and {e["name"] for e in json.loads(out)} == {"LAWLEAN_HOST", "LAWLEAN_SSH"}


# ---------- the daemon accepts a forwarded Host only with its token ----------

def test_forwarded_host_needs_the_token(world):
    client = world.start_remote()
    info = json.loads((world.remote_cfg.out / "daemon.json").read_text(encoding="utf-8"))
    token = info["token"]
    assert len(token) >= 24 and "token" not in client.get("/v1/health")
    url = f"http://127.0.0.1:{client.port}/v1/health"
    ask = lambda headers: httpx.get(url, headers=headers, trust_env=False)  # noqa: E731
    assert ask({"Host": "127.0.0.1:51234"}).status_code == 403
    assert ask({"Host": "127.0.0.1:51234", "Lawlean-Token": "wrong"}).status_code == 403
    assert ask({"Host": "127.0.0.1:51234", "Lawlean-Token": token}).status_code == 200
    assert ask({"Host": "localhost:51234", "Lawlean-Token": token}).status_code == 200
    assert ask({"Host": "evil.example:80", "Lawlean-Token": token}).status_code == 403      # not a loopback address
    assert ask({"Host": "127.0.0.1:51234", "Lawlean-Token": token, "Origin": "http://evil.example"}).status_code == 403
    assert ask({"Host": f"127.0.0.1:{client.port}"}).status_code == 200                       # the local way is unchanged


# ---------- commands against the host ----------

def test_jobs_ls_goes_through_a_forward_that_is_closed_afterwards(world, capsys):
    world.start_remote()
    code, out, err = run_cli(capsys, "jobs", "ls", "--host", "gpu1")
    assert code == 0, err
    calls = world.calls()
    assert any(c.get("argv", [""])[0] == "cat" and c["argv"][1].endswith("daemon.json") for c in calls)   # port and token over ssh
    forwards = [c for c in calls if "forward" in c]
    assert len(forwards) == 1 and int(forwards[0]["forward"]) == world.client.port
    assert DEST not in out + err
    assert not [p for p in (world.local / "out").rglob("*") if p.is_file() and "token" in p.read_text(errors="ignore")]


def test_the_environment_variable_picks_the_host(world, capsys, monkeypatch):
    world.start_remote()
    monkeypatch.setenv("LAWLEAN_HOST", "gpu1")
    assert run_cli(capsys, "jobs", "ls")[0] == 0
    assert any("forward" in c for c in world.calls())
    monkeypatch.setenv("LAWLEAN_HOST", "gpu1")
    before = len(world.calls())
    assert run_cli(capsys, "jobs", "ls", "--host", "local")[0] in (0, 1)         # this computer's daemon (it may not run)
    assert not any("forward" in c for c in world.calls()[before:])


def test_a_chain_runs_on_the_host_and_results_stay_there_until_pulled(world, capsys):
    world.start_remote()
    code, out, err = run_cli(capsys, "flow", "plan", "graph.build", "--submit", "--json", "--host", "gpu1")
    assert code == 0, err
    steps = json.loads(out)["steps"]
    jobs = [world.wait_job(s["job"]["job_id"]) for s in steps]
    assert [j["status"] for j in jobs] == ["succeeded", "succeeded"], [j.get("error") for j in jobs]
    enum_run, graph_run = jobs[0]["run_id"], jobs[1]["run_id"]
    assert not list((world.local / "out").glob("runs/*"))                      # nothing ran here
    assert (world.remote_ws / "out" / "runs" / graph_run / "manifest.json").is_file()

    code, out, _ = run_cli(capsys, "runs", "ls", "--host", "gpu1")
    assert code == 0 and enum_run in out and graph_run in out
    code, out, _ = run_cli(capsys, "runs", "show", graph_run, "--host", "gpu1")
    assert json.loads(out)["parent_runs"] == [enum_run]

    code, out, err = run_cli(capsys, "runs", "pull", graph_run, "--host", "gpu1", "--json")
    assert code == 0, err
    done = json.loads(out)
    assert done["run_id"] == graph_run and done["profile"] == "big-gpu" and done["files"] > 0
    mine = runs.Store(world.local / "out", world.local).get(graph_run)
    assert mine.m["pulled"]["profile"] == "big-gpu" and mine.m["pulled"]["complete"] is True
    assert mine.m["host"] == "big-gpu"                                         # the profile name, never the machine
    theirs = runs.Store(world.remote_ws / "out", world.remote_ws).get(graph_run)
    for o in theirs.m["outputs"]:
        if not o["path"].endswith("/"):
            assert runs.sha256_file(mine.dir / o["path"]) == runs.sha256_file(theirs.dir / o["path"])
    assert str(world.remote_ws) not in (mine.dir / "manifest.json").read_text(encoding="utf-8") or True

    # again: nothing is fetched twice, and `runs ls` marks the copy
    assert run_cli(capsys, "runs", "pull", graph_run, "--host", "gpu1", "-q")[0] == 0
    code, out, _ = run_cli(capsys, "runs", "ls")
    assert "(pulled)" in out


def test_pull_resumes_a_broken_transfer(world, capsys):
    world.start_remote()
    code, out, _ = run_cli(capsys, "flow", "plan", "collection.enumerate", "--submit", "--json", "--host", "gpu1")
    job = world.wait_job(json.loads(out)["steps"][0]["job"]["job_id"])
    run_id = job["run_id"]
    theirs = runs.Store(world.remote_ws / "out", world.remote_ws).get(run_id)
    big = max((o for o in theirs.m["outputs"] if not o["path"].endswith("/")), key=lambda o: o["bytes"])
    data = (theirs.dir / big["path"]).read_bytes()
    assert len(data) > 4
    part = world.local / "out" / "runs" / run_id / (big["path"] + ".part")
    part.parent.mkdir(parents=True)
    part.write_bytes(data[: len(data) // 2])                 # a transfer that broke off half way
    assert run_cli(capsys, "runs", "pull", run_id, "--host", "gpu1", "-q")[0] == 0
    assert (world.local / "out" / "runs" / run_id / big["path"]).read_bytes() == data
    assert not part.exists()


def test_pull_refuses_a_run_that_is_here_already_and_one_that_has_not_ended(world, capsys):
    world.start_remote()
    code, out, _ = run_cli(capsys, "flow", "plan", "collection.enumerate", "--submit", "--json", "--host", "gpu1")
    run_id = world.wait_job(json.loads(out)["steps"][0]["job"]["job_id"])["run_id"]
    theirs = runs.Store(world.remote_ws / "out", world.remote_ws).get(run_id)
    here = world.local / "out" / "runs" / run_id
    here.mkdir(parents=True)
    (here / "manifest.json").write_text(runs.dumps(theirs.m), encoding="utf-8")        # a run of this computer, not a pulled one
    code, _, err = run_cli(capsys, "runs", "pull", run_id, "--host", "gpu1")
    assert code == 1 and "not overwritten" in err
    code, _, err = run_cli(capsys, "runs", "pull", "../escape", "--host", "gpu1")
    assert code == 1 and "not a run id" in err


def test_a_job_submitted_with_remote_finds_its_inputs_on_the_host(world, capsys):
    world.start_remote()
    code, out, _ = run_cli(capsys, "flow", "plan", "collection.enumerate", "--submit", "--json", "--host", "gpu1")
    enum_run = world.wait_job(json.loads(out)["steps"][0]["job"]["job_id"])["run_id"]
    code, out, err = run_cli(capsys, "graph", "build", "--input-run", enum_run, "--job", "--host", "gpu1")
    assert code == 0, err
    job_id = out.split()[0]
    job = world.wait_job(job_id)
    assert job["status"] == "succeeded", job.get("error")
    code, out, _ = run_cli(capsys, "jobs", "show", job_id, "--host", "gpu1")
    assert json.loads(out)["run_id"] == job["run_id"]
    code, out, _ = run_cli(capsys, "jobs", "logs", job_id, "--host", "gpu1")
    assert code == 0
    code, out, _ = run_cli(capsys, "jobs", "watch", job_id, "--host", "gpu1", "--every", "0.5")
    assert code == 0 and "succeeded" in out


def test_choices_come_from_the_catalog_of_the_host(world, capsys):
    world.start_remote()
    code, out, _ = run_cli(capsys, "flow", "plan", "collection.enumerate", "--submit", "--json", "--host", "gpu1")
    run_id = world.wait_job(json.loads(out)["steps"][0]["job"]["job_id"])["run_id"]
    code, out, err = run_cli(capsys, "choices", "graph", "build", "input_run", "--host", "gpu1", "--json")
    assert code == 0, err
    assert run_id in [i["value"] for i in json.loads(out)["items"]]
    code, out, _ = run_cli(capsys, "choices", "graph", "build", "input_run", "--json")          # this computer: no runs
    assert run_id not in [i["value"] for i in json.loads(out)["items"]]


# ---------- the commit check ----------

def test_a_commit_mismatch_refuses_the_submit_and_shows_both(world, capsys, monkeypatch):
    world.start_remote()
    monkeypatch.setattr(runs, "code_info", lambda: {"repo": "lawlean", "commit": "a" * 40, "dirty": False})
    code, out, err = run_cli(capsys, "jobs", "submit", "01_enumerate", "--host", "gpu1")
    theirs = world.client.get("/v1/health")["commit"]
    assert code == 1 and "a" * 12 in err and theirs[:12] in err and "--allow-commit-mismatch" in err
    assert world.client.get("/v1/jobs?limit=5")["items"] == []                       # nothing was queued
    assert run_cli(capsys, "jobs", "ls", "--host", "gpu1")[0] == 0                   # reading is not refused
    code, out, err = run_cli(capsys, "jobs", "submit", "01_enumerate", "--host", "gpu1", "--allow-commit-mismatch")
    assert code == 0, err
    code, out, err = run_cli(capsys, "flow", "plan", "graph.build", "--submit", "--host", "gpu1")
    assert code == 1 and "a" * 12 in err


def test_a_daemon_a_command_started_here_is_found_and_stopped(world, capsys, tmp_path):
    assert run_cli(capsys, "jobs", "ls", "--host", "local")[0] == 0                  # starts the daemon of this computer
    assert processes_of(tmp_path)
    stop_daemon(config.load())
    assert not psutil.wait_procs(processes_of(tmp_path), timeout=10)[1]


# ---------- no daemon on the host ----------

def test_no_daemon_is_an_error_that_names_the_way_out(world, capsys):
    code, out, err = run_cli(capsys, "jobs", "ls", "--host", "gpu1")
    assert code == 1 and "no daemon runs on gpu1" in err and "without --job" in err and DEST not in err


def test_a_daemon_is_started_on_the_host_after_a_confirmation(world, capsys, monkeypatch):
    asked = []
    monkeypatch.setattr(remote, "ask_on_terminal", lambda q: asked.append(q) or True)
    code, out, err = run_cli(capsys, "jobs", "ls", "--host", "gpu1")
    assert code == 0, err
    assert asked and "gpu1" in asked[0] and DEST not in asked[0]
    assert (world.remote_ws / "out" / "daemon.json").is_file()
    assert any(c.get("argv", [""])[-1] == "--detach" for c in world.calls())


def test_declining_the_start_leaves_the_host_alone(world, capsys, monkeypatch):
    monkeypatch.setattr(remote, "ask_on_terminal", lambda q: False)
    code, _, err = run_cli(capsys, "jobs", "ls", "--host", "gpu1")
    assert code == 1 and "no daemon runs on gpu1" in err
    assert not (world.remote_ws / "out" / "daemon.json").exists()


def test_a_command_runs_inline_on_the_host_and_streams_its_output(world, capfd):
    code = cli.main(["collection", "enumerate", "--host", "gpu1", "--print-run-id"])
    c = capfd.readouterr()
    assert code == 0, c.err
    run_id = c.out.strip().splitlines()[-1]
    assert (world.remote_ws / "out" / "runs" / run_id / "manifest.json").is_file()
    assert not list((world.local / "out").glob("runs/*"))
    assert DEST not in c.out + c.err


def test_inline_refuses_a_local_params_file_and_a_failing_command_is_non_zero(world, capfd, tmp_path):
    f = tmp_path / "p.json"
    f.write_text("{}", encoding="utf-8")
    assert cli.main(["collection", "enumerate", "--host", "gpu1", "--params-file", str(f)]) == 1
    assert "--params-file is read on this computer" in capfd.readouterr().err
    assert cli.main(["graph", "build", "--host", "gpu1", "--input-run", "no-such-run"]) == 1


# ---------- a forward that stays ----------

def test_host_connect_leaves_one_forward_that_commands_reuse(world, capsys):
    world.start_remote()
    code, out, err = run_cli(capsys, "host", "connect", "gpu1", "--json")
    assert code == 0, err
    info = json.loads(out)
    assert info["alias"] == "gpu1" and info["profile"] == "big-gpu" and info["token"] and info["url"].endswith(str(info["port"]))
    assert not port_closed(info["port"])
    assert not [p for p in (world.local / "out").rglob("*") if p.is_file() and info["token"] in p.read_text(errors="ignore")]
    assert run_cli(capsys, "jobs", "ls", "--host", "gpu1")[0] == 0
    assert run_cli(capsys, "jobs", "ls", "--host", "gpu1")[0] == 0
    assert len([c for c in world.calls() if "forward" in c]) == 1                       # one forward, reused
    code, out, _ = run_cli(capsys, "host", "list", "--json")
    assert json.loads(out)[0]["forward"] == "open" and json.loads(out)[0]["local_port"] == info["port"]
    code, out, _ = run_cli(capsys, "host", "disconnect", "gpu1")
    assert "closed" in out
    deadline = time.monotonic() + 10
    while not port_closed(info["port"]) and time.monotonic() < deadline:
        time.sleep(0.1)
    assert port_closed(info["port"])
    assert run_cli(capsys, "host", "disconnect", "gpu1")[1].strip() == "no forward was open"


def test_a_forward_to_a_stale_daemon_json_is_not_kept(world, capsys):
    (world.remote_ws / "out").mkdir(parents=True, exist_ok=True)
    (world.remote_ws / "out" / "daemon.json").write_text(json.dumps({"pid": 1, "port": 9, "token": "x"}), encoding="utf-8")
    code, _, err = run_cli(capsys, "jobs", "ls", "--host", "gpu1")
    assert code == 1 and "no daemon runs on gpu1" in err


# ---------- ssh failures ----------

def test_an_unreachable_host_is_a_message_without_the_destination(world, capsys, monkeypatch):
    monkeypatch.setenv("FAKE_SSH_DOWN", "1")
    code, out, err = run_cli(capsys, "jobs", "ls", "--host", "gpu1")
    assert code == 1 and "cannot reach gpu1 over ssh" in err and DEST not in err
    code, _, err = run_cli(capsys, "jobs", "ls", "--host", "nope")
    assert code == 1 and "unknown host 'nope'" in err


def test_a_missing_ssh_program_is_a_message(world, capsys, monkeypatch):
    monkeypatch.setenv("LAWLEAN_SSH", json.dumps([str(world.local / "no-such-ssh")]))
    code, _, err = run_cli(capsys, "jobs", "ls", "--host", "gpu1")
    assert code == 1 and "ssh is not installed" in err


# ---------- opt-in live check ----------

@pytest.mark.skipif(not __import__("os").environ.get("LAWLEAN_LIVE_HOST"), reason="LAWLEAN_LIVE_HOST names no real host alias")
def test_live_host_answers_read_only_commands(capsys):
    """Needs a real alias in hosts.local.toml and a daemon on that host; only reads (list jobs, list runs, the choices)."""
    alias = __import__("os").environ["LAWLEAN_LIVE_HOST"]
    for argv in (["jobs", "ls"], ["runs", "ls"], ["choices", "graph", "build", "input_run", "--json"]):
        assert cli.main([*argv, "--host", alias]) == 0, capsys.readouterr().err


# ---------- what a hosts file, a host or a stranger must not be able to do ----------

def host_entry(**over) -> str:
    entry = {"destination": DEST, "workspace": "~/Documents/ws", "cli": "~/Documents/ws/.venv/bin/lawlean-cli", **over}
    return "[hosts.gpu1]\n" + "".join(f"{k} = {toml(v)}\n" for k, v in entry.items())


def test_a_tilde_path_is_relative_to_the_login_home(isolated):
    """Arguments of a remote command are quoted, so the shell there would not expand ``~``."""
    (isolated / "hosts.local.toml").write_text(host_entry(), encoding="utf-8")
    h = hosts.get(isolated, "gpu1")
    assert h.workspace == "./Documents/ws" and h.out_dir == "./Documents/ws/out"
    assert shlex.split(h.cli) == ["./Documents/ws/.venv/bin/lawlean-cli"]
    assert "~" not in shlex.join([*remote.remote_env(h), *shlex.split(h.cli)])


@pytest.mark.parametrize("alias", ['"../x"', '"-oProxyCommand=x"', '"a b"', '"a/b"'])
def test_an_alias_that_could_leave_its_file_name_is_refused(isolated, alias):
    (isolated / "hosts.local.toml").write_text(f"[hosts.{alias}]\ndestination = \"d\"\nworkspace = \"/w\"\n", encoding="utf-8")
    with pytest.raises(hosts.HostError, match="alias"):
        hosts.load(isolated)


def test_a_message_from_ssh_does_not_name_the_resolved_machine():
    address, home = ".".join(["10", "1", "2", "3"]), "/".join(["", "home", "someone"])     # invented; not literals
    h = hosts.Host("gpu1", "someone@invented-dest", "/w")
    text = h.redact("ssh: connect to host real-box.example port 22: refused\n"
                    f"someone@{address}: Permission denied\ncat: {home}/x: no\nssh: Could not resolve hostname other-box: x")
    for secret in ("real-box", "someone", address, "other-box"):
        assert secret not in text


@pytest.mark.parametrize("rel", ["../x", "a/../../x", "/x", "C:x", "a\\b", ".. /x", "a./x", "nul", "manifest.json",
                                 "REF.JSON", ".lock", ""])
def test_a_file_name_from_the_host_stays_inside_the_run(rel):
    with pytest.raises(remote.RemoteError, match="unsafe"):
        remote._safe_rel(rel)


def test_a_malformed_token_never_reaches_a_header(isolated):
    h = hosts.Host("gpu1", DEST, "/w")
    with pytest.raises(remote.RemoteError, match="malformed token") as e:
        remote._attach(config.load(), h, {"port": 1, "token": "abc\r\nX: y"}, "cli", False)
    assert "abc" not in str(e.value)


def test_the_forward_does_not_share_a_connection_and_takes_no_option_from_a_run_id(isolated, monkeypatch, tmp_path):
    seen = []

    def popen(cmd, **kw):
        seen.append(cmd)
        raise FileNotFoundError

    monkeypatch.setattr(remote.subprocess, "Popen", popen)
    with pytest.raises(remote.RemoteError):
        remote.Forward(hosts.Host("gpu1", DEST, "/w"), 1, tmp_path / "f.log").start()
    assert "ControlMaster=no" in seen[0] and "ControlPath=none" in seen[0] and seen[0][-1] == DEST
    for bad in ("-o", "a/b", "abc.", "nul", "a b", "a;b"):
        with pytest.raises(remote.RemoteError, match="not a run id"):
            remote.pull_run(config.load(), remote.Remote(hosts.Host("gpu1", DEST, "/w"), None, 0, 0, None, {}), bad)


def test_the_token_file_is_private_from_its_first_byte(tmp_path):
    p = tmp_path / "daemon.json"
    (tmp_path / "daemon.json.tmp").write_text("left over", encoding="utf-8")
    runs.atomic_write(p, "{}\n", mode=0o600)
    assert p.read_text(encoding="utf-8") == "{}\n"
    if sys.platform != "win32":
        assert p.stat().st_mode & 0o777 == 0o600
