# SPDX-License-Identifier: Apache-2.0
"""The hosts of the TUI: one ``Session`` per host alias, its background thread, and the host picker.

The transport is lawlean/daemon/remote.py (RH1); nothing here talks ssh itself. Calls to this computer's daemon run where
they are made. Calls to a remote host, and every connection, run on the session's own thread and come back to the app as a
message, so that the screen never waits for ssh or for the network. The threads are daemon threads: quitting does not wait
for a host that does not answer.

A session keeps what was last read from its host (jobs, runs, presets) and the place the user was at, so that switching
hosts shows each one as it was left.
"""
from __future__ import annotations

import queue
import threading
import time

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.message import Message
from textual.screen import ModalScreen
from textual.widgets import Label, OptionList
from textual.widgets.option_list import Option

from lawlean.daemon import client as daemon_client
from lawlean.daemon import remote
from lawlean.platform import config, hosts, runs

LOCAL = hosts.LOCAL
TIMEOUT = 15.0                     # seconds a request to a remote daemon may take
RETRY = (1.0, 2.0, 5.0, 10.0, 30.0)  # seconds before the next try of a lost connection

TEXT = {
    "title": ("Host", "호스트"),
    "hint": ("enter: switch to the host (again: reconnect)   esc: back", "enter: 그 호스트로 전환 (다시 누르면 재연결)   esc: 돌아가기"),
    "local": ("this computer", "이 컴퓨터"),
    "remote": ("remote host", "원격 호스트"),
    "bar": ("host: {host}  [h: switch]", "호스트: {host}  [h: 전환]"),
    "off": ("not connected", "연결 안 함"),
    "connecting": ("connecting...", "연결 중..."),
    "connected": ("connected", "연결됨"),
    "lost": ("connection lost, retrying; jobs keep running there", "연결 끊김, 다시 시도 중. 작업은 호스트에서 계속 실행"),
    "no_daemon": ("no daemon runs there", "호스트에 데몬 없음"),
    "failed": ("cannot connect, retrying", "연결 실패, 다시 시도 중"),
    "latency": ("{ms} ms", "{ms} ms"),
    "mismatch": ("code differs: here {here}, there {there}", "코드 버전 다름: 이 컴퓨터 {here}, 호스트 {there}"),
    "not_connected": ("{host}: not connected", "{host}: 연결되어 있지 않음"),
    "start": ("No daemon is running on {host}. Start one there?", "{host} 에 실행 중인 데몬이 없습니다. 시작할까요?"),
    "submit_anyway": ("The code differs: this checkout is at {here}, {host} is at {there}.\nSubmit anyway?",
                      "코드 버전이 다릅니다. 이 컴퓨터는 {here}, {host} 은(는) {there} 입니다.\n그래도 제출할까요?"),
    "no_hosts": ("No remote hosts yet: add [hosts.NAME] to hosts.local.toml of the workspace.",
                 "원격 호스트가 없습니다. workspace 의 hosts.local.toml 에 [hosts.NAME] 을 추가하세요."),
    "stop_remote": ("Stop the daemon on {host}? Its running jobs become interrupted.",
                    "{host} 의 데몬을 종료할까요? 실행 중인 작업은 interrupted 가 됩니다."),
    "stopped_remote": ("daemon on {host} stopped", "{host} 의 데몬을 종료함"),
    "unknown_plan": ("No answer: it is not known whether the plan was queued. Pressing s again is safe, "
                     "it is not queued twice.\n{why}",
                     "응답이 없어 계획이 대기열에 들어갔는지 알 수 없습니다. s 를 다시 눌러도 두 번 들어가지 않으니 안전합니다.\n{why}"),
    "unknown_job": ("No answer: it is not known whether the job was queued. Submitting the same form again is safe, "
                    "it is not queued twice.\n{why}",
                    "응답이 없어 작업이 대기열에 들어갔는지 알 수 없습니다. 같은 양식을 다시 제출해도 두 번 들어가지 않으니 안전합니다.\n{why}"),
    "unknown_chain": ("No answer: it is not known whether step {step} was queued. Starting {name} again is safe, "
                      "it goes on from that step and does not queue it twice.\n{why}",
                      "응답이 없어 {step} 단계가 대기열에 들어갔는지 알 수 없습니다. {name} 을(를) 다시 실행하면 "
                      "그 단계부터 이어지며 두 번 들어가지 않으니 안전합니다.\n{why}"),
}


def t(key: str, lang: str = "en", **values) -> str:
    return TEXT[key][1 if lang == "ko" else 0].format(**values)


class Done(Message):
    """The outcome of a call made on a session's thread, delivered on the UI thread."""

    def __init__(self, fn):
        super().__init__()
        self.fn = fn


class Session:
    """What the TUI knows about one host."""

    def __init__(self, alias: str, client=None):
        self.alias = alias
        self.client = client
        self.remote: remote.Remote | None = None
        self.state = "connected" if client is not None else "off"
        self.problem = ""
        self.latency: int | None = None
        self.mismatch: tuple[str, str] | None = None      # (commit here, commit there)
        self.tries, self.retry_at = 0, 0.0
        self.pending: set[str] = set()                     # polls queued and not answered
        self.jobs: dict[str, dict] = {}
        self.runs: dict[str, tuple] = {}
        self.stages: dict[str, dict] = {}
        self.presets: dict[str, dict] = {}
        self.logs: dict[str, list[str]] = {}
        self.chain: dict | None = None                     # a pipeline running step by step
        self.tab = "jobs-tab"
        self.cursors: dict[str, str | None] = {}           # table id -> row to put the cursor back on
        self.screens: list = []                            # functions that open the screens that were open
        self._queue: queue.Queue | None = None
        self._thread: threading.Thread | None = None

    @property
    def local(self) -> bool:
        return self.alias == LOCAL

    @property
    def inline(self) -> bool:
        """Calls run where they are made: this computer's daemon, once it is there."""
        return self.local and self.client is not None

    def submit(self, work) -> None:
        if self._thread is None:
            self._queue = queue.Queue()
            self._thread = threading.Thread(target=self._loop, args=(self._queue,), daemon=True, name=f"host-{self.alias}")
            self._thread.start()
        self._queue.put(work)

    @staticmethod
    def _loop(q: queue.Queue) -> None:
        while (work := q.get()) is not None:
            work()

    def stop(self) -> None:
        if self._queue is not None:
            self._queue.put(None)

    def join(self, timeout: float) -> None:
        if self._thread is not None:
            self._thread.join(timeout)

    def lost(self, problem: str) -> None:
        self.state, self.problem, self.latency = "lost", problem, None
        self.plan_retry()

    def plan_retry(self) -> None:
        self.retry_at = time.monotonic() + RETRY[min(self.tries, len(RETRY) - 1)]
        self.tries += 1

    def open(self, cfg: config.Config, start: bool) -> dict:
        """Connect (blocking: call it on the session's thread). -> what ``apply`` takes."""
        if self.local:
            return {"client": daemon_client.ensure(cfg, "tui")}
        if self.remote is not None:
            self.remote.close()
            self.remote = None
        r = remote.connect(cfg, self.alias, "tui", start=(lambda question: True) if start else None)
        r.client.http.timeout = TIMEOUT
        mismatch = None
        try:
            remote.check_commit(r.host, r.health, False)
        except remote.RemoteError:
            try:
                here = runs.code_info()["commit"]
            except runs.RunError:
                here = "unknown"
            mismatch = (here[:12], str(r.health.get("commit") or "unknown")[:12])
        return {"client": r.client, "remote": r, "mismatch": mismatch}

    def apply(self, got: dict) -> None:
        self.client, self.remote, self.mismatch = got["client"], got.get("remote"), got.get("mismatch")
        self.state, self.problem, self.tries = "connected", "", 0

    def describe(self, lang: str) -> str:
        """Connection state, latency and commit mismatch in one line."""
        parts = [t(self.state, lang)]
        if self.state == "connected" and self.latency is not None:
            parts.append(t("latency", lang, ms=self.latency))
        if self.mismatch:
            parts.append(t("mismatch", lang, here=self.mismatch[0], there=self.mismatch[1]))
        if self.state in ("lost", "failed") and self.problem:
            parts.append(self.problem)
        return "  |  ".join(parts)


class HostPicker(ModalScreen[str | None]):
    """This computer and the aliases of the hosts file, with what is known about each."""
    BINDINGS = [Binding("escape", "cancel", "Back")]

    def __init__(self, rows, current: str, lang: str, problem: str = ""):
        """``rows()`` -> [(alias, profile, description)]: asked again while the picker is open."""
        super().__init__()
        self.rows, self.current, self.lang, self.problem = rows, current, lang, problem

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog"):
            yield Label(t("title", self.lang), classes="form-title", markup=False)
            yield OptionList(id="host-list")
            if self.problem:
                yield Label(self.problem, id="host-problem", markup=False)
            yield Label(t("hint", self.lang), markup=False)

    def on_mount(self) -> None:
        self.redraw()
        lst = self.query_one("#host-list", OptionList)
        lst.highlighted = next((i for i, (alias, _, _) in enumerate(self.rows()) if alias == self.current), 0)
        lst.focus()

    def redraw(self) -> None:
        if not self.query("#host-list"):
            return
        lst = self.query_one("#host-list", OptionList)
        at = lst.highlighted
        lst.clear_options()
        for alias, profile, said in self.rows():
            mark = "*" if alias == self.current else " "
            lst.add_option(Option(f"{mark} {alias}  ({profile})\n      {said}", id=alias))
        lst.highlighted = at

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.dismiss(event.option.id)

    def action_cancel(self) -> None:
        self.dismiss(None)
