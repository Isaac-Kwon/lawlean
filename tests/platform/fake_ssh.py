# SPDX-License-Identifier: Apache-2.0
"""A stand-in for ``ssh`` in the tests (LAWLEAN_SSH names it): no network, no remote machine. The "remote" is a second workspace on
this computer.

  fake_ssh.py [-o X] [-N] [-T] [-L 127.0.0.1:LOCAL:127.0.0.1:REMOTE] DEST [COMMAND ...]

* with -L: listens on LOCAL and relays every connection to REMOTE on this computer, until it is killed (the port forward);
* otherwise: runs COMMAND here (``env NAME=VALUE ... program args``, with ``cat`` built in), streaming its output; the exit code is
  the command's.
FAKE_SSH_DOWN=1 makes every call fail like an unreachable host (exit 255, a message that names the destination);
FAKE_SSH_LOG=path appends one JSON line per call (what was asked, without a destination).
"""
import json
import os
import shlex
import socket
import subprocess
import sys
import threading


def log(entry: dict) -> None:
    path = os.environ.get("FAKE_SSH_LOG")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")


def relay(a: socket.socket, b: socket.socket) -> None:
    try:
        while True:
            data = a.recv(65536)
            if not data:
                break
            b.sendall(data)
    except OSError:
        pass
    finally:
        for s in (a, b):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def forward(spec: str) -> None:
    _, local, _, remote = spec.split(":")
    server = socket.socket()
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", int(local)))
    server.listen(16)
    while True:
        client, _ = server.accept()
        try:
            upstream = socket.create_connection(("127.0.0.1", int(remote)), timeout=5)
        except OSError:
            client.close()
            continue
        threading.Thread(target=relay, args=(client, upstream), daemon=True).start()
        threading.Thread(target=relay, args=(upstream, client), daemon=True).start()


def main() -> int:
    args, i, spec, dest, rest = sys.argv[1:], 0, None, None, []
    while i < len(args):
        a = args[i]
        if a in ("-o", "-p", "-i", "-F", "-J", "-S", "-l"):
            i += 2
        elif a == "-L":
            spec, i = args[i + 1], i + 2
        elif a.startswith("-"):
            i += 1
        else:
            dest, rest = a, args[i + 1:]
            break
    if os.environ.get("FAKE_SSH_DOWN"):
        sys.stderr.write(f"ssh: connect to host {dest} port 22: Connection refused\n")
        return 255
    if spec:
        log({"forward": spec.split(":")[3]})
        forward(spec)
        return 0
    argv = shlex.split(" ".join(rest))
    log({"argv": [x for x in argv if not x.startswith("LAWLEAN_")]})
    env = dict(os.environ)
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    env["PYTHONPATH"] = root + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["PYTHONUTF8"] = "1"
    if argv[:1] == ["env"]:
        argv = argv[1:]
        while argv and "=" in argv[0] and not argv[0].startswith("-"):
            k, _, v = argv.pop(0).partition("=")
            env[k] = v
    if argv[:1] == ["cat"]:
        try:
            with open(argv[1], "rb") as fh:
                sys.stdout.buffer.write(fh.read())
            return 0
        except OSError as e:
            sys.stderr.write(f"cat: {argv[1]}: {e.strerror}\n")
            return 1
    return subprocess.call(argv, env=env)


if __name__ == "__main__":
    sys.exit(main())
