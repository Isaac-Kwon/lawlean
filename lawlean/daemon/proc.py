# SPDX-License-Identifier: Apache-2.0
"""Start a worker whose whole process tree can be stopped (daemon-api.md §4).

Windows: each worker is put in its own job object with kill-on-close, so cancelling terminates every process of
the stage and nothing survives a daemon that dies. Elsewhere: a process group; the worker kills its own group
when its stdin closes (the daemon is gone).
"""
from __future__ import annotations

import os
import signal
import subprocess
import sys

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _k32.CreateJobObjectW.restype = wintypes.HANDLE
    _k32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
    _k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    _k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    _k32.TerminateJobObject.argtypes = [wintypes.HANDLE, wintypes.UINT]
    _k32.CloseHandle.argtypes = [wintypes.HANDLE]

    class _Basic(ctypes.Structure):
        _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                    ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                    ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                    ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]

    class _Extended(ctypes.Structure):
        _fields_ = [("Basic", _Basic), ("IoInfo", ctypes.c_uint64 * 6), ("ProcessMemoryLimit", ctypes.c_size_t),
                    ("JobMemoryLimit", ctypes.c_size_t), ("PeakProcessMemoryUsed", ctypes.c_size_t),
                    ("PeakJobMemoryUsed", ctypes.c_size_t)]

    KILL_ON_JOB_CLOSE = 0x2000
    EXTENDED_LIMIT_INFORMATION = 9


class Tree:
    """A started worker and everything it starts."""

    def __init__(self, argv: list[str], cwd, env: dict, log):
        kw = {"creationflags": subprocess.CREATE_NO_WINDOW} if sys.platform == "win32" else {"start_new_session": True}
        self.p = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=log,
                                  stderr=subprocess.STDOUT, **kw)
        self.job = None
        if sys.platform == "win32":
            self.job = _k32.CreateJobObjectW(None, None)
            info = _Extended()
            info.Basic.LimitFlags = KILL_ON_JOB_CLOSE
            ok = (self.job
                  and _k32.SetInformationJobObject(self.job, EXTENDED_LIMIT_INFORMATION, ctypes.byref(info),
                                                   ctypes.sizeof(info))
                  and _k32.AssignProcessToJobObject(self.job, int(self.p._handle)))
            if not ok:
                err = ctypes.get_last_error()
                self.p.kill()
                raise OSError(err, "cannot put the worker in a job object")
        # the worker waits for this line, so it starts no child before it is in the job
        self.p.stdin.write(b"go\n")
        self.p.stdin.flush()

    def poll(self) -> int | None:
        return self.p.poll()

    def kill(self) -> None:
        if sys.platform == "win32":
            if self.job:
                _k32.TerminateJobObject(self.job, 1)
        else:
            try:
                os.killpg(self.p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        self.p.wait(timeout=30)

    def close(self) -> None:
        if self.p.stdin:
            try:
                self.p.stdin.close()
            except OSError:
                pass
        if sys.platform == "win32" and self.job:
            _k32.CloseHandle(self.job)
            self.job = None
