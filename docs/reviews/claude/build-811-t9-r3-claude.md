Reviewed head: d473ee755ff141206f5fed6d7c724deb57bd1460

# backlog #811 S1 Task 9, round 3, Claude half

Subject: the whole of Task 9, `git diff 45243546..d473ee75 -- docs/dev-process.md docs/process-checklists.md
.github/workflows/ci.yml scripts/sweep-costs.json scripts/sweep-growth.jsonl`, checked against plan Task 9
Steps 1–5, spec §5.1 and §5.4, and the code: `scripts/ci-capacity.py`, `.claude/hooks/ci-capacity.sh`,
`.claude/hooks/ci-capacity-fail.sh`, `.claude/hooks/run-hook.sh`, `scripts/check-stalled-work.py` and
`scripts/batch-ci.py`. I probed every claim in the full row (`docs/process-checklists.md:1140`). Three
claims are contradicted by the code. In each case the code is STRICTER than the doc, so the doc never
causes an extra CI run; the fix for each is wording only. The brief says "a doc claim contradicting the
code" is a BLOCKER, so I label them BLOCKER. Round 1 rated R1-B2 BLOCKER, and it was the same class: a
doc/code mismatch that fails safe.

Worktree note: the brief names `.claude/worktrees/review-811-t9-r3`. That path does not exist. The
worktree is at `.claude/.claude/worktrees/review-811-t9-r3` (detached at d473ee75, `git worktree list`),
and I reviewed it there.

## Findings

### R3-CL-B1 — BLOCKER (fails safe): "a push to a branch with no pull request … never refused" is false for a branch a live `gh pr create` reservation holds
- Doc (full row, end of "The commands"): "a push to a branch with no pull request, or whose commit still
  conflicts — never refused."
- Code: `_outcome`, `scripts/ci-capacity.py:2289-2290`:
  `claimed = _pr_creates(live)` /
  `starts = [s._replace(counts=True, replaces=frozenset()) if _claimed(s, claimed) else s for s in starts_of(runs)]`.
  `_claimed` (`:2157-2160`) is "a push that counts for nothing because its branch has no pull request YET,
  to a branch a live `pr-create` reservation holds". That push then counts, has an empty `replaces`, and
  `decide` refuses it at the limit.
- Probe: the self-test passed 681/681 at d473ee75. That includes `case("T4 fold L5: a push to a branch
  with no pull request yet, which a live pr-create reservation holds, counts (limit 1 refuses)", (rc,
  verdict(got)), (0, "REFUSE"))` (`:5120`). Its control on the next case is ADMIT.
- The same clause is wrong a second way: a branch with MORE than one open pull request counts with no
  merge-tree at all (`_push_start`, `:1289-1290`: `if len(heads) > 1: return Start("push", dst, sha, True,
  none)`). The row's admitted-at-the-limit rule does not describe that case either.
- Fix: "… never refused, unless a live `gh pr create` reservation names that branch (its pull request is
  not visible yet): then it counts with nothing to replace (R1-CL-L5)". Optionally add: "a branch with two
  open pull requests always counts".

### R3-CL-B2 — BLOCKER (fails safe): "`scripts/batch-ci.py` … reads the rc only (P8)" — it also reads the gate's text
- Doc: "`scripts/batch-ci.py` — its pushes are invisible to the hook, so it asks `ci-capacity.py --ask`
  itself through its injectable `run` and reads the rc only (P8)".
- Code: `_ask`, `scripts/batch-ci.py:1363-1388`, decides from the text as well as the rc.
  1. `if r.returncode == 1 and any(x.startswith("usage:") for x in said): raise CannotRun(...)`. A `usage:`
     line turns rc 1 from "refused" into CANNOT RUN.
  2. On rc 0 it admits only with exactly one `GATE_ID` line (`[0-9a-f]{16}`) or the line `GATE_NO_RESERVATION`.
     Anything else is `raise CannotRun(... "its output format is not the one this script reads")`, after
     it releases the ids it saw.
  The module comment (`:151-156`) also says "its text is only printed". That is stale for the same reason,
  but it is not subject here.
- Origin: the row copies plan P8 word for word. The Task 7 folds (R1-CL-L1, R1-CX-M1, R2-CX-B1) moved the
  code past P8. Every text-driven path ends in a STOP or a CANNOT RUN, never an extra push.
- Fix: "… and takes the decision from the rc (0 admitted, 1 refused, anything else CANNOT RUN). Its text
  supplies the reservation id, and a `usage:` line or an unreadable admit is CANNOT RUN (P8, Task 7 folds)".

### R3-CL-B3 — BLOCKER (fails safe): "a reservation ends … when its call fails (`--fail-hook`)" — only for a single-start command
- Doc: "a reservation ends at 600 s, on `--release <id>`, when its own run is seen, or (P15, built) when its
  call fails (`--fail-hook`)".
- Code: `fail_hook`, `scripts/ci-capacity.py:2808-2809`:
  `if sum(1 for s in _parsed_starts(command, None, cwd, place) if s.counts) != 1: return None  # none, or several`.
  Its docstring (`:2799-2801`) says "a compound command's reservations stay to RESERVATION_TTL_S (its first
  part may have started)".
- Fix: "… or (P15, built) when a command with ONE counted start fails (`--fail-hook`); a compound command's
  reservations stay to 600 s".

### R3-CL-L1 — LOW: three counted starts are not named in the row's command list
- `gh pr update-branch` is a counted start: `_GH_STARTS` (`:1500`) maps it to `"pr-update"`, and the
  self-test pins it at `:3876`: "row 27: gh pr update-branch counts with the pull request's head".
- A non-GET `gh api` call is a counted start of kind `api` (`_read_api`, `:1587`). It is also the kind
  given to an unknown `gh` subcommand (`GH_DOUBT`, `:1503`).
- A `gh run rerun <id>` whose id is not among the recent runs counts (`:1563-1564`:
  `Start("rerun", None, None, True, …)`). The row says only "of a heavy run".
- The spec's §5.1 table omits the same three, so the row is faithful to the spec and silent about the code.
  A reader could still conclude that `gh pr update-branch` is not gated.
- Fix: one clause: "also counted: `gh pr update-branch`, a non-GET `gh api`, and a rerun of a run the gate
  cannot see".

### NOTE (not about the subject): the branch no longer merges cleanly with master
`git merge-tree --write-tree origin/master HEAD` exits 1. Master has moved to 6036fa8d (Task 7, squashed
as #706), and the branch still carries Task 7's own commits. Merging master will change what
`check-sweep-growth.py --base origin/master` measures: the Task 7 `sweep-growth.jsonl` row moves to the
base side. Re-run that gate and `sweep-costs.py --fit` after the merge. The 1,199.5 / 1,200 s figure
below is the pre-merge one.

## What held (each with its probe)

| Claim | Probe | Result |
|---|---|---|
| A heavy run is `CI` + `pull_request`, or `push` to `batch/`, not completed | read `is_heavy`/`in_flight` `:232-245` | held |
| The limit 1 is the table's | `scripts/ci-capacity.json` `heavy_runs_in_flight.limit: 1` | held |
| The push replace rule: admitted at the limit only if every heavy run is replaced (and no reservation is held) | `decide` `:248-261` | held ("else refused" covers the reservation clause) |
| A `batch/` push is counted (P5) | `_push_start` `:1285-1286` | held |
| `gh pr ready` reserves nothing; `unread` is never reserved | `_NO_RESERVATION = ("pr-ready", "unread")` `:1992` | held |
| `gh workflow run` and `gh pr merge` pass SILENTLY | hook with a fake `gh` (logs, exits 1) on PATH: both gave an empty stdout, 0 `gh` calls; self-test T5 row 7 `:5512`, row 27 control `:5700` | held |
| P4: no trigger → nothing runs | hook on `ls -la && echo hi` with logging fake `git` and `gh`: **0 calls**, empty output; `settings.json` ci-capacity entry has no `if:` | held |
| CANNOT RUN denies and names the override | `gh pr create --draft --fill` and `gh pr ready 5` with `gh` down: deny, "NOT RUN — gh exited 1 … prefix ALLOW_CI_OVER_CAPACITY=1 to proceed" | held |
| P12: under the override, admitted, says NOT RUN, writes nothing | the same with the `ALLOW_CI_OVER_CAPACITY=1` prefix: additionalContext "… Admitted because ALLOW_CI_OVER_CAPACITY=1 was used; no reservation was written" | held |
| The override comes from the environment for `--ask` | `main`: `os.environ.get(OVERRIDE) == "1"` | held |
| `--repair` keeps a corrupt file aside | `_keep` `:2388`, `--repair` `:2476-2485` | held |
| Lock and reservations under `<common>/concurrency/` | `_locked` `:2005-2010`, `RESERVATIONS` `:1990` | held |
| TTL 600 s; own run ends it | `RESERVATION_TTL_S = 600`, `_ended` `:2125-2128` | held |
| `--status` counts GitHub's runs only | `status_lines` `:620-634` reads `gh_runs`/`gh_light`, no reservations | held |
| Layer 4 prefix `OVER-CAPACITY ci … heavy CI runs in flight, limit N:` and the import | `capacity_item` `check-stalled-work.py:781-782`; `ci_capacity()` loads by path `:190-196` | held |
| A main checkout without the hook gives ONE NOT RUN line on stderr | `run-hook.sh ci-capacity.sh` with `CLAUDE_PROJECT_DIR` = an empty `git init` repo: rc 1, empty stdout, 1 stderr line "ci-capacity: NOT RUN — the hook could not be started (… has no .claude/hooks/ci-capacity.sh …)" | held |
| The hook timeout is 60 s and the script's deadline is below it | `settings.json` `"timeout": 60`; `INVOCATION_DEADLINE_S = 40` | held |
| The ci.yml step can fail its job | Step in `verify`, plain `run:`, no `continue-on-error`. Self-test at d473ee75: **rc 0, 681/681**. With `RESERVATION_TTL_S = 601` in the worktree copy: **rc 1**, `[FAIL] T4 row 5 …`, 680/681. The file was restored with `git checkout`, and `git status` was clean after | held |
| The price is 115 everywhere | `targets["scripts/ci-capacity.py"]`: control/recontrol/mutation 115, mutations 315 = `len(scripts/mutations/ci-capacity.json)` = pin 315 | held |
| The Task 9 entry reads consistently | "re-priced; … median 79.28, so 79.28 x1.44 = 114.2, priced 115 … (was 114 s)". 79.28×1.44 = 114.16 → 115. "Tasks 7 and 8 changed 40 lines": `git diff --numstat a0b86601 d473ee75 -- scripts/ci-capacity.py` = 29+11 = 40. "three times the r1 fold's load": 10.59/3.35 = 3.2. Both "(rounded down in error; superseded)" notes are present | held |
| The growth row equals the cost | `build-811-s1-t9` row: 317 = 315 × (115−114) + 2 × (115−114) | held |

## Commands and rc (all in the review worktree, at d473ee75)

| Command | rc | Last line |
|---|---|---|
| `python3 scripts/check-docs.py` | 0 | Documentation integrity OK |
| `python3 scripts/check-anchors.py` | 0 | floor 22 held |
| `python3 scripts/check-plan-file-tags.py` | 0 | 0 across 4198 documents |
| `python3 scripts/check-reference-namespace.py --base origin/master` | 0 | no bare `#N` added in 15 surfaces |
| `python3 scripts/check-doc-citations.py --base origin/master` | 0 | OK (it diffs the index against the base, so the committed subject IS examined; the subject cites no `path:line`) |
| `python3 scripts/check-sweep-growth.py --base origin/master` | 0 | growth 1,199.5 s within 1,200 s from 3 rows |
| `python3 scripts/sweep-costs.py --fit` | 0 | 63 shards, worst 1766 s; schedule 7546 of 7680 s |
| `python3 scripts/ci-capacity.py --self-test` | 0 | 681/681, 57.0 s real at load 6.0 |
| the same with `RESERVATION_TTL_S = 601` | 1 | 680/681 |

## NOT RUN

- Hook probes of `git push` paths. `_push_start` runs `git fetch origin <base>`, which is a network call
  the brief forbids. I verified those paths by reading the code and the passing self-test cases instead.
- Step 3's registries. They were not in this round's brief.
- Step 7, the live check after the merge.
- Process slip, stated plainly: early in this round I ran one `git fetch -q` in the review worktree before
  re-reading the brief's no-network rule. `git reflog origin/master` shows it changed nothing: the last
  update was 01:15, by another session, and origin/master is still 6036fa8d. No `gh` was invoked.

VERDICT: NOT CONVERGED
