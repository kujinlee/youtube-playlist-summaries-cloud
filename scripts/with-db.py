#!/usr/bin/env python3
"""Run ONE command with the local Supabase stack up, then stop the stack if nobody else needs it.

    python3 scripts/with-db.py -- npm run test:integration
    python3 scripts/with-db.py --stop-if-idle      # stop a stack this wrapper started, if no user is alive
    python3 scripts/with-db.py --self-test

WHY (owner, 2026-12-17): the local stack sat up for 7 days because nothing ever stopped it, and Docker's VM
held ~11.5 GB of a 16 GB Mac while the containers used ~1.5 GB. Docker Desktop's Resource Saver stops the VM
once NO container runs, so the stack being down is what frees the memory. This wrapper makes "down" the
default: it starts Docker and the stack only for the command that needs them.

RULES
- Docker down -> `open -a Docker`, then wait for `docker info` (bound: WITH_DB_DOCKER_WAIT, default 180 s).
  Docker never answering is CANNOT RUN (rc 2), and the command is NOT run.
- The stack is started only if `supabase status` fails, and a STARTED marker records that THIS wrapper did it.
  ⛔ A stack someone started by hand is never stopped here — no marker, no stop.
- Users are counted by pid files under one lock. On exit the wrapper drops its own pid, prunes pids that are
  no longer alive, and stops the stack (`supabase stop`, data kept) only when none is left AND the marker exists.
- The command's own exit code is returned.

BOUND: a wrapper killed by SIGKILL never reaches its exit step, so the stack stays up until the next wrapper
exit or `--stop-if-idle` (its pid file is pruned then, being dead). This wrapper does not quit Docker itself;
Resource Saver does that once no container runs.
"""
from __future__ import annotations

import fcntl
import hashlib
import os
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _cmd(var: str, default: str) -> list[str]:
    return shlex.split(os.environ.get(var, default))


def state_dir(repo: Path) -> Path:
    tag = hashlib.sha256(str(repo).encode()).hexdigest()[:12]
    base = Path(os.environ.get("WITH_DB_STATE", Path(tempfile.gettempdir()) / f"with-db-{tag}"))
    (base / "users").mkdir(parents=True, exist_ok=True)
    return base


class Lock:
    def __init__(self, base: Path):
        self.f = open(base / "lock", "a+")

    def __enter__(self):
        fcntl.flock(self.f, fcntl.LOCK_EX)
        return self

    def __exit__(self, *a):
        fcntl.flock(self.f, fcntl.LOCK_UN)
        self.f.close()


def _ok(argv: list[str], cwd: Path) -> bool:
    try:
        return subprocess.run(argv, cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=60).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def live_users(base: Path) -> list[int]:
    out = []
    for p in (base / "users").iterdir():
        try:
            pid = int(p.name)
        except ValueError:
            continue
        if _alive(pid):
            out.append(pid)
        else:
            p.unlink(missing_ok=True)
    return out


def ensure_up(repo: Path, base: Path, log) -> int:
    docker_info = _cmd("WITH_DB_DOCKER_INFO", "docker info")
    if not _ok(docker_info, repo):
        log("with-db: Docker is not running — starting it")
        subprocess.run(_cmd("WITH_DB_DOCKER_OPEN", "open -a Docker"), cwd=repo)
        deadline = time.monotonic() + float(os.environ.get("WITH_DB_DOCKER_WAIT", "180"))
        while not _ok(docker_info, repo):
            if time.monotonic() > deadline:
                log("with-db: CANNOT RUN — Docker did not answer `docker info` in time. The command was NOT run.")
                return 2
            time.sleep(float(os.environ.get("WITH_DB_POLL", "3")))
    supa = _cmd("WITH_DB_SUPABASE", "npx supabase")
    if not _ok(supa + ["status"], repo):
        log("with-db: starting the local Supabase stack")
        if subprocess.run(supa + ["start"], cwd=repo).returncode != 0:
            log("with-db: CANNOT RUN — `supabase start` failed. The command was NOT run.")
            return 2
        (base / "STARTED").write_text(str(os.getpid()))
    return 0


def release(repo: Path, base: Path, pid: int, log) -> None:
    with Lock(base):
        (base / "users" / str(pid)).unlink(missing_ok=True)
        if live_users(base):
            log("with-db: another user still needs the stack — leaving it up")
            return
        if not (base / "STARTED").exists():
            return  # started by hand (or already stopped): not ours to stop
        log("with-db: last user done — stopping the stack (data kept)")
        if subprocess.run(_cmd("WITH_DB_SUPABASE", "npx supabase") + ["stop"], cwd=repo).returncode == 0:
            (base / "STARTED").unlink(missing_ok=True)


def run(argv: list[str], repo: Path = REPO, log=lambda m: print(m, file=sys.stderr)) -> int:
    base = state_dir(repo)
    pid = os.getpid()
    with Lock(base):
        (base / "users" / str(pid)).write_text("")
        rc = ensure_up(repo, base, log)
    try:
        if rc != 0:
            return rc
        return subprocess.run(argv, cwd=os.getcwd()).returncode
    finally:
        release(repo, base, pid, log)


def stop_if_idle(repo: Path = REPO, log=lambda m: print(m, file=sys.stderr)) -> int:
    base = state_dir(repo)
    release(repo, base, -1, log)
    return 0


# --------------------------------------------------------------------------------------------- self-test
def self_test() -> int:
    passed = failed = 0
    root = Path(tempfile.mkdtemp(prefix="with-db-st-"))

    def world(docker_up: bool, stack_up: bool, docker_never: bool = False):
        d = Path(tempfile.mkdtemp(dir=root))
        calls = d / "calls"
        calls.write_text("")
        (d / "docker").write_text("up" if docker_up else "down")
        (d / "stack").write_text("up" if stack_up else "down")
        fake = d / "fake.sh"
        fake.write_text(f"""#!/bin/bash
D={shlex.quote(str(d))}
echo "$*" >> "$D/calls"
case "$1" in
  info) [ "$(cat $D/docker)" = up ];;
  open) {'true' if docker_never else 'printf up > "$D/docker"'};;
  status) [ "$(cat $D/stack)" = up ];;
  start) printf up > "$D/stack";;
  stop) printf down > "$D/stack";;
esac
""")
        fake.chmod(0o755)
        env = {"WITH_DB_DOCKER_INFO": f"{fake} info", "WITH_DB_DOCKER_OPEN": f"{fake} open",
               "WITH_DB_SUPABASE": str(fake), "WITH_DB_STATE": str(d / "state"),
               "WITH_DB_DOCKER_WAIT": "0.3", "WITH_DB_POLL": "0.05"}
        return d, env

    def go(env, argv):
        old = {k: os.environ.get(k) for k in env}
        os.environ.update(env)
        try:
            msgs: list[str] = []
            rc = run(argv, repo=root, log=msgs.append)
            return rc, msgs
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    def case(name, cond):
        nonlocal passed, failed
        if cond:
            passed += 1
            print(f"  ok     {name}")
        else:
            failed += 1
            print(f"  [FAIL] {name}")

    # 1. everything down: Docker opened, stack started, command run, stack stopped afterwards
    d, env = world(False, False)
    rc, _ = go(env, ["true"])
    calls = (d / "calls").read_text().split("\n")
    case("docker down -> opened, stack started, command run, stack stopped", rc == 0 and "open" in calls
         and "start" in calls and "stop" in calls and (d / "stack").read_text() == "down")

    # 2. the command's own exit code comes back, and the stack is still stopped after a failure
    d, env = world(True, False)
    rc, _ = go(env, ["false"])
    case("a failing command's rc is returned and the stack still stops", rc == 1
         and (d / "stack").read_text() == "down")

    # 3. a stack started by hand is never stopped
    d, env = world(True, True)
    rc, _ = go(env, ["true"])
    calls = (d / "calls").read_text().split("\n")
    case("a hand-started stack is used and NOT stopped", rc == 0 and "start" not in calls
         and "stop" not in calls and (d / "stack").read_text() == "up")

    # 4. another live user keeps the stack up
    d, env = world(True, False)
    other = subprocess.Popen(["sleep", "30"])
    try:
        st = Path(env["WITH_DB_STATE"]) / "users"
        st.mkdir(parents=True, exist_ok=True)
        (st / str(other.pid)).write_text("")
        rc, msgs = go(env, ["true"])
        case("a second live user keeps the stack up", rc == 0 and (d / "stack").read_text() == "up"
             and any("another user" in m for m in msgs))
        other.kill()
        other.wait()
        os.environ.update(env)
        stop_if_idle(repo=root, log=lambda m: None)
        case("…and --stop-if-idle stops it once that user is gone", (d / "stack").read_text() == "down")
    finally:
        for k in env:
            os.environ.pop(k, None)
        if other.poll() is None:
            other.kill()

    # 5. a dead user's pid file does not hold the stack up
    d, env = world(True, False)
    dead = subprocess.Popen(["true"])
    dead.wait()
    st = Path(env["WITH_DB_STATE"]) / "users"
    st.mkdir(parents=True, exist_ok=True)
    (st / str(dead.pid)).write_text("")
    rc, _ = go(env, ["true"])
    case("a dead user's pid file is pruned and the stack stops", rc == 0 and (d / "stack").read_text() == "down")

    # 6. Docker never answering is CANNOT RUN, and the command is not run
    d, env = world(False, False, docker_never=True)
    marker = d / "ran"
    rc, msgs = go(env, ["touch", str(marker)])
    case("docker never up -> rc 2, CANNOT RUN, command NOT run", rc == 2 and not marker.exists()
         and any("CANNOT RUN" in m for m in msgs))

    print(f"{passed}/{passed + failed} self-test cases passed")
    return 0 if failed == 0 else 1


def main(argv: list[str]) -> int:
    if argv[:1] == ["--self-test"]:
        return self_test()
    if argv[:1] == ["--stop-if-idle"]:
        return stop_if_idle()
    if argv[:1] == ["--"]:
        argv = argv[1:]
    if not argv:
        print(__doc__, file=sys.stderr)
        return 2
    return run(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
