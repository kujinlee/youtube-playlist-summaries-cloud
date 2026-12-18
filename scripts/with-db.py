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
- The stack is started only if `supabase status` fails AND its database container is not running. The
  STARTED marker records the INSTANCE this wrapper started (the db container's id + start time).
  ⛔ A stack someone started by hand is never stopped here: on exit the wrapper stops the stack only if the
  instance running then is the one its marker names. A marker naming any other instance, or written by a
  wrapper that died before it could read the instance, is dropped without a stop.
- Users are counted by pid files (holding each process's start time, so a reused pid is not a user) under one
  lock. On exit the wrapper drops its own pid, prunes the dead, and stops the stack (`supabase stop`, data
  kept) only when none is left AND the marker matches.
- Signals: SIGTERM / SIGHUP are forwarded to the command; Ctrl-C reaches it from the terminal and the wrapper
  waits for it to finish its own cleanup. Either way the wrapper then releases. The command's own exit code
  is returned; a command killed by signal N returns 128+N.

BOUND: a wrapper killed by SIGKILL (or whose command ignores the forwarded SIGTERM until a SIGKILL comes)
never reaches its exit step, so the stack stays up until the next wrapper exit or `--stop-if-idle`. A process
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
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _cmd(var: str, default: str) -> list[str]:
    return shlex.split(os.environ.get(var, default))


def project_id(repo: Path) -> str | None:
    try:
        text = (repo / "supabase" / "config.toml").read_text()
    except OSError:
        return None
    m = re.search(r'^\s*project_id\s*=\s*"([^"]+)"', text, re.M)
    return m.group(1) if m else None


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


def stack_identity(repo: Path) -> str | None:
    """The running stack INSTANCE: the db container's id + start time, or None when it is not running."""
    proj = project_id(repo) or ""
    default = f"docker inspect -f '{{{{.State.Running}}}} {{{{.Id}}}} {{{{.State.StartedAt}}}}' supabase_db_{proj}"
    try:
        r = subprocess.run(_cmd("WITH_DB_IDENTITY", default), cwd=repo, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    words = r.stdout.split()
    if r.returncode != 0 or not words or words[0] != "true":
        return None
    return " ".join(words[1:]) or None


def _start_time(pid: int) -> str:
    try:
        r = subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True, timeout=10)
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
        return {"pid": None, "identity": None}  # unreadable / old format: unverifiable, never a reason to stop
    return m if isinstance(m, dict) else {"pid": None, "identity": None}


def _write_marker(base: Path, identity: str | None) -> None:
    (base / "STARTED").write_text(json.dumps({"pid": os.getpid(), "identity": identity}))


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
    if stack_identity(repo) is not None:
        log("with-db: `supabase status` failed but the stack's database container is running — using it as it "
            "is, NOT marked as started here")
        return 0
    # Genuinely down: no marker can name it. A marker is written BEFORE `start` (instance not yet known), so an
    # interrupt mid-start still leaves this process owning what it started.
    _write_marker(base, None)
    log("with-db: starting the local Supabase stack")
    if subprocess.run(supa + ["start"], cwd=repo).returncode != 0:
        log("with-db: CANNOT RUN — `supabase start` failed. The command was NOT run.")
        return 2
    ident = stack_identity(repo)
    if ident is None:
        log("with-db: started the stack but could not read its instance — it will NOT be stopped automatically")
    _write_marker(base, ident)
    return 0


def release(repo: Path, base: Path, pid: int, log) -> None:
    # A second Ctrl-C / a TERM must not abort `supabase stop` half way (it would leave a marker behind).
    held = {s: signal.signal(s, signal.SIG_IGN) for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)}
    try:
        with Lock(base):
            (base / "users" / str(pid)).unlink(missing_ok=True)
            if live_users(base):
                log("with-db: another user still needs the stack — leaving it up")
                return
            m = _marker(base)
            if m is None:
                return  # started by hand (or already stopped): not ours to stop
            now = stack_identity(repo)
            if now is None:
                (base / "STARTED").unlink(missing_ok=True)  # the stack is down: nothing of ours is running
                return
            ours = (m.get("identity") == now) if m.get("identity") else (m.get("pid") == os.getpid())
            if not ours:
                log("with-db: the stack running now is not the instance this wrapper started — leaving it up")
                (base / "STARTED").unlink(missing_ok=True)
                return
            log("with-db: last user done — stopping the stack (data kept)")
            if subprocess.run(_cmd("WITH_DB_SUPABASE", "npx supabase") + ["stop"], cwd=repo).returncode == 0:
                (base / "STARTED").unlink(missing_ok=True)
    finally:
        for s, h in held.items():
            signal.signal(s, h)


def _exit_on(sig, _frame):
    sys.exit(128 + sig)


def run_child(argv: list[str]) -> int:
    p = subprocess.Popen(argv, cwd=os.getcwd())

    def forward(sig, _frame):
        try:
            p.send_signal(sig)
        except ProcessLookupError:
            pass

    # Ctrl-C reaches the command from the terminal (one foreground group): the wrapper ignores it and waits, so
    # the command finishes its own cleanup. A TERM/HUP sent to the wrapper alone is passed on.
    held = {signal.SIGINT: signal.signal(signal.SIGINT, signal.SIG_IGN),
            signal.SIGTERM: signal.signal(signal.SIGTERM, forward),
            signal.SIGHUP: signal.signal(signal.SIGHUP, forward)}
    try:
        rc = p.wait()
    finally:
        for s, h in held.items():
            signal.signal(s, h)
    return 128 - rc if rc < 0 else rc


def run(argv: list[str], repo: Path = REPO, log=lambda m: print(m, file=sys.stderr)) -> int:
    base = state_dir(repo)
    pid = os.getpid()
    held = {s: signal.signal(s, _exit_on) for s in (signal.SIGTERM, signal.SIGHUP)}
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
    import json
    import shutil
    import signal

    passed = failed = 0
    root = Path(tempfile.mkdtemp(prefix="with-db-st-"))
    script = str(Path(__file__).resolve())

    def ps_start(pid: int) -> str:
        r = subprocess.run(["ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True)
        return r.stdout.strip()

    # ONE stub for every world (its first argument is the world's dir): a freshly written executable costs ~1.2 s
    # on its first exec on macOS, so a stub per case made the suite — and every mutation run — ~5x slower.
    # `identity` answers like `docker inspect -f '{{.State.Running}} …'` on the db container: "true <instance>"
    # while the stack runs, rc 1 when it does not. Every `start` makes a NEW instance (supabase recreates it).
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
         if [ -e "$D/start_sigint" ]; then kill -INT $PPID; sleep 1; fi
         if [ -e "$D/start_sigterm" ]; then kill -TERM $PPID; sleep 1; fi;;
  stop) printf down > "$D/stack";;
  identity) [ "$(cat $D/docker)" = up ] && [ "$(cat $D/stack)" = up ] && echo "true $(cat $D/inst)";;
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
               "WITH_DB_SUPABASE": f, "WITH_DB_IDENTITY": f"{f} identity",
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
            (st / str(other.pid)).write_text(ps_start(other.pid))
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
             and any("CANNOT RUN" in m for m in msgs))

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
            (dirs["B"] / "users" / str(other.pid)).write_text(ps_start(other.pid))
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
            rc = p.wait(timeout=20)
            child = int(cpid.read_text()) if up else -1
            case("SIGTERM -> command stopped, stack released, rc 143",
                 up and rc == 143 and stack(d) == "down" and wait_for(lambda: pid_gone(child), 3))
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()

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
            os.killpg(p.pid, signal.SIGINT)
            rc = p.wait(timeout=20)
            case("Ctrl-C -> the command cleans up, its own rc (7) returns, then the stack is released",
                 up and rc == 7 and cleaned.exists() and stack(d) == "down")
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
