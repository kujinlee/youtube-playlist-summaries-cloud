Reviewed head: 938a14d7cd72f38af2ec16291f6a327cc45445ec

# Round 3 — `explain-wave1-plan` — Claude half — NOT CONVERGED

Subject: `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` at `938a14d7` (the r2 fold). Spec:
`docs/superpowers/specs/2026-11-29-explain-plugin-wave-1-design.md`. Library read: `scripts/mkt_isolate.py`
(`SITECUSTOMIZE`, `world_env`, `boundary`, `read_audit`, `run_isolated`), `scripts/explainer-serve.py`
(`start`, `detach_streams`, `stop`, `status`), `scripts/codex-review.py` (`review_identity`),
`scripts/check-review-rounds.py` (`parse`).

**Counts: 0 BLOCKER, 3 MAJOR, 0 MINOR, 1 NIT.** Two of the three MAJORs were caused by the round 2 fold. One of
them is in `acceptance-run`, the component where round 2's findings also came from round 1's fix. **So the
thrashing arming condition of `docs/dev-process.md` is met for `acceptance-run`**: two rounds in a row with
fix-induced findings in one component.

## What I re-ran

1. **The fork premise holds.** Run on Python 3.14.4 (`/usr/local/bin/python3`). I wrote `mkt_isolate.SITECUSTOMIZE`
   into a temp `hook/` and ran a script with `PYTHONPATH=<hook> MKT_ISOLATE_RUN=tok123`. The script calls
   `os.fork()`. The child calls `os.setsid()` and `dup2`s fds 0, 1 and 2 (the same steps `detach_streams` takes),
   then imports `http.server` and opens `/etc/hosts`. Result: the child (pid 50626) logged 51 `open` events, all
   with `run: tok123`. The parent (pid 50625) logged 1 `start` and 2 `open` events. The hook's `_FD` is fd 3 or
   higher, so `detach_streams`'s `dup2` onto 0, 1 and 2 does not close it, and `_RUN` survives the fork as a
   module global. **The forked server's reads do land in the driver's record.** Round 2's premise is confirmed.
2. **The same run also showed what the premise does NOT give**: findings F1 and F2 below.
3. **Target 16's ordering is consistent.** Task 1's rc rule (`:271-273`) is "rc 0: every required target is MET
   and no unrequired target is MET". Task 9 Step 3 adds the target by name (`:825-827`). Task 10 Step 1 adds
   target 16 while it is NOT MET and unrequired, so rc stays 0. Task 10 Step 3 turns it MET and switches the list
   to `all` in the same pull request (`:902-909`). Task 6's line "now every target except
   `server-suite-wave1-only` … and `page-root-per-project`" (`:675-676`) agrees. No finding.
4. **The `archive_round_trip` (good, bad) case is sound** (`:785-790`). It is one case that passes iff the good
   root gives True and the bad root gives False. The mutation "ignores the body" gives `(True, True)` and kills it.
   No finding.
5. **Footer step 2 fails** as written: finding F3.

## Findings

### F1 — MAJOR — Task 11 behaviour 9 (`:994`) and its step-4 mutation (`:1003-1004`): `outlived the record` can never name the forked server

`fix_induced: yes` (round 2 added behaviour 9 and this mutation). Component: **acceptance-run**.

`read_audit` asks `alive(pid)` only of `started`, which is the list of pids that wrote a `start` event under this
record's token (`mkt_isolate.py`, `read_audit`: `started = [ev["pid"] for ev in events if ev["ev"] == "start"]`;
`for pid in started: if alive is not None and alive(pid)`). A `start` event is written once, when `sitecustomize`
is imported (`_put({"ev": "start", ...})` at the end of `SITECUSTOMIZE`). A forked child does not import it
again. The server that keeps running is exactly that forked child of `explainer-serve.py --start` (`start()`:
`pid = os.fork()` … `serve_forever()`). Its parent, which did write `start`, exits once `after_fork` returns.

Measured: I fed the log from my re-run to `read_audit` with `alive=lambda p: p == <child pid>` (only the forked
child "alive"). The non-`ALWAYS` unobservable list came back `[]`. With `alive=lambda p: True` it named only the
parent pid.

**Failure scenario.** Behaviour 9 uses a fixture `drive.py` that skips `--stop`, and expects "step 7 NOT MET
naming the `outlived the record` entry". That entry is never produced, so the case can never go green unless the
executor weakens it. The Step 4 mutation "step 7 ignoring `earlier:` and `outlived the record` entries (behaviour
9)" cannot be killed by behaviour 9 either: it survives, or it is deleted as "cannot die". Step 7's new clause
(`:975-977`) and FAILS IF (`:1009`) depend on an entry that `mkt_isolate` does not emit for the process the clause
is about.

**What would fix it.** The plan says `mkt_isolate` gets no change. Within that constraint, the acceptance command
has to find the survivor itself: either from `drive.py`'s own JSON line (the pid it read from `--status`), or by
reading the record's slice of `hook/audit.jsonl` for every pid that carries the token and checking each one is
alive. `RunRecord` exposes no pids. The other option is to change behaviour 9's expected result to step 4's
`server outlived the driver` alone, and drop the step 7 half and its mutation.

### F2 — MAJOR — Task 11 step 7 (`:975`) / spec §6 FAILS IF: "no Python read outside the copied set and the world" counts stdlib imports, so the live run (Step 3, expected rc 0) cannot pass

`fix_induced: no` (the predicate predates round 2; round 2 extended it to "EVERY record", including the server's
whole life). Component: **acceptance-run**.

The hook records every `open` after `sitecustomize`, and that includes the `.pyc` files of stdlib modules
imported after start-up. My re-run's forked child logged
`…/python@3.14/3.14.4_1/Frameworks/Python.framework/Versions/3.14/lib/python3.14/http/__pycache__/server.cpython-314.pyc`,
`…/mimetypes.cpython-314.pyc` and `/etc/apache2/mime.types` (from `mimetypes.init()`). None of these is in the
copied set or under the world root. The world's `pyvenv.cfg` removes site-packages, but the stdlib stays under
`sys.base_prefix`. The plan never says those reads are allowed. The library has an exemption of this kind for
`sys.path` (`foreign_paths`: "the stdlib — inside `base` (sys.base_prefix) with no `site-packages` or
`dist-packages` component"), but nothing applies it to `RunRecord.opened`. No other caller judges `opened` today
(grep: only `mkt_stage.py` and `check-fixture-variation.py` call `run_isolated`, and neither does).

**Failure scenario.** Task 11 Step 3 runs the live command and expects rc 0. Step 7 sees hundreds of stdlib opens
from every suite and from the server, and reports NOT MET, so the run gets rc 1. The executor then has to invent
an exemption at execution time, and that exemption is the very rule the acceptance claim depends on. If it is too
wide (for example "anything under `/usr`" or "anything under the interpreter's prefix"), it also exempts
site-packages on a Linux Python, which keeps site-packages inside its prefix. That reopens the leak the library
works to close.

**What would fix it.** State the exemption in Task 11. Reuse `foreign_paths`'s rule by importing it, not by a
second copy: allowed means inside `sys.base_prefix` of the world's Python with no `site-packages` or
`dist-packages` component. Add a behaviour row in which a read of a site-packages file under the prefix is still
NOT MET. Decide, and say, whether non-stdlib system files such as `/etc/apache2/mime.types` are a reported bound
or a failure.

### F3 — MAJOR — Footer step 2 (`:91-92`): the review id `explain-w1-task<N>-behaviours-codex` is refused by the wrapper

`fix_induced: yes` (round 2's C5 fold added this step). Component: **per-task-footer**.

Measured by importing the two modules:
- `codex-review.review_identity("explain-w1-task1-behaviours-codex")` returns
  `(None, "CANNOT RUN — --review-id … is not a review name this repository can file. check-review-rounds.py accepts exactly two shapes: <subject>-r<N>-<writer> … TREAT THIS AS NOT RUN.")`.
- `check-review-rounds.parse("explain-w1-task1-behaviours-codex.md")` returns `None`.
- `explain-w1-task1-behaviours-r1-codex` parses as `('explain-w1-task1-behaviours', 1, 'codex')`.

**Failure scenario.** In each of the six qualifying tasks (1, 2, 3, 8, 10, 11), the executor runs footer step 2
exactly as written and gets rc 2 CANNOT RUN. Under `docs/plugins.md`, an rc 2 that comes from the invocation
means "fix the invocation, do not fall back", so the executor improvises an id six times. An id that is fixed by
adding `-r1-` creates a new subject, `explain-w1-task<N>-behaviours`, with a round-1 Codex half and no Claude
half. `check-review-rounds.py` ("a review round has BOTH halves, or a written `REVIEW GAP:` reason") then goes red
before the push, and footer step 4 requires that check to exit 0. The footer names neither the right id shape nor
the `REVIEW GAP: claude — <reason>` line that a one-half behaviours review needs.

**What would fix it.** Use `--review-id explain-w1-task<N>-behaviours-r1-codex`. Say where the coordinator
document or the `REVIEW GAP: claude — behaviours review is Codex-only (process-checklists.md)` line is written,
so that `check-review-rounds.py` is satisfied.

### F4 — NIT — Task 11 behaviours 7 and 8 (`:992-993`): the input "the live run" is not a suite case

`fix_induced: yes` for behaviour 8 (added in round 2). Component: **acceptance-run**.

Step 1 (`:997`) writes "behaviours 2–10 as suite cases over fixture sets". But behaviours 7 and 8 name "the live
run" as their input. The mutation "`EXPLAINER_SERVE_ROOT` put into `world.env` (behaviour 8)" needs a suite case
that runs the world path, or the harness has no case to name. The plan should name which fixture or stub world
the suite's behaviour 8 case uses.

## Thrashing

`acceptance-run` round 2: C1 and C2, both fix-induced. Round 3: F1 (fix-induced) and F4 (fix-induced, NIT). These
are two consecutive rounds of fix-induced findings in one component, so **Phase 6 arms** under the rule in
`docs/dev-process.md`. The redesign's core is not the problem: one record per driver, env set inside the world,
fork inheritance, all measured above. The problem is that each fold adds observation claims (`outlived the record`,
"every record") without checking what the library emits for a forked process. A redesign that removes the class
is to make `drive.py` the single reporter of the server's pid and lifetime, with step 7 judging only `opened`
under an explicit stdlib rule (F1 and F2 together).

`per-task-footer`: round 2 C5 and round 3 F3 are both fix-induced. That is also two consecutive rounds in one
component.

VERDICT: NOT CONVERGED
