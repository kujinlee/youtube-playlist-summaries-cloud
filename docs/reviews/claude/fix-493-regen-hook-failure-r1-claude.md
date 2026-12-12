Reviewed head: ca670b7b13531798fd5e9683d777f60acf442c75

# fix-493-regen-hook-failure — review round 1, Claude half

Subject: backlog #493, which FAILS IF "a generator that raises leaves the served page stale with no message the model
or the owner sees". Diff: `git diff origin/master...HEAD`. Mandate: try to refute it.

## What was run (against this head)

- `python3 scripts/regen-pages.py --self-test`: 139/139 passed (38 s).
- `python3 scripts/explainer-serve.py --self-test`: 536/536 passed (85 s).
- A scratch reproduction of CL1-M1: a copy of `regen-pages.py` and `regen-pages.sh`, with an `explainer-serve.py`
  that raises on load, fed an ordinary `Edit` payload for `README.md`. Output below.

## What holds

- The generator-raises paths all reach stderr at exit 2. That covers the edit hooks (`--page … --after-edit`), the
  merge hook (`--hook`, which now exits 1 → the shell hook exits 2), and the Refresh button (the server runs
  `--page`, which marks).
- On success, nothing is written to stderr and the exit is 0, in all four hooks. The self-test runs each real hook
  against fake runners and checks this, both ways.
- The marker lifecycle is right. A page not rebuilt gets a marker. A page rebuilt has its marker unlinked. A rebuild
  that goes around the runner (for example `goal-tree.py --page` by hand) leaves the page newer than the marker, so
  the banner is ignored. A CANNOT RUN marks every page that was named.
- The only reader of `/_stale` in the page JS is `pollStale` (`RELOAD_JS`), and it handles `failed`. The suite's JS
  stubs (`explainer-serve.py` ~6472, ~8049) only ever answer `fresh` or `stale`, which is still valid.
- The mutation entries I checked bind and die. Each has a case that fails when the line is reverted: `/_stale`
  ignoring the marker; `exists()` in place of the mtime comparison; no write; no unlink; no `mark_pages` call; no
  CANNOT RUN marking.

## Findings

### CL1-M1 — Medium — a server that fails to load makes `regen-pages.sh` exit 2 on EVERY Edit/Write, whatever file was edited

`scripts/regen-pages.py:630-637`; `.claude/hooks/regen-pages.sh:32-38`; `.claude/settings.json` (the `Edit|Write`
matcher runs `regen-pages.sh` on every edit).

`loud` now includes `--hook`, and `_bind_server()` runs BEFORE the payload is read and `pages_for` decides whether
any page is due. So when `explainer-serve.py` fails to load, every `--hook` call returns 2. The shell hook turns
that into exit 2 plus stderr, and that stderr is fed to the model on every Edit and Write in the session. Before
this change the same call returned 0 and said nothing.

This is likely, not rare. `run-hook.sh` runs a regen hook from the session's own checkout: only `usage-pace-*` and
`ci-capacity*` are routed to the main checkout. So a worktree session loads its OWN `explainer-serve.py`. That is an
8000-line file this repo edits constantly, and a half-applied edit that fails to load (a SyntaxError, or a NameError
at module level) is an ordinary intermediate state.

Reproduced (scratch copy, server raising on load, payload
`{"tool_name":"Edit","tool_input":{"file_path":"/x/README.md"}}`):

```
⚠  CANNOT RUN — pages NOT rebuilt: explainer-serve.py did not load (RuntimeError: half-edited server). …
⚠  regen-pages.py exited 2 — generated pages NOT rebuilt are STALE (each carries a banner).
rc=2
```

Both lines of that message are false. No page was due, so none is stale. No marker was written, so no page carries
a banner. The suite does not catch this because its quiet cases ("unrelated command is silent", "garbage stdin exits
0") all run with a server that loads.

Fix: in `--hook` mode, decide whether any page is due before the failure counts. Either read the payload and compute
`names` before `_bind_server()` (if `pages_for`/`regenerable` need no server names), or catch the load failure and
return 0 when the payload names no page. Add a case: a server that raises on load, plus an unrelated `Edit` payload,
should give rc 0 and no output.

### CL1-L1 — Low — "(each carries a banner)" is said on paths that wrote no marker

`.claude/hooks/regen-pages.sh:37`; `scripts/regen-pages.py:684`.

The hook adds that phrase to every non-zero exit. Three paths write no marker:

- the server-load CANNOT RUN (line 637), which returns before any `names` exist;
- the outer `except Exception` (line 684), which marks nothing even when `names` was already computed (for example
  when `regen()` raises);
- a `mark_pages` OSError.

Failing input: the reproduction in CL1-M1. A second one: a `regen()` that raises after `names` is set. That gives
exit 2 with no marker, so the page shows no banner even though the hook says it does.

Fix: say the banner only when markers were written. In the outer `except`, mark `names` when they are known.

### CL1-L2 — Low (transitional) — a CANNOT RUN from an EDIT hook marks the page FAILED and calls it "now STALE", though the edit did not move master

`scripts/regen-pages.py:664`; `.claude/hooks/regen-features-page.sh` / `regen-goals-page.sh` /
`regen-backlog-page.sh` failure blocks.

The edit hooks rebuild from origin/master, and an edit in a checkout does not change origin/master. So when the run
cannot happen (offline, or `LOCK_WAIT` running out behind another rebuild), the page may be exactly as current as
before. Even so, the page gets a "last rebuild FAILED — shows an older state" banner, and the model is told "is now
STALE".

Failing input: offline, any write to `docs/reviews/*`, which fires `regen-features-page.sh`. The result is exit 2
with "STALE", and a features marker. This repeats on every review-file write: unlike the backlog hook's
`.failed-for` mark, these hooks have nothing that suppresses a repeat.

Fix: on CANNOT RUN, word it as "could not check / could not rebuild" rather than "stale". Optionally skip the marker
when `--after-edit` hits a CANNOT RUN that was decided before any generator ran.

### CL1-L3 — Low — `mark_pages` runs after the tree lock is released, so markers from two concurrent runs can land out of order

`scripts/regen-pages.py:667` (outside the `with tree_for()` block whose `fresh()` holds `tree_lock`).

Sequence: run A fails and releases the lock. Before A's `mark_pages` writes, run B (which was waiting) gets the
lock, rebuilds the page and unlinks the marker. Then A writes its marker. Now the marker is newer than B's good
page, so the FAILED banner shows until the next rebuild. The window is milliseconds, unless A is suspended (a laptop
sleeping) between the release and the write.

Fix: call `mark_pages` inside the `with tree_for()` block, so the marker is written under the same lock as the
build it describes.

### CL1-L4 — Low — two self-test `main()` calls reach the REAL served root through `mark_pages`

`scripts/regen-pages.py:916` and `:1824`.

Both call `main(["--all"], …, pages={"x": "x.py"})` with no `served=`. So `mark_pages` falls back to
`_server().ROOT`, which is `~/explainers`. The suite never redirects it, and `mark_pages` is not behind
`_suite_may_write`. Today both calls only unlink a nonexistent `~/explainers/x.html.regen-failed`. But the first
such call whose fake runner returns non-zero will write into the owner's served directory.

Fix: pass `served=served_dir` at both sites. Alternatively, have `mark_pages` refuse the real ROOT while the suite
runs.

### CL1-L5 — Low — the shell hooks' new `>&2` / `exit 2` have no mutation, and the `>=` boundary is not pinned

`scripts/mutations/regen-pages.json`; `scripts/explainer-serve.py:531`.

The four hook cases would kill a reverted `>&2` or `exit 2`; I checked them by reading, not by mutating. But no
manifest entry names a `.claude/hooks/regen-*.sh` file, so the sweep never proves that these, the core of the
change, are covered. Separately, changing `>=` to `>` in `rebuild_failed` survives: no fixture has a marker and a
page with equal mtimes.

Fix: if the harness accepts a non-Python `file`, add one entry per hook (`exit 2` → `exit 0`, and drop `>&2`).
Either add an equal-mtime fixture or record that the boundary is deliberately unpinned.

### CL1-L6 — Low — `mark_pages`' docstring says the served root is where every generator writes, which is true only by default

`scripts/regen-pages.py:584`.

Every generator writes to a hard-coded `DEFAULT_OUT = pathlib.Path.home() / "explainers" / …`. But `_server().ROOT`
honours `EXPLAINER_SERVE_ROOT`. A Refresh run that inherits a server started with a custom root therefore writes or
unlinks the marker in that custom root, while the page itself goes to `~/explainers`.

Fix: correct the docstring, or derive the marker directory from the same place the generators write.

VERDICT: NOT CONVERGED
