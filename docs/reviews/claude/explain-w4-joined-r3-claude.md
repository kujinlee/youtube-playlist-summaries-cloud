Reviewed head: 20ad0ed1d283779c270a80822b0d4d9ed3e165c0

## Findings

### CL3-1 · MINOR · `scripts/check-explain-waves.py`, `w4_answers` (the literal `"X-Goal-Tree-Since": "1"`)
**Claim.** `w4-served` says it asks "the page's own request for what changed".
**True instead.** It sends a header and a route written in the check, not the ones the built page sends. Wrong product tried:
`SINCE_HEADER = "X-Other"` in `scripts/goal-tree.py`. The page's button is then refused by the server (403), and
`w4-served` stays MET. The defect is still caught on every PR, by goal-tree.py's own suite (1208/1209, "392 r2 CX-M1: the
page's fetch sends the header explainer-serve requires"), so nothing can land through it.
**Smallest fix.** Say so in the docstring of `w4_served_rule`: the header is the server's, and the suite binds the page to it.

### CL3-2 — Major — `scripts/session-state.py:716` (the text of `NoDefaultBranch`), claim A

**Claim.** The refusal names its repair: "add the remote `origin` if there is none, push a branch if it is empty, then run `git fetch origin` and `git remote set-head origin -a`". The round 2 ruling says that after the push the lookup answers.

**True instead.** It does not in two of the states that lead a reader to this sentence, because there the remote's HEAD names a branch that the remote does not have: (1) an EMPTY bare remote whose HEAD is `master` (what `git init --bare` makes with no `init.defaultBranch`) after `main` is pushed to it; (2) a remote with branches whose HEAD names one that was renamed or deleted. Following every word: fetch exits 0, `git remote set-head origin -a` exits 1 with `error: Cannot determine remote HEAD`, and the lookup refuses again with the same sentence. In a wave 4 project on `main` in state (2), `python3 scripts/goal-tree.py` exits 2 before and after the advice, "holds no complete snapshot, so no page was rendered": the new project gets no page, and is sent in a circle. `git remote set-head origin main` ended it: the next build exits 0 and writes the page.

**Smallest fix.** Add to the sentence: "; if that cannot determine the remote's HEAD, name the branch: `git remote set-head origin <branch>`". A case that follows the sentence with a remote whose HEAD names no branch.

It is in the same component as CX2-1, and is what that repair left out (git 2.49.0). The state failed before the repair too, so the repair did not cause it; it did restate the promise.

### CL3-3 — Minor — `.agents/skills/needs-you/SKILL.md:107`, claim B

**Claim.** "`python3 scripts/goal-tree.py` prints NEEDS YOU at the top". **True instead.** The plain command prints the snapshot line, the page line and the links left out, and no NEEDS YOU (scratch project on `main`, with one row that waits and with one open ask). `goal-tree.py --print` prints it. The sentence is older than this branch, but the branch changes the plain command and ships the skill to new projects. **Smallest fix.** "`python3 scripts/goal-tree.py --print` prints NEEDS YOU at the top, as of the last build".

## Held

**A.** Followed word for word on git 2.49.0, the lookup answers afterwards for: no remote; an empty remote whose HEAD names the branch that is then pushed; a remote never fetched (it answers before the advice too, from the remote); an `origin/HEAD` that names a branch the remote no longer has, renamed or deleted (the build exits 2 and prints the advice, and exits 0 after it). It does not for: an empty remote whose HEAD names another branch than the pushed one; a remote whose HEAD names no branch it has (CL3-2).

**B.** In a new project on `main`: the plain build, a second build, `--print` before and after a build, `--agenda`, `--snapshot --print`, session-state's report, `--add`, `--set-after`, `--set-done-when` and `--done` end as goal-tree.md and the needs-you skill say, except CL3-3. A missing threads file and a folder in its place exit 2 with the repair; a malformed line exits 1. An open ask is listed; an answered one with `decision: backlog #3` puts "answered in" on the row, and the status change it advises clears it. In a project on `master` with a registered runner: the plain command exits 2, names the runner's command, and leaves page and log as they were; a worktree without the registration is refused through its main checkout; a registration that is not JSON exits 2. `check-plan-progress.py` reads `--landed`'s second line and `regen-pages.py` the "not linked, " line as they are printed.

**C.** Every target in ci.yml's `--require` list, all 31, was tried with at least one wrong product in a scratch copy, and each read NOT MET for at least one. The one hole found is CL3-1. Not caught and not promised: a script that a string merely names (`w4-closure`); `origin/master` in a text a healthy page does not show (`w4-main-page`).

**D.** `--landed` counted 0 of 3 before the merges were on origin and 2 of 3 after; a subject with another phrase was not counted; an absent plan, and a remote that is gone with no record of its default branch, exit 2 as NOT READ. The state report on `main` exits 0 and prints no sweep lines.

**E.** The heads of Tasks 4, 5, 6, 7, 9 and 11, of `compaction-capture-1129` (8c47ba9b2) and of `origin/master` (02e051ed6) are ancestors of this head. No function, class, top-level name, self-test case or mutation id is doubled. No row of backlog.md, goal-threads.md, sweep-growth.jsonl or decision-log.jsonl is lost or doubled. The lines of a branch that are absent here are case counts, pins, and texts that a later task or master replaced.

**F.** `check-plan-code.py --anchors .`: every anchor resolves once and every count equals its pin (126 manifests, 11526 entries). `check-shipping-sets.py --self-test` 241/241, with the link pin 495. `check-ratchet-contract.py` OK.

**G.** Each gate, hook, CI step and check that differs from `origin/master`:

| Place | Answer |
|---|---|
| `.github/workflows/ci.yml`, step W4-2 | not a loosening: one step added, none changed |
| `.claude/hooks/`, `.claude/settings.json`, `.githooks/` | unchanged against master |
| `scripts/check-shipping-sets.py`, link pin 494 to 495 | not a loosening: one link gained, none lost |
| `scripts/check-explain-waves.py` | not a loosening: wave 4 targets added |
| `scripts/goal-tree.py`, `runner_of` and the plain build | the approved change (Q1 B) where no runner is registered; where one is, still refused (tried, see B) |
| `scripts/goal-tree.py`, all other refusals (`collect`, `read_tree`, `read_merged_log`, `behind_line`) | not a loosening: same conditions, the branch read instead of assumed; a branch not read is a NOT READ |
| `scripts/session-state.py:1124`, `has_nightly_sweep` | not a loosening here: this repository's ci.yml holds the marker; an unreadable folder or entry, or an unnamed main checkout, keeps the lines. The bound (sparse or old checkout) is stated |
| `scripts/backlog_vocab.py`, `_initial_pending` | not a loosening: with no record, no row is excused where every row was |
| `scripts/backlog_status.py`, `scripts/gen-backlog-page.py`, `scripts/brief-compose.py` | not a loosening: suite and message texts, same conditions |
| `scripts/gen-features-page.py` | not a loosening: refusals added |
| `scripts/regen-pages.py` | not a loosening: a failed build is still reported as failed |
| `scripts/check-idle-stop.py`, `_unwatched`, `watch_message`, `main` | not a loosening: the block condition is the same (`found or problem`); unread heartbeats cover nothing; the ledger pass ends earlier, which can only add a block |
| `scripts/agent-watchdog.py`, `fresh_watches`, `observe` | not a loosening: an unlistable folder or a spent deadline raises where it returned the empty set, and the hook takes both as no cover |

Suites of consumers run here: check-backlog-closure 22/22, gen-backlog-page 356/356, gen-features-page 135/135, brief-compose 353/353, regen-pages 175/175.

## Not checked

- **A.** Another git version than 2.49.0; a remote over ssh or https.
- **B.** A live `/goal-tree` server in this repository's shape, and `regen-pages.py --page goal-tree` itself (it builds a page; not allowed here).
- **D.** `session-state.py --set-worktree` on an existing entry in a project on `main`.
- **F.** Whether each mutation is killed by the case it names: no mutation was run. The whole suites of goal-tree.py, session-state.py and check-explain-waves.py were not run by me at this head.
- **G.** `scripts/compaction-state.py`, not read line by line: it is byte-identical to 8c47ba9b2, whose own review covers it. The step cap of 12 min has not been seen in CI.
- **C, E.** Nothing left.

VERDICT: NOT CONVERGED
