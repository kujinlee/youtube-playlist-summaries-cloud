Reviewed head: b69f02ce179155670bc161999e7033e6a94ce485

# Round 3 — `explain-w2-t11` — Claude half (adversarial)

Scope: the r1 fold (`2bb9261e2..a6d4c02ee`) first, then Task 11 as a whole (`explain-w2-t10...HEAD`). Codex sat this
round out by alternation. Every run below used a temporary HOME. The owner's `~/explainers` was not written: its
`backlog-table.html` mtime is still 15:45, earlier than this review began at 17:28. The worktree is clean.

## The end-to-end probe that r2 did not have: the real private-clone launch

**World.** A bare repository `B.git` whose `master` is this head, and `W`, a clone of it with `origin = B.git`. It
plays the main checkout, so `fresh()` takes its lock in `W/.claude` and clones from `W`. HOME is `<e2e>/home`.
Everything is under `/Users/kujinlee/.claude-tmp/claude-501/s/642214957085/scratchpad/r3/e2e`. To make a generator
fail, a commit on `B.git` master writes `{not json` into `docs/backlog-page.json`. Nothing in the run was substituted:
the real fetch, the real lock, the real clone and the real generators all ran.

| Run | Root | Result |
|---|---|---|
| `regen-pages --page backlog-table --after-edit` (as the hook calls it), master good | `served` (relative, cwd `W`) | rc 0; `wrote W/served/backlog-table.html`; `home/explainers` empty |
| same, master broken | `served` | rc 2; `W/served/backlog-table.html.regen-failed` written beside the page |
| `explainer-serve.py` started from `W` on port 7457, same env; `GET /_stale?p=/backlog-table` | `served` | `failed` |
| `regen-pages --page backlog-table`, master good | `W/served` (absolute) | rc 0; page rewritten; marker removed; `/_stale` answers `fresh` |
| **Refresh button**: `POST /regenerate {"page":"backlog-table"}` to that server, master broken | `served` | the runner's REFUSED; marker written in `W/served`; `/_stale` answers `failed` |
| **the hook** (`regen-backlog-page.sh`, payload names `docs/backlog.md`), master good | `served` | rc 0; marker cleared; `/_stale` answers `fresh` |
| the hook, master broken | `served` | rc 2 with the message on stderr; `.failed-for` and `.regen-failed` both in `W/served` |
| the hook three more times, payload names `README.md`, sources not touched | `served` | rc 0, 0.28 s each: the `.failed-for` short-circuit holds, and nothing is rebuilt |

**For the configuration CX-M1 and CX-M2 named, the fold holds end to end.** The page lands where the server serves it,
a failing generator leaves the marker where `/_stale` reads it, and that is true through the hook, the Refresh button
and a direct run, for both root spellings. The one configuration that does not hold is finding M1 below.

## Findings

### M1 — MEDIUM — rebuild storm, and behaviour 4b cannot be reached, when the root is the project's own `docs/explainers` and it does not exist yet

- `scripts/regen-pages.py:502-503` (`launch`), `.claude/hooks/regen-backlog-page.sh:130` and `:202`/`:210`, and
  `scripts/brief-compose.py:126-136` (the `<cwd>/docs/explainers` exception).

**Mechanism.** The exception in `served_root` returns a missing root only when that root is lexically
`<cwd>/docs/explainers`. The runner always launches the generator with cwd set to the fresh clone. The fold also
hands it the root as an absolute path (`os.path.abspath(_server().ROOT)`), so `own.parent.parent` is the caller's
project and never the clone. The exception therefore can never apply through the runner, and the generator refuses
with rc 2. The hook then reacts as follows:

- Its `--print-out` runs in the project's cwd, where the exception does apply. It returns
  `docs/explainers/backlog-table.html`, so `PAGE` and `MARK` both sit in the missing directory.
- `sources_sig > "$MARK" 2>/dev/null || true` (line 210) fails without a word, so no marker records the failed
  combination.
- `mark_pages`'s `.regen-failed` cannot be written either, and it says so with a ⚠.
- On the next tool call the mtime arm finds `[ -f "$PAGE" ] || return 0` (line 130) true. The page is "missing", so
  every Edit or Write anywhere in the repository re-runs the validation and the whole fetch, clone and generate.
- Each of those calls exits 2.

This is PM-4's self-sustaining failure, the case the `.failed-for` marker exists to stop, and the marker cannot stop
it because it lives in the directory that does not exist.

**Measured.** In the e2e world I moved `W/docs/explainers` aside and set `EXPLAINER_SERVE_ROOT=docs/explainers`.

- The hook on `docs/backlog.md` gave rc 2, with `EXPLAINER_SERVE_ROOT names no directory: …/W/docs/explainers` and
  `the failed-rebuild marker … could not be updated`.
- Then I sent two hook calls naming `README.md`, with no source touched. Each gave **rc 2 in 42.75 s and 42.90 s**,
  and each printed `backlog-table NOT rebuilt … now STALE`.
- This is a storm: about 43 s and an exit-2 message on every tool call, until a human creates the directory.

**Scenario.** A fresh project uses the shipped explain plugin with the contract's own value,
`EXPLAINER_SERVE_ROOT=<project>/docs/explainers`, in the environment its Claude Code session runs in, before the
first page has been composed. The first backlog edit, and every tool call after it, pays a full rebuild that fails.

**Scope.** This is not caused by the fold, and it is not a property of t10:

- At t10 the generator ignored the variable, so there was no split.
- Before the fold, with a relative root, the page was built inside the clone and deleted with it, at rc 0. That is
  the same storm, silent instead of loud.
- The fold made it loud. It did not make it bounded.

The r1 coordinator doc calls the refusal "transitional". It is not: the clone's cwd is never the project, so plan
behaviour 4b ("the generator creates it after the page has built") cannot happen through the runner for any spelling
of the root, before or after merge.

**Fix direction (not prescribed).** Either option would remove the unbounded repeat:

- the hook keeps its `.failed-for` somewhere that always exists when `dirname "$MARK"` does not (for example under
  `$REPO/.claude/`, keyed by the page path); or
- `launch` creates the root on the generator's behalf exactly when the 4b exception holds in the CALLER's cwd. This
  is the generator's own rule, applied where the caller stands.

Or state 4b's bound in the plan.

### L1 — LOW — T1's "an unset one stays unset" half cannot fail

- `scripts/regen-pages.py:2005-2028` (the case) and `:502` (the guard).

The probe prints `v is None or os.path.isabs(v)`. An unset variable and one that `launch` invented as an absolute
path both print `True`. **Measured** with mutant M7 below: `if env.get("EXPLAINER_SERVE_ROOT", "").strip():` replaced
by `if True:` makes `launch` always set the variable to `abspath(ROOT)`, which is `~/explainers` when unset.
**164/164 pass**: the mutant survives, and no manifest entry covers it.

**Consequence (reasoned, UNVERIFIED by a run).** `served_root` checks a SET variable for an existing directory and
does not check the unset default. On a machine with no `~/explainers`, that mutant would turn the default's
create-and-write into a refusal (rc 2). The case's own name claims to hold this.

**Fix direction.** Have the probe print `repr(v)`, and add a manifest entry for the `if True:` mutant.

### L2 — LOW — the r1 coordinator doc says `/_stale` "goes through" `generated_page`; it does not

- `docs/reviews/coordinator/explain-w2-t11-r1-coordinator.md`, row R2: "`mark_pages` and `/_stale` both go through
  it".
- `scripts/explainer-serve.py:3943` reads `target = resolve_page(p, ROOT)` and `rebuild_failed(target)`.
  `generated_page` is called only by `mark_pages` (`regen-pages.py:607`) and the Refresh timeout
  (`explainer-serve.py:4064`).
- The writer and the reader agree because both land on `ROOT/backlog-table.html`. The e2e runs above confirm this
  for both spellings, and the comment at `explainer-serve.py:530` states it correctly ("the READER looks beside the
  file it serves").
- The doc's sentence misdescribes the mechanism. It does not change the result.

## Hunt items with no finding

**(2) Regressions from the fold.**

- **Non-backlog pages keep GENERATED_DIR.** `generated_page` returns `GENERATED_DIR / f"{name}.html"` for anything
  outside `SERVED_ROOT_PAGES`. The explainer-serve case "another page still answers GENERATED_DIR" holds this, and
  the manifest's "EVERY page to the served root" mutant is killed (r1 doc).
- **Unset variable is identical to t10.** `launch` leaves the env alone (the guard is false). `generated_page`
  returns `abspath(HOME/explainers)`, which equals `GENERATED_DIR` for an absolute HOME.
- **The `_IMPORT_ROOT` refusal cannot refuse a legitimate call.** It sits behind `_IN_SUITE`, which only
  `--self-test` sets, so outside the suite it cannot refuse anything.
- **`generated_page` is evaluated at call time.** It reads the module global `ROOT` each time. The explainer-serve
  case that reassigns `ROOT` to `zz-rel-root` and expects `cwd/zz-rel-root` holds this.

**(3) The hook.**

- **`--print-out` failing or printing nothing.** Either gives exit 2 with a message on stderr, on every tool call
  where a backlog exists. There is no loop and no rebuild, because `ask_page` exits before the validation. The repeat
  costs about 0.2 s and one stderr message per call. That is loud by design, not a storm. The named-file case
  `_t11_bad` holds it.
- **The mtime arm compares the page that was written.** It does for every configuration in the e2e table, because
  the hook's `PAGE` and the runner's write agree there. The exception is M1.
- **The comment's timing claim.** Re-measured: `--print-out` took 0.22-0.29 s (load average 1.9-3.4 while my
  mutation job ran), and a bare `python3 -c ''` took 0.04-0.12 s. That is consistent with the comment's 0.20-0.21 s
  unloaded figure and its 0.40-0.45 s figure under load.

**(4) Mutations.** I applied each by hand in a fresh `git archive HEAD` copy and ran the owning suite. Each copy
shows 164 cases: the real-main-checkout case is NOT RUN outside a repository.

| Mutant | Result |
|---|---|
| M1 `launch` hands `str(ROOT)` (not abspath) | killed by T1 (163/164) |
| M2 the refusal forgets `_IMPORT_ROOT` | killed by the "refuses the REAL served root too" case (163/164) |
| M3 `generated_page` sends backlog-table to GENERATED_DIR (explainer-serve suite) | killed by the served-root marker case (572/573) |
| M3b the same mutant, regen-pages suite | killed by T2, the premise case and the refusal case (161/164) |
| M4 hook `2>&1` restored | killed by T4 and by behaviour 6's named-file case (162/164) |
| M5 hook `ask_page` before the `case` | killed by T5 and T4's call count (162/164) |
| M6 `launch` never rewrites the variable | killed by T1 (163/164) |
| **M7 `launch` always sets the variable** | **SURVIVES (164/164)**, see L1 |

**(5) Claims re-run.**

| Claim | Re-run result |
|---|---|
| The fold commit's "saves 0.20-0.21 s per Edit/Write" | re-measured, consistent (above) |
| The sweep-growth row's arithmetic: 3 x 83 + 2 x 23.4 = 295.8 s ("296 s in all") | consistent |
| `check-plan-code --anchors .`: "121 manifests, 9665 entries" | reproduced exactly |
| r2's probe result | matches what the real-launch probe above shows |
| r1's "transitional" note on the missing `docs/explainers` refusal | contested in M1 |
| r1's "`/_stale` goes through `generated_page`" | L2 |

## Gate runs

| Command | Result |
|---|---|
| `regen-pages.py --self-test` | 165/165, rc 0 |
| `explainer-serve.py --self-test` | 573/573, rc 0 |
| `gen-backlog-page.py --self-test` | 325/325, rc 0 |
| `check-explain-waves.py --self-test` | 244/244, rc 0 |
| `check-explain-waves.py --wave 2 --run` | rc 1: 10 met, 3 not met, 0 not run. Task 11's `w2-page-under-project-root` is MET. The 3 NOT MET (`w2-no-backlog-refusal`, `w2-tray-on-first-page`, `w2-suites-fresh`) belong to Tasks 12, 13 and 14 by the plan's file lists, so they are expected here |
| `check-plan-code.py --anchors .` | every anchor resolves exactly once, 121 manifests, 9665 entries, rc 0 |

VERDICT: NOT CONVERGED
