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
- ONE state per STACK, not per checkout: the users, the lock and the marker live under
  `~/.cache/with-db/<project_id>` (`supabase/config.toml`), so every worktree of a clone — which all share
  one set of `supabase_*_<project_id>` containers — counts its users in one place.
- Docker down -> `open -a Docker`, then wait for `docker info` (bound: WITH_DB_DOCKER_WAIT, default 180 s).
  Docker never answering is CANNOT RUN (rc 2), and the command is NOT run.
- The stack is started only if `supabase status` fails AND `docker inspect` CONFIRMS its database container is
  not running (an inspection error is CANNOT RUN: nothing started). The STARTED marker records the VERIFIED
  INSTANCE this wrapper started (the db container's id + start time); it is written only once that instance
  has been read, with INT/TERM/HUP deferred from `start` until then.
  ⛔ A stack someone started by hand is never stopped here: on exit the wrapper stops the stack only if the
  instance inspection returns NOW is the one its marker names. No verified instance, an inspection error, or
  any other instance -> no stop. Two failure directions, deliberately unequal: STOPPING a stack the wrapper did
  not start is avoided; LEAVING one up when unsure is accepted (it costs memory only). BOUND: a stack started by
  hand in the same instant as the wrapper's own `start` (found down, then up) is recorded as the wrapper's, and
  stopped at its exit.
- Users are counted by pid files (holding each process's start time, read with TZ=UTC LC_ALL=C so every
  wrapper formats it alike; a reused pid is not a user) under one lock. On exit the wrapper drops its own pid, prunes the dead, and stops the stack (`supabase stop`, data
  kept) only when none is left AND the marker matches.
- Signals: the command runs in its own session; Ctrl-C / SIGTERM / SIGHUP reaching the wrapper are forwarded
  to the command's whole process group, and the wrapper waits for the command to finish its own cleanup, then
  releases. The command's own exit code is returned; a command killed by signal N returns 128+N.

BOUND (each leaves the stack UP, never stops one wrongly): a wrapper killed by SIGKILL (or whose command
ignores the forwarded SIGTERM until a SIGKILL comes) never reaches its exit step — killed mid-`start`, before
its marker, the stack is left up for good, until stopped by hand; otherwise until the next wrapper exit or
`--stop-if-idle`. A start whose instance could not be read, or an exit at which `docker inspect` errors, leaves
the stack up (the second keeps its marker, so a later exit or `--stop-if-idle` retries). The command has no
controlling terminal (its own session): a tool that opens /dev/tty to prompt cannot; the wrapped test runs do
not. A descendant that survives the forwarded signal is not waited for. A process
that uses the stack WITHOUT this wrapper (`npm run worker`, a hand `STORAGE_BACKEND=supabase npm run dev`) is
not a counted user: a wrapper exiting meanwhile may stop the stack under it. This wrapper does not quit Docker
itself; Resource Saver does that once no container runs.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import tempfile
import time
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _cmd(var: str, default: str) -> list[str]:
    return shlex.split(os.environ.get(var, default))


def project_id(repo: Path) -> str | None:
    try:
        with open(repo / "supabase" / "config.toml", "rb") as f:
            v = tomllib.load(f).get("project_id")
    except (OSError, tomllib.TOMLDecodeError):
        return None
    return v if isinstance(v, str) and v else None


def stack_key(repo: Path) -> str:
    """The STACK this checkout talks to: its supabase project_id, else the clone's git common dir (shared by
    every worktree of one clone), else the path."""
    pid = project_id(repo)
    if pid:
        return re.sub(r"[^A-Za-z0-9._-]", "_", pid)
    try:
        r = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=repo,
                           capture_output=True, text=True, timeout=10)
        ident = r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else str(repo)
    except (OSError, subprocess.TimeoutExpired):
        ident = str(repo)
    return "git-" + hashlib.sha256(ident.encode()).hexdigest()[:12]


def state_dir(repo: Path) -> Path:
    if os.environ.get("WITH_DB_STATE"):
        base = Path(os.environ["WITH_DB_STATE"])
    else:
        root = Path(os.environ.get("WITH_DB_STATE_ROOT", Path.home() / ".cache" / "with-db"))
        base = root / stack_key(repo)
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


def identity_cmd(proj: str) -> str:
    # `--type container`: `supabase stop` keeps the db VOLUME, named exactly like the container, and a plain
    # `docker inspect` then reads the volume — a template error, not "No such container" (r3 C3-1).
    return f"docker inspect --type container -f '{{{{.State.Running}}}} {{{{.Id}}}} {{{{.State.StartedAt}}}}' supabase_db_{proj}"


def stack_identity(repo: Path) -> tuple[str, str | None]:
    """The stack INSTANCE, as ("up", <db container id + start time>), ("down", None) when the db container is
    CONFIRMED stopped or absent, or ("unknown", None) when Docker could not be asked (error, timeout)."""
    try:
        r = subprocess.run(_cmd("WITH_DB_IDENTITY", identity_cmd(project_id(repo) or "")), cwd=repo, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return "unknown", None
    words = r.stdout.split()
    if r.returncode == 0 and words[:1] == ["true"] and len(words) > 1:
        return "up", " ".join(words[1:])
    if r.returncode == 0 and words[:1] == ["false"]:
        return "down", None
    if r.returncode != 0 and re.search(r"no such (object|container)", r.stderr, re.I):
        return "down", None
    return "unknown", None


def _start_time(pid: int) -> str:
    # One fixed TZ and locale: `lstart` is formatted in the CALLER's, and two wrappers may differ (r2 R2-2).
    try:
        r = subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True, timeout=10,
                           env={**os.environ, "TZ": "UTC", "LC_ALL": "C"})
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return r.stdout.strip()


def _alive(pid: int, started: str) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    if not started:
        return True  # no recorded start time: trust the pid (fails safe — the stack is kept up)
    now = _start_time(pid)
    return now == "" or now == started


def live_users(base: Path) -> list[int]:
    out = []
    for p in (base / "users").iterdir():
        try:
            pid = int(p.name)
            started = p.read_text().strip()
        except (ValueError, OSError):
            continue
        if _alive(pid, started):
            out.append(pid)
        else:
            p.unlink(missing_ok=True)
    return out


def _marker(base: Path) -> dict | None:
    try:
        m = json.loads((base / "STARTED").read_text())
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        return {"identity": None}  # unreadable / old format: unverifiable, never a reason to stop
    return m if isinstance(m, dict) else {"identity": None}


def _write_marker(base: Path, identity: str) -> None:
    (base / "STARTED").write_text(json.dumps({"identity": identity}))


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
    if _ok(supa + ["status"], repo):
        return 0
    state, _ = stack_identity(repo)
    if state == "up":
        log("with-db: `supabase status` failed but the stack's database container is running — using it as it "
            "is, NOT marked as started here")
        return 0
    if state == "unknown":
        log("with-db: CANNOT RUN — `supabase status` failed and Docker could not say whether the stack's database "
            "container runs. Nothing was started; the command was NOT run.")
        return 2
    # Confirmed down. INT/TERM/HUP are DEFERRED until the instance is read and marked, so an interrupt cannot land
    # between `start` and the marker (r2 R2-3); `start` itself still gets a terminal Ctrl-C.
    log("with-db: starting the local Supabase stack")
    deferred: list[int] = []
    starting: list[subprocess.Popen] = []

    def _pass(sig):
        # TERM/HUP are ALSO passed to `start` (r4 R4-1): held alone, a stalled start kept the wrapper — and the lock
        # every other user queues on — alive against any kill but SIGKILL. INT is not passed: a terminal Ctrl-C
        # already reaches `start` in the same process group, and a second INT would read as a forced abort.
        if sig != signal.SIGINT and starting and starting[0].poll() is None:
            try:
                starting[0].send_signal(sig)
            except ProcessLookupError:
                pass

    def _hold(sig, _f):
        deferred.append(sig)
        _pass(sig)

    held = _trap(_hold)  # an inherited ignore (nohup) stays ignored, so it is never passed to `start` (r5 R5-2)
    try:
        starting.append(subprocess.Popen(supa + ["start"], cwd=repo))
        for s in dict.fromkeys(deferred):  # any that landed before Popen returned had no `start` to reach (r5 R5-1)
            _pass(s)
        started = starting[0].wait() == 0
        state, ident = stack_identity(repo)
        if state == "up":
            _write_marker(base, ident)
        elif started:
            log("with-db: started the stack but could not read its instance — it will NOT be stopped "
                "automatically (BOUND: it stays up, holding memory, until stopped by hand)")
    finally:
        for s, h in held.items():
            signal.signal(s, h)
        for s in deferred:
            signal.raise_signal(s)
    if not started:
        log("with-db: CANNOT RUN — `supabase start` failed. The command was NOT run.")
        return 2
    return 0


def release(repo: Path, base: Path, pid: int, log) -> None:
    # A second Ctrl-C / a TERM must not abort `supabase stop` half way (it would leave a marker behind). Ignored
    # only once the lock is HELD: a wrapper queued behind another's `start` stays interruptible (r3 C3-5).
    with Lock(base):
        held = {s: signal.signal(s, signal.SIG_IGN) for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)}
        try:
            (base / "users" / str(pid)).unlink(missing_ok=True)
            if live_users(base):
                log("with-db: another user still needs the stack — leaving it up")
                return
            m = _marker(base)
            if m is None:
                return  # started by hand (or already stopped): not ours to stop
            state, now = stack_identity(repo)
            if state == "unknown":
                log("with-db: could not inspect the stack — leaving it up and keeping the marker for a later exit or "
                    "`--stop-if-idle` (BOUND: it holds memory until then)")
                return
            if state == "down":
                (base / "STARTED").unlink(missing_ok=True)  # confirmed down: nothing of ours is running
                return
            # ⛔ Only a VERIFIED instance, still the one running, authorises a stop; a null identity never matches.
            ours = m.get("identity") == now
            if not ours:
                log("with-db: the stack running now is not an instance this wrapper verified it started — leaving "
                    "it up (BOUND: it holds memory until stopped by hand)")
                (base / "STARTED").unlink(missing_ok=True)
                return
            log("with-db: last user done — stopping the stack (data kept)")
            if subprocess.run(_cmd("WITH_DB_SUPABASE", "npx supabase") + ["stop"], cwd=repo).returncode == 0:
                (base / "STARTED").unlink(missing_ok=True)
        finally:
            for s, h in held.items():
                signal.signal(s, h)


def _trap(handler, sigs=(signal.SIGINT, signal.SIGTERM, signal.SIGHUP)) -> dict:
    """Install `handler` for each of `sigs`, except a signal already IGNORED (under `nohup`): it stays ignored, here
    and in the command, which inherits the ignore (r3 C3-4)."""
    return {s: signal.signal(s, handler) for s in sigs if signal.getsignal(s) != signal.SIG_IGN}


def _exit_on(sig, _frame):
    sys.exit(128 + sig)


def run_child(argv: list[str]) -> int:
    # The command runs in its OWN session, so one killpg reaches its whole tree (r2 R2-5). INT/TERM/HUP sent to
    # the wrapper are forwarded to that group; the handlers go in BEFORE Popen, and a signal that lands before the
    # child exists is held and forwarded once it does. The wrapper then waits, so the command finishes its own
    # cleanup and its own rc comes back.
    p = None
    pending: list[int] = []

    def forward(sig, _frame):
        if p is None:
            pending.append(sig)
            return
        try:
            os.killpg(p.pid, sig)
        except (ProcessLookupError, PermissionError):  # macOS: EPERM for a group whose one member is a zombie
            pass

    held = _trap(forward)
    try:
        p = subprocess.Popen(argv, cwd=os.getcwd(), start_new_session=True)
        for s in pending:
            forward(s, None)
        rc = p.wait()
    finally:
        for s, h in held.items():
            signal.signal(s, h)
    return 128 - rc if rc < 0 else rc


def run(argv: list[str], repo: Path = REPO, log=lambda m: print(m, file=sys.stderr)) -> int:
    base = state_dir(repo)
    pid = os.getpid()
    held = _trap(_exit_on, (signal.SIGTERM, signal.SIGHUP))
    try:
        try:
            with Lock(base):
                (base / "users" / str(pid)).write_text(_start_time(pid))
                rc = ensure_up(repo, base, log)
            if rc != 0:
                return rc
            return run_child(argv)
        finally:
            release(repo, base, pid, log)
    finally:
        for s, h in held.items():
            signal.signal(s, h)


def stop_if_idle(repo: Path = REPO, log=lambda m: print(m, file=sys.stderr)) -> int:
    base = state_dir(repo)
    release(repo, base, -1, log)
    return 0


# --------------------------------------------------------------------------------------------- self-test
def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import json
    import shutil
    import signal

    passed = failed = 0
    root = Path(tempfile.mkdtemp(prefix="with-db-st-"))
    script = str(Path(__file__).resolve())

    # ONE stub for every world (its first argument is the world's dir): a freshly written executable costs ~1.2 s
    # on its first exec on macOS, so a stub per case made the suite — and every mutation run — ~5x slower.
    # `docker` answers the wrapper's OWN inspection command (`identity_cmd`) like real Docker: "true <instance>"
    # while the stack runs; when it does not, the db VOLUME `supabase stop` keeps is still there under the same
    # name, so `--type container` answers rc 1 + "No such container" and a plain inspect a template error (r3
    # C3-1); rc 1 + "Cannot connect" when Docker cannot be asked (`identity_broken`, or Docker down). Every
    # `start` makes a NEW instance (supabase recreates it).
    fake = root / "fake.sh"
    fake.write_text("""#!/bin/bash
D="$1"; shift
echo "$*" >> "$D/calls"
case "$1" in
  info) [ "$(cat $D/docker)" = up ];;
  open) [ -e "$D/docker_never" ] || printf up > "$D/docker";;
  status) [ -e "$D/status_broken" ] && exit 1; [ "$(cat $D/stack)" = up ];;
  start) [ -e "$D/start_fails" ] && exit 1
         printf up > "$D/stack"; echo $(( $(cat $D/inst) + 1 )) > "$D/inst"
         if [ -e "$D/break_identity_on_start" ]; then touch "$D/identity_broken"; fi
         if [ -e "$D/start_sigint" ]; then kill -INT $PPID; sleep 1; fi
         if [ -e "$D/start_sigterm" ]; then kill -TERM $PPID; sleep 1; fi
         if [ -e "$D/start_stalls" ]; then exec sleep 30; fi
         if [ -e "$D/start_slow" ]; then sleep 1.5; fi;;
  stop) printf down > "$D/stack";;
  docker) if [ -e "$D/identity_broken" ] || [ "$(cat $D/docker)" != up ]; then
            echo "Cannot connect to the Docker daemon" >&2; exit 1; fi
          if [ "$(cat $D/stack)" = up ]; then echo "true $(cat $D/inst)"
          elif [[ " $* " == *" --type container "* ]]; then
            echo "Error response from daemon: No such container: supabase_db_x" >&2; exit 1
          else echo 'template parsing error: template: :1:8: executing "" at <.State.Running>: map has no entry for key "State"' >&2
            exit 1; fi;;
esac
""")
    fake.chmod(0o755)

    def world(docker_up: bool, stack_up: bool, docker_never: bool = False, inst: int = 1, **flags):
        d = Path(tempfile.mkdtemp(dir=root))
        calls = d / "calls"
        calls.write_text("")
        (d / "docker").write_text("up" if docker_up else "down")
        (d / "stack").write_text("up" if stack_up else "down")
        (d / "inst").write_text(str(inst))
        if docker_never:
            flags["docker_never"] = True
        for flag in flags:
            (d / flag).write_text("")
        f = f"{shlex.quote(str(fake))} {shlex.quote(str(d))}"
        env = {"WITH_DB_DOCKER_INFO": f"{f} info", "WITH_DB_DOCKER_OPEN": f"{f} open",
               "WITH_DB_SUPABASE": f, "WITH_DB_IDENTITY": f"{f} {identity_cmd(d.name)}",
               "WITH_DB_STATE": str(d / "state"), "WITH_DB_DOCKER_WAIT": "0.3", "WITH_DB_POLL": "0.05"}
        return d, env

    def go(env, argv, repo: Path = root):
        old = {k: os.environ.get(k) for k in list(env) + ["WITH_DB_STATE"]}
        os.environ.pop("WITH_DB_STATE", None)
        os.environ.update(env)
        try:
            msgs: list[str] = []
            rc = run(argv, repo=repo, log=msgs.append)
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

    def stack(d: Path) -> str:
        return (d / "stack").read_text()

    def wait_for(pred, secs: float = 10.0) -> bool:
        end = time.monotonic() + secs
        while time.monotonic() < end:
            if pred():
                return True
            time.sleep(0.05)
        return False

    def waited(proc) -> int | None:
        try:
            return proc.wait(timeout=10)
        except subprocess.TimeoutExpired:  # a signal that was never forwarded: the case fails, the suite goes on
            return None

    def reap(pid_file: Path) -> None:
        # A command a mutation left running would hold the suite's stdout open, and the harness would wait on it.
        try:
            os.kill(int(pid_file.read_text()), signal.SIGKILL)
        except (OSError, ValueError):
            pass

    def pid_gone(pid: int) -> bool:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        except PermissionError:
            return False
        return False

    try:
        # 1. everything down: Docker opened, stack started, the command RAN (its sentinel), stack stopped afterwards
        d, env = world(False, False)
        sentinel = d / "ran"
        rc, _ = go(env, ["sh", "-c", f"echo ran > {shlex.quote(str(sentinel))}"])
        calls = (d / "calls").read_text().split("\n")
        case("docker down -> opened, stack started, command run, stack stopped", rc == 0 and "open" in calls
             and "start" in calls and "stop" in calls and stack(d) == "down"
             and sentinel.exists() and sentinel.read_text() == "ran\n")

        # 2. the command's own exit code comes back, and the stack is still stopped after a failure
        d, env = world(True, False)
        rc, _ = go(env, ["sh", "-c", "exit 3"])
        case("a failing command's rc is returned and the stack still stops", rc == 3 and stack(d) == "down")

        # 3. a stack started by hand is never stopped
        d, env = world(True, True)
        rc, _ = go(env, ["true"])
        calls = (d / "calls").read_text().split("\n")
        case("a hand-started stack is used and NOT stopped", rc == 0 and "start" not in calls
             and "stop" not in calls and stack(d) == "up")

        # 4. another live user keeps the stack up
        d, env = world(True, False)
        other = subprocess.Popen(["sleep", "30"])
        try:
            st = Path(env["WITH_DB_STATE"]) / "users"
            st.mkdir(parents=True, exist_ok=True)
            (st / str(other.pid)).write_text(_start_time(other.pid))
            rc, msgs = go(env, ["true"])
            case("a second live user keeps the stack up", rc == 0 and stack(d) == "up"
                 and any("another user" in m for m in msgs))
            other.kill()
            other.wait()
            old_state = os.environ.get("WITH_DB_STATE")
            os.environ.update(env)
            try:
                stop_if_idle(repo=root, log=lambda m: None)
            finally:
                for k in env:
                    os.environ.pop(k, None)
                if old_state is not None:
                    os.environ["WITH_DB_STATE"] = old_state
            case("…and --stop-if-idle stops it once that user is gone", stack(d) == "down")
        finally:
            if other.poll() is None:
                other.kill()
                other.wait()

        # 5. a dead user's pid file does not hold the stack up
        d, env = world(True, False)
        dead = subprocess.Popen(["true"])
        dead.wait()
        st = Path(env["WITH_DB_STATE"]) / "users"
        st.mkdir(parents=True, exist_ok=True)
        (st / str(dead.pid)).write_text("")
        rc, _ = go(env, ["true"])
        case("a dead user's pid file is pruned and the stack stops", rc == 0 and stack(d) == "down")

        # 6. Docker never answering is CANNOT RUN, and the command is not run
        d, env = world(False, False, docker_never=True)
        marker = d / "ran"
        rc, msgs = go(env, ["touch", str(marker)])
        case("docker never up -> rc 2, CANNOT RUN, command NOT run", rc == 2 and not marker.exists()
             and any("CANNOT RUN — Docker did not answer" in m for m in msgs))

        # 7. (r1 F7) `supabase start` failing is CANNOT RUN, the command is not run, no marker is left
        d, env = world(True, False, start_fails=True)
        marker = d / "ran"
        rc, msgs = go(env, ["touch", str(marker)])
        case("supabase start fails -> rc 2, CANNOT RUN, command NOT run, no marker left", rc == 2
             and not marker.exists() and any("CANNOT RUN" in m for m in msgs)
             and not (Path(env["WITH_DB_STATE"]) / "STARTED").exists())

        # 8. (r1 F1, BLOCKER) two checkouts of ONE stack share one user count. The state dir is keyed on the stack
        #    (supabase project_id), never on the checkout path: a user registered from checkout B keeps checkout A's
        #    wrapper from stopping the stack under it.
        d, env = world(True, False)
        env.pop("WITH_DB_STATE")
        env["WITH_DB_STATE_ROOT"] = str(d / "state-root")
        repos = {}
        for name, proj in (("A", "shared-stack"), ("B", "shared-stack"), ("C", "other-stack")):
            r = d / name
            (r / "supabase").mkdir(parents=True)
            (r / "supabase" / "config.toml").write_text(f'# a comment\nproject_id = "{proj}"\n')
            repos[name] = r
        other = subprocess.Popen(["sleep", "30"])
        old_state = os.environ.pop("WITH_DB_STATE", None)
        os.environ.update(env)
        try:
            dirs = {name: state_dir(r) for name, r in repos.items()}
            (dirs["B"] / "users" / str(other.pid)).write_text(_start_time(other.pid))
            rc, msgs = go(env, ["true"], repo=repos["A"])
            case("two checkouts of one stack share one user count: B's live user keeps A's stack up",
                 rc == 0 and stack(d) == "up" and any("another user" in m for m in msgs))
            case("…and a checkout of a DIFFERENT stack gets its own state dir",
                 dirs["A"] == dirs["B"] and dirs["A"] != dirs["C"])
        finally:
            for k in env:
                os.environ.pop(k, None)
            if old_state is not None:
                os.environ["WITH_DB_STATE"] = old_state
            other.kill()
            other.wait()

        # 9. (r1 F2/F6 + Codex 1) a STARTED marker binds the stack INSTANCE it started. A stale marker (its wrapper
        #    died; then a hand stop + hand start made a new instance) does not get the hand stack stopped, and the
        #    stale marker is dropped.
        d, env = world(True, True, inst=5)
        stp = Path(env["WITH_DB_STATE"])
        (stp / "users").mkdir(parents=True, exist_ok=True)
        (stp / "STARTED").write_text(json.dumps({"pid": 999999, "identity": "4"}))
        rc, msgs = go(env, ["true"])
        case("a stale marker for an OLDER stack instance does not stop the hand-started one (and is dropped)",
             rc == 0 and stack(d) == "up" and not (stp / "STARTED").exists())

        # 10. (r1 F6) `supabase status` failing while the db container RUNS is not "down": no start, no marker,
        #     and the stack is not stopped afterwards.
        d, env = world(True, True, status_broken=True)
        rc, _ = go(env, ["true"])
        calls = (d / "calls").read_text().split("\n")
        case("status fails but the db container runs -> not started, not marked, not stopped",
             rc == 0 and "start" not in calls and "stop" not in calls and stack(d) == "up")

        # 11. (r1 F7 + Codex 3) pid reuse: a pid file whose recorded start time does not match the live process
        #     with that pid is a DEAD user, pruned.
        d, env = world(True, False)
        other = subprocess.Popen(["sleep", "30"])
        try:
            st = Path(env["WITH_DB_STATE"]) / "users"
            st.mkdir(parents=True, exist_ok=True)
            (st / str(other.pid)).write_text("Thu Jan  1 00:00:00 1970")
            rc, _ = go(env, ["true"])
            case("a reused pid (start time differs) is pruned and the stack stops", rc == 0 and stack(d) == "down")
        finally:
            other.kill()
            other.wait()

        # 12. (Codex 4) a command killed by a signal returns 128+signal, the shell's convention
        d, env = world(True, False)
        rc, _ = go(env, ["sh", "-c", "kill -TERM $$"])
        case("a command killed by SIGTERM returns 143", rc == 128 + signal.SIGTERM and stack(d) == "down")

        # 13. (Codex 2) Ctrl-C during `supabase start` still releases: the stack it just started is stopped
        d, env = world(True, False, start_sigint=True)
        interrupted = False
        try:
            go(env, ["true"])
        except KeyboardInterrupt:
            interrupted = True
        case("Ctrl-C during supabase start -> the half-started stack is stopped", interrupted
             and stack(d) == "down" and not list((Path(env["WITH_DB_STATE"]) / "users").iterdir()))

        # 14. (r1 F3) SIGTERM while `supabase start` runs: the wrapper exits 143 THROUGH its release, so the stack
        #     it was starting is stopped.
        d, env = world(True, False, start_sigterm=True)
        code = None
        try:
            go(env, ["true"])
        except SystemExit as e:
            code = e.code
        case("SIGTERM during supabase start -> exit 143 through release, the stack is stopped",
             code == 128 + signal.SIGTERM and stack(d) == "down")

        # 15. (r1 F3) SIGTERM to the wrapper while the command runs: the signal goes to the command, the stack is
        #     released, and the wrapper exits 143.
        d, env = world(True, False)
        cpid = d / "child.pid"
        p = subprocess.Popen([sys.executable, script, "--", "sh", "-c", f"echo $$ > {shlex.quote(str(cpid))}; exec sleep 30"],
                             env={**os.environ, **env})
        try:
            up = wait_for(lambda: cpid.exists() and cpid.read_text().strip() != "" and stack(d) == "up")
            p.send_signal(signal.SIGTERM)
            rc = waited(p)
            child = int(cpid.read_text()) if up else -1
            case("SIGTERM -> command stopped, stack released, rc 143",
                 up and rc == 143 and stack(d) == "down" and wait_for(lambda: pid_gone(child), 3))
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
            reap(cpid)

        # 16. (r1 F4) Ctrl-C to the whole foreground group: the command gets it, cleans up and its OWN rc comes
        #     back; the wrapper waits for it, then releases.
        d, env = world(True, False)
        cpid, cleaned = d / "child.pid", d / "cleaned"
        body = (f"trap 'sleep 0.5; echo cleaned > {shlex.quote(str(cleaned))}; exit 7' INT; "
                f"echo $$ > {shlex.quote(str(cpid))}; while :; do sleep 0.1; done")
        p = subprocess.Popen([sys.executable, script, "--", "sh", "-c", body], env={**os.environ, **env},
                             start_new_session=True)
        try:
            up = wait_for(lambda: cpid.exists() and stack(d) == "up")
            try:
                os.killpg(p.pid, signal.SIGINT)
            except OSError:  # the wrapper already exited (a zombie group answers EPERM on macOS): the case fails
                pass
            rc = waited(p)
            case("Ctrl-C -> the command cleans up, its own rc (7) returns, then the stack is released",
                 up and rc == 7 and cleaned.exists() and stack(d) == "down")
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
            reap(cpid)

        # 17. (r2 R2-1) a start whose instance could not be read is never stopped on a pid match: the stack is
        #     stopped + started by hand while the command runs (a NEW instance), and the wrapper leaves it up.
        d, env = world(True, False, break_identity_on_start=True)
        q = shlex.quote(str(d))
        rc, msgs = go(env, ["sh", "-c", f"rm -f {q}/identity_broken; echo 9 > {q}/inst"])
        calls = (d / "calls").read_text().split("\n")
        case("an unverified start is never stopped on a pid match (hand restart while the command runs)",
             rc == 0 and stack(d) == "up" and "stop" not in calls)

        # 18. (r2 R2-4) inspection FAILING at release is not "the stack is down": no stop, the marker is kept,
        #     and once inspection answers again --stop-if-idle stops the instance it names.
        d, env = world(True, False)
        stp = Path(env["WITH_DB_STATE"])
        rc, msgs = go(env, ["touch", str(d / "identity_broken")])
        kept = rc == 0 and stack(d) == "up" and (stp / "STARTED").exists() and any("could not inspect" in m for m in msgs)
        (d / "identity_broken").unlink(missing_ok=True)  # absent if the command never ran: the case fails
        old_state = os.environ.get("WITH_DB_STATE")
        os.environ.update(env)
        try:
            stop_if_idle(repo=root, log=lambda m: None)
        finally:
            for k in env:
                os.environ.pop(k, None)
            if old_state is not None:
                os.environ["WITH_DB_STATE"] = old_state
        case("inspection fails at release -> stack left up, marker kept; a later --stop-if-idle stops it",
             kept and stack(d) == "down")

        # 19. (r2 R2-4) inspection failing BEFORE a start: the wrapper cannot tell whether a stack runs, so it
        #     starts nothing (it could otherwise mark a hand-started stack as its own) and runs nothing.
        d, env = world(True, False, identity_broken=True)
        marker = d / "ran"
        rc, msgs = go(env, ["touch", str(marker)])
        calls = (d / "calls").read_text().split("\n")
        case("status fails and inspection fails -> rc 2, CANNOT RUN, not started, command NOT run",
             rc == 2 and "start" not in calls and not marker.exists() and any("CANNOT RUN" in m for m in msgs))

        # 20. (r2 R2-4) supabase/config.toml is read as TOML: a single-quoted project_id is the same id.
        d, env = world(True, False)
        ids = {}
        for name, line in (("dq", 'project_id = "dq-stack"'), ("sq", "project_id = 'sq-stack'  # literal"),
                           ("none", "[api]\nport = 1")):
            r = d / name
            (r / "supabase").mkdir(parents=True)
            (r / "supabase" / "config.toml").write_text(f"# a comment\n{line}\n")
            ids[name] = project_id(r)
        ids["missing"] = project_id(d / "no-such-checkout")
        case("project_id parses TOML: double- and single-quoted ids, none when absent",
             ids == {"dq": "dq-stack", "sq": "sq-stack", "none": None, "missing": None})

        # 21. (r2 R2-2) a live user registered by a wrapper in ANOTHER time zone is still alive: the start time is
        #     compared in one fixed TZ and locale, whatever the calling wrapper's environment.
        d, env = world(True, False)
        other = subprocess.Popen(["sleep", "30"])
        old_tz = os.environ.get("TZ")
        try:
            st = Path(env["WITH_DB_STATE"]) / "users"
            st.mkdir(parents=True, exist_ok=True)
            os.environ["TZ"] = "Asia/Tokyo"
            (st / str(other.pid)).write_text(_start_time(other.pid))
            os.environ["TZ"] = "America/Los_Angeles"
            rc, msgs = go(env, ["true"])
            case("a live user registered under another TZ keeps the stack up",
                 rc == 0 and stack(d) == "up" and any("another user" in m for m in msgs))
        finally:
            if old_tz is None:
                os.environ.pop("TZ", None)
            else:
                os.environ["TZ"] = old_tz
            other.kill()
            other.wait()

        # 22. (r2 R2-5) SIGTERM to the wrapper reaches the command's WHOLE tree: a backgrounded descendant of the
        #     command dies too, not just the immediate child.
        d, env = world(True, False)
        gpid = d / "grandchild.pid"
        p = subprocess.Popen([sys.executable, script, "--", "sh", "-c",
                              f"sleep 30 & echo $! > {shlex.quote(str(gpid))}; wait"], env={**os.environ, **env})
        try:
            up = wait_for(lambda: gpid.exists() and gpid.read_text().strip() != "" and stack(d) == "up")
            p.send_signal(signal.SIGTERM)
            rc = waited(p)
            grand = int(gpid.read_text()) if up else -1
            case("SIGTERM -> the command's descendants die too, the stack is released",
                 up and rc == 143 and wait_for(lambda: pid_gone(grand), 3) and stack(d) == "down")
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
            reap(gpid)

        # 23. (r2 R2-5) a SIGTERM arriving while the command is being created is not lost: it is forwarded once
        #     the command exists (the handlers are in place before Popen).
        real_popen = subprocess.Popen

        def early(*a, **k):
            signal.raise_signal(signal.SIGTERM)
            return real_popen(*a, **k)

        def unforwarded(_s, _f):
            raise RuntimeError("SIGTERM reached the wrapper before its handlers")

        prev = signal.signal(signal.SIGTERM, unforwarded)
        subprocess.Popen = early
        try:
            rc = run_child(["sleep", "3"])
        except RuntimeError:
            rc = None
        finally:
            subprocess.Popen = real_popen
            signal.signal(signal.SIGTERM, prev)
        case("a SIGTERM during the command's creation is forwarded to it (rc 143)", rc == 128 + signal.SIGTERM)

        # 24. (r3 C3-1, BLOCKER) the DEFAULT inspection (no WITH_DB_IDENTITY) reads a stopped stack whose db volume
        #     was kept as DOWN, not unknown — so the wrapper can start it again. `docker` here is the fake on PATH.
        d, env = world(True, False)
        bindir = d / "bin"
        bindir.mkdir()
        (bindir / "docker").write_text(f'#!/bin/bash\nexec {shlex.quote(str(fake))} {shlex.quote(str(d))} docker "$@"\n')
        (bindir / "docker").chmod(0o755)
        old = {k: os.environ.get(k) for k in ("PATH", "WITH_DB_IDENTITY")}
        os.environ.pop("WITH_DB_IDENTITY", None)
        os.environ["PATH"] = f"{bindir}{os.pathsep}{old['PATH'] or ''}"
        repo = d / "checkout"
        (repo / "supabase").mkdir(parents=True)
        (repo / "supabase" / "config.toml").write_text('project_id = "kept-vol"\n')
        try:
            got = stack_identity(repo)
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
        asked = (d / "calls").read_text()
        case("the default inspection reads a stopped stack with its volume kept as DOWN",
             got == ("down", None) and "supabase_db_kept-vol" in asked)

        # 25. (r3 C3-3) a forwarded signal that meets the command's group as an unreaped zombie (macOS: killpg ->
        #     EPERM) does not lose the command's rc.
        real_killpg = os.killpg

        def eperm(_pg, _s):
            raise PermissionError(1, "Operation not permitted")

        def early_term(*a, **k):
            signal.raise_signal(signal.SIGTERM)
            return real_popen(*a, **k)

        prev = signal.signal(signal.SIGTERM, unforwarded)  # a mutant without the TERM forward fails, not dies
        subprocess.Popen, os.killpg = early_term, eperm
        try:
            rc = run_child(["sh", "-c", "exit 5"])
        except (PermissionError, RuntimeError):
            rc = None
        finally:
            subprocess.Popen, os.killpg = real_popen, real_killpg
            signal.signal(signal.SIGTERM, prev)
        case("killpg answering EPERM (a zombie group) does not lose the command's rc (5)", rc == 5)

        # 26. (r3 C3-4) under `nohup` (SIGHUP ignored) a hangup neither ends the wrapper nor reaches the command.
        d, env = world(True, False)
        cpid, done = d / "child.pid", d / "done"
        body = f"echo $$ > {shlex.quote(str(cpid))}; sleep 1; echo survived > {shlex.quote(str(done))}"
        nohup = ("import os, signal, sys; signal.signal(signal.SIGHUP, signal.SIG_IGN); "
                 "os.execv(sys.executable, [sys.executable] + sys.argv[1:])")
        p = subprocess.Popen([sys.executable, "-c", nohup, script, "--", "sh", "-c", body], env={**os.environ, **env})
        try:
            up = wait_for(lambda: cpid.exists() and cpid.read_text().strip() != "")
            if up:
                os.kill(p.pid, signal.SIGHUP)
                try:
                    os.killpg(int(cpid.read_text()), signal.SIGHUP)
                except OSError:
                    pass
            rc = waited(p)
            case("under nohup a SIGHUP neither ends the wrapper nor kills the command", up and rc == 0 and done.exists())
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
            reap(cpid)

        # 27. (r3 C3-5) a wrapper queued for the lock in its release stays interruptible: it does not ignore
        #     INT/TERM until it HOLDS the lock.
        d, env = world(True, False)
        stp = Path(env["WITH_DB_STATE"])
        (stp / "users").mkdir(parents=True, exist_ok=True)
        holder = open(stp / "lock", "a+")
        fcntl.flock(holder, fcntl.LOCK_EX)
        p = subprocess.Popen([sys.executable, script, "--", "true"], env={**os.environ, **env})
        try:
            time.sleep(1.0)
            p.send_signal(signal.SIGINT)   # queued in run's own Lock: ends it, release then queues for the lock
            time.sleep(0.5)
            p.send_signal(signal.SIGTERM)  # queued in release: must still end the wrapper
            rc = waited(p) if wait_for(lambda: p.poll() is not None, 3) else None
            case("a wrapper waiting for the lock in its release is still ended by SIGTERM", rc == 128 + signal.SIGTERM)
        finally:
            fcntl.flock(holder, fcntl.LOCK_UN)
            holder.close()
            if p.poll() is None:
                p.kill()
                p.wait()

        # 28. (r4 R4-1) a STALLED `supabase start` does not make the wrapper unkillable: SIGTERM is passed to the
        #     start, the started instance is still marked, and the wrapper exits 143 through its release.
        d, env = world(True, False, start_stalls=True)
        p = subprocess.Popen([sys.executable, script, "--", "true"], env={**os.environ, **env})
        try:
            stalled = wait_for(lambda: stack(d) == "up" and "start" in (d / "calls").read_text().split("\n"))
            time.sleep(0.3)
            p.send_signal(signal.SIGTERM)
            rc = waited(p)
            case("SIGTERM during a STALLED supabase start ends it: exit 143, the stack it started is stopped",
                 stalled and rc == 128 + signal.SIGTERM and stack(d) == "down")
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()

        # 29. (r5 R5-1) a TERM landing after the hold is installed but BEFORE Popen returns is still passed to the
        #     start once it exists: the stalled start ends, the wrapper exits 143 well inside the start's 30 s.
        d, env = world(True, False, start_stalls=True)
        real_popen = subprocess.Popen

        def early_term(args, *a, **k):
            proc = real_popen(args, *a, **k)
            if "start" in args:
                signal.raise_signal(signal.SIGTERM)  # handled while `starting` is still empty
            return proc

        subprocess.Popen = early_term
        t0 = time.monotonic()
        code = None
        try:
            go(env, ["true"])
        except SystemExit as e:
            code = e.code
        finally:
            subprocess.Popen = real_popen
        case("a TERM landing before Popen returns still reaches the stalled start: exit 143, not a 30 s wait",
             code == 128 + signal.SIGTERM and time.monotonic() - t0 < 10 and stack(d) == "down")

        # 29b. an INT THEN a TERM before Popen returns: the TERM still reaches the start (not only the first held one).
        d, env = world(True, False, start_stalls=True)

        def int_then_term(args, *a, **k):
            proc = real_popen(args, *a, **k)
            if "start" in args:
                signal.raise_signal(signal.SIGINT)
                signal.raise_signal(signal.SIGTERM)
            return proc

        subprocess.Popen = int_then_term
        t0 = time.monotonic()
        ended = False
        try:
            go(env, ["true"])
        except (SystemExit, KeyboardInterrupt):
            ended = True
        finally:
            subprocess.Popen = real_popen
        case("an INT then a TERM before Popen returns: the TERM still ends the stalled start, not a 30 s wait",
             ended and time.monotonic() - t0 < 10 and stack(d) == "down")

        # 30. (r5 R5-2) under nohup a HUP during `supabase start` is not passed to it: the start completes, the
        #     command runs, rc 0.
        d, env = world(True, False, start_slow=True)
        done = d / "done"
        p = subprocess.Popen([sys.executable, script, "--", "sh", "-c", f"touch {shlex.quote(str(done))}"],
                             env={**os.environ, **env}, preexec_fn=lambda: signal.signal(signal.SIGHUP, signal.SIG_IGN))
        try:
            starting_now = wait_for(lambda: "start" in (d / "calls").read_text().split("\n"))
            p.send_signal(signal.SIGHUP)
            rc = waited(p)
            case("under nohup a HUP during supabase start neither kills the start nor ends the wrapper",
                 starting_now and rc == 0 and done.exists())
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
    finally:
        shutil.rmtree(root, ignore_errors=True)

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
    try:
        return run(argv)
    except KeyboardInterrupt:
        return 128 + signal.SIGINT


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
