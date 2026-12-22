Reviewed head: d6538e905a5ecbb59410dece51c55c66a2219a67

# explain wave 2 Task 15 — round 3, Claude half

Scope: `git diff 3aa99fc3e HEAD` (the whole task), focusing on round 2's fold `git diff f396e807e 3d1c2fe20`.
Stance: refute. All runs used copies (`git archive HEAD`), a temp HOME, and a TMPDIR under `/tmp/t15k`. Port 7391,
`~/explainers` and `.claude/inflight.jsonl` were not touched. I started no server that is still alive: `lsof -d cwd`
shows no process with a working directory in my scratch.

## What I ran

| Check | Result |
|---|---|
| Control `--self-test`, git-inited archive copy, short TMPDIR | 279/279, rc 0 |
| Same, TMPDIR of 78 chars and of 122 chars | 278/279 both times. The one failure is the same pre-existing case, `closure_fetch: a CANNOT RUN closure (an unknown component) is NOT RUN, naming why` (its message is truncated before `.json`). Added in d7f7e3f05 (wave 1), not by Task 15. **I could not reproduce the fold's "20 cases fail under the long TMPDIR".** |
| Spot-kill mutations 207–218 (1-based; the brief's numbering) plus re-anchored 70, 82, 196, git-inited copy, short TMPDIR, control green | **15/15 killed.** 207–218 each fail exactly their `expect` case (278/279). 70 fails 11 cases, including its 3 expects; 82 and 196 fail 2 cases each, including their expect. None of the 15 expects is the path-length-sensitive case. |
| Same `--self-test` in a copy **without `.git`** (HEAD) | **traceback, rc 1** — see CL-1 |
| Same in a copy without `.git` at f396e807e (before the fold) | 274/274, rc 0 |
| `check-plan-code.py`'s own `stage_tree` + `control_parts` on `scripts/check-explain-waves.py` | **rc 1, the same traceback; the control is not green** — see CL-1 |
| Counts | Docstring 279 = cases run 279. Manifest 218 entries = `expected_mutations.py` 218. `check-sweep-growth.py --base <merge-base>`: 1963.7 s against an allowance of 1965 s, OK. The t15 row says 1410 s. |
| Linux lsof as a non-root user (ubuntu:24.04, Docker) | `lsof -w -nP -d cwd -FpDin` rc 0, empty stderr, root's processes silently omitted, so `end_owned` works as an unprivileged CI user |

## Findings

### CL-1 HIGH — the mutation harness can no longer run this file's suite: the control crashes, so none of the 218 mutations can be measured

`scripts/check-explain-waves.py:3688`, in `_tray_accept_cases`, runs at case-BUILD time, outside any `case(...)` lambda:

```
        listed = _shipped_suites(REPO)
```

`_shipped_suites` → `_subset_scripts` runs `git ls-files` in REPO. `check-plan-code.py`'s `stage_tree` copies
`HARNESS_TREE` (scripts, supabase, docs, node_modules/…) into a `TemporaryDirectory` with **no `.git`**, and
`child_env` sets no `GIT_DIR`. So in the tree the mutation harness builds, the whole self-test ends in a traceback:

```
  File ".../scripts/check-explain-waves.py", line 3688, in _tray_accept_cases
    listed = _shipped_suites(REPO)
  File ".../scripts/check-explain-waves.py", line 2050, in _shipped_suites
    raise NotRun(f"the map {MAP} cannot name the shipped suites: {e}") from e
NotRun: the map docs/marketplace/components.json cannot name the shipped suites: git ls-files in /private/tmp/t15k/stg2 exited 128: fatal: not a git repository ...
```

I reproduced it by calling the harness's own `stage_tree(repo, d)` and then `control_parts(d, "scripts/check-explain-waves.py", None, None)`.
The result was rc 1, and `control_is_green` returned False. The same `.git`-less copy at f396e807e passed 274/274, so the fold introduced this.

Consequences:
- Every "caught" claim for this file's 218 mutations, including the 15 this task adds or re-anchors, cannot be produced by `check-plan-code.py --mutate`. The manifest is selected on any PR whose diff names it, as this one does, and also by the nightly full sweep. In both, the control goes red or is reported as not measured.
- It is the exact shape CX-4 asked the fold to remove: "a raise that ends the suite".
- The case also reads the live repository's map at build time, rather than a world of its own.

My kills above went red only because I `git init`-ed the copy. The fold's own kills were presumably measured the same way, so that environment does not represent the harness.

**Fix:** move the `_shipped_suites(...)` call inside the case lambda, so a raise is one red case and never the suite.
Then either drive it over a small git-inited fixture, or pass a `files=`/map stand-in. Finally, re-run the control through `stage_tree`
+ `control_parts` (or `check-plan-code.py --mutate . --only scripts/check-explain-waves.py` on a draft PR) and confirm it is green.

Cause: round-2 fold line — **yes**. `git diff f396e807e 3d1c2fe20` adds `+        listed = _shipped_suites(REPO)`.

### CL-2 LOW — a generator that could not run makes item 7 read NOT MET, not NOT RUN

`scripts/check-explain-waves.py:2614`:
`obs = serve_and_drive(serve, tree / PAGE_ROOT, drive or functools.partial(tray_drive, src=src), page=page or "")`.

When the generator times out or raises OSError (`gen_err`), `page` is None, and `page or ""` turns it into `""`.
So `served_rule` reports item 7 NOT MET with "(none named) is NOT the file served". Item 2 is correctly NOT RUN (`_not_run(gen_err)`).
Item 7 therefore asserts a failure, a wrong page served, that was never observed. The cause it names (no page named) is
a consequence of the NOT RUN, not an observation in its own right. The CX-3 case at :3903 tests only `gen_unnamed`, a generator that
ran and named nothing, where NOT MET is right. No case covers `gen_err`. This is not a false MET, so it is LOW.

**Fix:** when `gen_err` is set, item 7 should read `_not_run(gen_err)` (or say "item 2 NOT RUN"). Add a case with a timing-out `gen`.

Cause: round-2 fold line — **yes**. The fold adds `+        obs = serve_and_drive(..., page=page or "")`.

### CL-3 LOW — the teardown's "instrument's own directory" guard has no case and no mutation

`scripts/check-explain-waves.py:284-285`:
`left = (f"the tree {mine} holds this instrument's own directory: nothing working in it was ended" if any(Path(os.path.realpath(p)).is_relative_to(mine) for p in (os.getcwd(), REPO)) else end_owned(tree_id))`.

This guard is what stops `end_owned` from killing every process whose cwd is in the repository, including the caller's
own shell, when a `served()` tree contains the working directory. No call site passes such a tree today (I checked
:515, :541, :561, :573, :583, :1952, :2020, :2593, :3709, :3745 and :5764), but nothing pins it. A mutation that
inverts or drops the condition would survive.

**Fix:** add a case that calls `served()` on a tree containing `os.getcwd()`, with a failing stop, and asserts the
NotRun message names the guard and that no `end_owned` call happened (a stand-in). Then manifest the inversion.

Cause: round-2 fold line — **yes**. The fold adds `+                    if any(Path(os.path.realpath(p)).is_relative_to(mine) for p in (os.getcwd(), REPO))`.

### CL-4 LOW — `started` is set whatever the start's exit code, so a failed start plus a "not running" stop skips the search

`scripts/check-explain-waves.py:265` (`started = True`) and :282 (`if not (started and stopped):`).

Suppose a start returns rc≠0 and `--stop` then returns 0 ("not running", which is `explainer-serve.py`'s contract). Then `end_owned`
is skipped. A daemon forked by that failed start, binding after the stop looked, would go unnamed. The real server
reaps its child on start rc 1, so this needs a second defect in the subject. That makes it LOW.

**Fix:** set `started` only on rc 0, or run `end_owned` whenever the start's rc was not 0.

Cause: round-2 fold line — **yes**. The fold adds `+        started = True`.

### CL-5 LOW — the measured "20 cases fail under a long TMPDIR" is not reproducible, and the one sensitive case is pre-existing

At TMPDIRs of 78 and 122 characters, exactly one case fails: `closure_fetch: a CANNOT RUN closure … naming why`,
with a truncated message. The fold's figure of 20 may have come from a different environment, for example a `.git`-less copy, which
would be CL-1 seen from another side. CI's TMPDIR is short, so this is not a CI risk. The path-length sensitivity is a
real but pre-existing defect: a message truncation asserted by substring.

**Fix:** correct the figure in the fold notes, or say which environment produced it. File the `closure_fetch` truncation separately.

Cause: round-2 fold line — **no**. The case dates from d7f7e3f05.

### CL-6 LOW — mutation numbers are cited in two bases

The coordinator ruling and fold notes cite 0-based indices ("69, 81, 195", "206–208"). The brief and any reader counting the
manifest use 1-based numbers (70, 82, 196; 207–209). The growth row itself names no indices. This is a traceability nit.

**Fix:** cite mutations by `name`, not by index.

Cause: round-2 fold line — **no**. These are the coordinator's and fold's notes, not a line in the fold's code diff.

## Verdict

The teardown, item 6 and item 7 hold up against my refutation attempts, with one exception: no item reads MET when its subject did not happen.
- `end_owned` finds the real server, because the daemon keeps cwd in the tree.
- A survivor is named as NOT RUN.
- Item 6 names each NOT RUN suite.
- `same_page` uses `samefile`.
- The 15 new and re-anchored mutations all die against a green control.

**CL-1 is HIGH and comes from a fold line.** The suite no longer runs in the mutation harness's staged tree, so the file's whole
mutation manifest is unmeasurable in CI. It also fails the coordinator's round-3 bet: "this fold's own changes open no
new defect". CL-2 to CL-4 are LOW and also from fold lines.

VERDICT: NOT CONVERGED
