# CI capacity gate, then GitHub's group behind it — implementation plan (backlog #811, slices S1 and S1b)

> **Anchor:** `dev-speed` — **ADR:** none
> **Goal:** A change gets its verdict as fast as the evidence allows, with mutation coverage identical.

**Status:** 🟠 current — DRAFT plan, written 2026-12-04; round 13 (Claude, 1 BLOCKER: inside backticks bash removes the backslash of `\\`, `` \` `` and `\$` before it parses the body, so `` `g$'\\x68' pr create` `` ran gh with `has_trigger` false) folded in P21 with its CLASS closed: every reading is taken again at up to six UNESCAPE LEVELS (each `\\`, `` \` ``, `\$` and `\"` loses its backslash wherever it sits; pairing-free; a union member, so it can only add a trigger; past six, a text still unescaping that holds a backtick fires); `man bash` 3.2 checked for every other context that removes a backslash before a re-parse (`$(…)` removes none; double quotes and an unquoted here-document remove the same set, and are parsed again only when fed to a shell); row 43's eight new cases; row 44's extended generator now wraps the start in one or two levels of backticks, bare or inside double quotes (seed 1111: 3,003 commands, 1,089 started, 0 misses outside the excluded class; round 12's code missed 251); two mutations; row 45 unchanged (0 losses); `unread` re-measured unchanged, 1,287 (3.21%); its F2 (`git -c help.autocorrect=immediate psh` pushes) and F3 (`${x:-gh}`) are bounds, stated in *Bounds* and Task 3 step 3; round 12 (Codex, 1 BLOCKER: `g$'\c@junk'h pr create` ran gh with `has_trigger` false, because bash ENDS an ANSI-C quoted body at the first NUL it decodes) folded in P21 with its CLASS closed: a NUL-producing escape is read both kept and TRUNCATED (pairing-free: it drops itself and the text up to the next unescaped `'`), each contiguous run of NUL escapes on its own; a new EXHAUSTIVE decoder differential against bash (Task 3 row 45, fenced code: 1,907 escape forms, the loss-capable mismatches 12 before and 0 after); row 43's seven new cases, row 44's generators now fenced code and the extended one placing a NUL escape and junk inside quoted fragments (seed 1111: 3,003 commands, 1,072 started, 0 misses outside the excluded class; round 11's code missed 305), three mutations; `unread` re-measured unchanged, 1,287 (3.21%); round 11 (Claude, 1 BLOCKER: `g$\⏎'\x68' pr create` ran gh with `has_trigger` false, a line continuation between a `$` and its quote) folded STRUCTURALLY in P21: ONE pre-step shared by both readings turns every backslash-newline into the join-or-split mark before either reading (DELETING it instead was measured unsound: `# x\⏎git push` runs git), and every `$` is deleted, not only one before a quote (Task 3 row 43's two new cases, row 44's extended generator: seed 1111, 3,003 commands, 1,115 started, 0 misses outside the excluded class; round 10's code missed 274), `unread` re-measured unchanged, 1,287 (3.21%); its F2 (`echo push origin feat ⏐ xargs git`, `push` before `git` in the text) FILED, stated in *Bounds*; round 10 (Codex, 1 BLOCKER: a comment line `# $'` misled both of round 9's `$'…'` pairings, so `g$'\x68' pr create` on the next line was trigger-free while bash ran gh) folded STRUCTURALLY by P21 (coordinator decision, owner AFK, owner may revisit): the trigger's two readings are PAIRING-FREE (no quote is paired, so no comment, heredoc or substitution can mislead them), round 9's pairing reads and its doubt for an undecodable escape are deleted, and a DIFFERENTIAL FUZZ against real bash is the falsifier (Task 3 row 44: N 2,000, seed 811, 0 misses; round 9's code missed 235 of 1,626 bash starts at N 3,000); `unread` re-measured unchanged, 1,287 (3.21%); round 9 (Claude, 1 BLOCKER: `$'\x67h' pr create` ran gh with `has_trigger` false, since ANSI-C quoting is QUOTING, not an expansion) folded into P20's literal class: each `$'…'` body is decoded as bash decodes it before the splice, an undecodable escape counts (Task 3 step 3, row 43's four new cases, two manifest rows; `unread` re-measured unchanged, 1,287); P20 (coordinator decision, owner AFK, owner may revisit): round 8 (Codex, 1 BLOCKER: `g\it` and `g\h` spellings were trigger-free because the trigger's word pattern split on the backslash) is folded to the spec's best-effort bound, after an over-approximating first fold measured `unread` at 41.5% of all commands: the trigger is sound for every LITERAL spelling (backslashes, quotes and the `$` of `$'…'` deleted, any letter case, then round 7's words by basename) and does not see a command word BUILT at run time (Task 3 step 3, rows 41 and 43; P4's early return is `has_trigger` itself; Task 5 row 32; P18 re-measured: `unread` 3.2% of all commands); P19 (coordinator decision, owner AFK): an `unread` start is refused at the limit and writes NO reservation below it (P18's stated alternative taken; Task 3 step 6, Task 4, Task 5 row 30); round 7 (Claude, 2 BLOCKERs: a stored message piped to `sh`, an editor set by the environment) folded by EXECUTING the second Phase 6's stop condition: the proofs are cut to a read-only `gh` allowlist and `batch-ci.py` without `--push`, under a whole-command rule (Task 3 step 5; P18's price re-measured); round 6 (Codex, 1 BLOCKER: `git grep -O<cmd>` executes) folded with an audit of every proof entry (Task 3 step 5); round 1 of its review folded the same day (Codex
X1–X7, Claude H1–H5, M1–M7, L1–L6); round 2 (Codex F1–F7) folded the same day; round 3 (Claude C1–C7) and the Phase 6 architecture review on
`fail_closed` and `s1b_probe` (`docs/reviews/architecture-review-2026-12-04-plan-811-fail-closed-s1b-probe.md`)
folded the same day; round 4 (Codex B1, B2) folded; round 5 (Claude R5-1..R5-4) and the SECOND Phase 6
architecture review, on `gh_query` and `classifier`
(`docs/reviews/architecture-review-2026-12-04-plan-811-gh-query-classifier.md`), folded the same day.
Nothing is built. Phase 2: dual adversarial review to convergence or the
round cap (`docs/review-method.md` §0 Q4c) before any task is dispatched.

> **For agentic workers:** REQUIRED SUB-SKILL: `superpowers:subagent-driven-development` — a NEW subagent per
> task, per fold and per review round. Steps use checkbox (`- [ ]`) syntax.

**Goal:** A command that would start a second heavy CI run while one is in flight is refused, with the pull
request in flight and the override named (slice S1). After a probe on this account passes, GitHub itself holds
heavy runs to one at a time for a start the gate cannot see (slice S1b).

**Architecture:**
- One stdlib script, `scripts/ci-capacity.py`, owns the rule: what a heavy run is, how many fit, whether a
  push starts one, and the reservation that makes "ask, then start" safe inside one clone.
- One thin PreToolUse `Bash` hook, `.claude/hooks/ci-capacity.sh`, hands the outer command to that script.
- `scripts/batch-ci.py` asks the script itself, because its pushes are invisible to a hook.
- `scripts/check-stalled-work.py --hook` gains one line, counted by the SAME function the gate uses.
- S1b changes `ci.yml`'s `concurrency:` block and adds a PostToolUse step that cancels a replaced run only
  after the push has landed.

**Tech Stack:** Python 3 standard library only (`fcntl`, `json`, `subprocess`, `argparse`), `git`, `gh`, bash
for the two hook wrappers. No new dependency.

**Spec:** `docs/superpowers/specs/2026-12-03-concurrency-control-design.md` (owner-APPROVED 2026-12-03).
S1 is §5.1, §5.2, §5.4 and the fourth symptom of §6.1. S1b is §5.5. The owner's answers are §9
(Q1 = D, D2 = refuse with the override named). Executors read the spec's §5 and §6 beside this plan.

---

## Global Constraints

Copied from the spec; every task's requirements include them.

- **A heavy run** is one run of the workflow named `CI` (`.github/workflows/ci.yml`) whose event is
  `pull_request`, or `push` to a branch under `batch/`, that is not completed. Whoever started it.
- **The limit is 1 heavy run in flight**: a pull-request run OR a batch run, not one of each (§9 Q1).
- **It counts workflow RUNS, never pull requests.**
- **The one exception is exact:** a push to a pull request's branch is allowed at the limit only when EVERY
  heavy run in flight is one that push replaces, which is a `CI` run with event `pull_request` on that same
  pull request.
- **Whether a push starts a run is decided LOCALLY**: `git merge-tree --write-tree origin/<base> <pushed-sha>`.
  Exit 0 counts. Exit 1 starts no run and is never refused. Any doubt counts.
- **The gate never reads GitHub's `mergeable` field.** No query may request it.
- **At the limit the gate REFUSES** and names the pull request whose run is in flight and the override.
- **`gh pr merge` is never refused.** `batch-ci.py land` asks ONCE at its start, for its one possible refresh
  push (§5.1, C3-M3), so a refused `land` merges nothing; its merges themselves are never gated.
- **A reservation ends** when ITS OWN run is identified in the query (Task 4's identification rule), when it
  is released by id, or after ten minutes (600 seconds). A run that merely appears on a null or equal branch
  never ends someone else's reservation (round-1 X1), and neither does a run the reservation already `seen`,
  whatever its sha (round-2 F3).
- **`gh` unreachable says NOT RUN**, never silence. Exit codes: 0 ok, 1 refused or failed, 2 CANNOT RUN.
- **The gate fails CLOSED.** An incomplete answer (a list that may be truncated, empty or malformed output),
  a crash, or a lock not taken within the deadline is CANNOT RUN, and CANNOT RUN DENIES a counted command
  (P2). The override passes a CANNOT RUN as well as a REFUSE (P12), so the coordinator is never locked out.
  **Only `answer` in `scripts/ci-capacity.py` refuses** (Phase 6). No shell file holds a deny, a trigger
  pattern or the override's name. Where the script cannot be STARTED at all (no hook file in the main
  checkout, no interpreter, a script that does not load) the hook says NOT RUN and does not block: a layer
  that cannot read the command cannot refuse it (Task 5; *Bounds*).
- **The hook is a best-effort choke point.** The bound of §5.4 is printed in the script's docstring word for
  word in meaning: a push inside another script, an alias, a git hook, the web page, another clone, another
  machine and a scheduled run are NOT covered.
- **One rule, one place:** the layer-4 line and `batch-ci.py` call `ci-capacity.py`; neither re-implements
  the count.
- **The repository is PUBLIC.** Every string a hook prints about a branch or pull request passes through
  the same shaping `check-stalled-work.py` uses (`shape`), and no task reads anything under `.claude/plans/`.
- **Coordinator-owned files** are edited by the coordinator only, as the steps marked **[COORDINATOR]** say:
  `.github/workflows/ci.yml`, `scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl`,
  `docs/backlog.md`, `docs/decision-log.jsonl`.
- **No single blocking call over about 270 seconds** in any task. A subagent never waits on CI: it reports,
  the coordinator polls.

## Review Focus

Seven input classes the spec implies and does not name. Each is pinned by a behaviour row in the task that
owns the code (the row is cited).

1. **A command shape the parser has not met**: `cd <dir> && git push`, `git -C <dir> push`, two starts in one
   compound command, an environment prefix, a subshell, a push on a LATER LINE of a multi-line command, a
   heredoc whose body says `git push`, `git -c k=v push`, `timeout 60 git push`, `env X=1 gh pr create`,
   `command gh pr create`, `git push --all`, and a wrapper the reader has never heard of (`sudo gh pr create`,
   `bash -c 'gh pr create'`). Expected: text that spells a start and is not PROVEN to start nothing COUNTS
   (P18); it is never read as "starts nothing" because the reader did not recognise it. (Task 3, rows 9–12,
   21–26, 35–38.)
2. **A run status the script does not know** (`waiting`, `requested`, `pending`, or a new word). Expected: any
   status other than `completed` is in flight. (Task 1, row 4.)
3. **A branch that is the head of two open pull requests.** Expected: no run is treated as replaced, so the
   push is refused at the limit. (Task 3, row 8.)
4. **A reservation file that is corrupt, or written by a session that died.** Expected: corrupt is CANNOT RUN,
   names the file and the `--repair` command, and is never silently overwritten; a dead holder's reservation
   ends at 600 seconds. (Task 4, rows 5–6, 16.)
5. **More rows than the query returns.** Expected: an in-flight status answer or the open-PR answer that
   holds exactly its limit is CANNOT RUN (the answer may be truncated); fewer rows is the whole set. The
   recent-100 answer is never a completeness source: it only ADDS runs, so its size never makes a CANNOT RUN
   (second Phase 6). Empty stdout is CANNOT RUN; `[]` is a valid answer. An in-flight run older than the
   recent 100 is counted (round-4 B1). (Task 2, rows 5, 10–11, 14–17.)
6. **A `gh` subcommand the reader does not list** (`gh pr update-branch`, a future one, `gh api -X POST …`).
   Expected: only an explicit allowlist of read-only subcommands starts nothing; any other `gh pr|run|workflow`
   subcommand, and a non-GET `gh api`, counts. (Task 3, rows 27–29.)
7. **Text that merely contains a trigger word**: `git commit -m "push fix"`, `python3 scripts/batch-ci.py plan
   --push`, `python3 foo.py --push`, `grep 'git push' file`. Expected: NOT a start when one of the TWO
   proofs of Task 3 step 5 holds (a read-only `gh` with closed options; `batch-ci.py` without `--push`,
   which asks for itself, §5.1) and no segment of the whole command can execute text, or when the text
   holds no trigger at all (`python3 foo.py --push`, `batch-ci.py plan --push`). Text that holds a trigger
   and has no proof COUNTS, `git commit -m "push fix"` and `grep 'git push' file` included since round 7:
   that is P18's stated price (Task 3 row 40), not a defect. Since P20 the trigger reads WORDS of the text
   in two pairing-free readings at each backtick unescape level (P21), in any letter case (Task 3 step 3), so `g\h pr create` triggers and
   `echo high`, `git checkout gh-pages` and `echo $HOME` do not (rows 41, 43, 44).
   (Task 3, rows 19, 30, 38–43.)
   Through the REAL wrapper, a proven command is admitted: the wrapper holds no decision of its own, so there
   is nothing in it to misread (round-2 F1, Phase 6; Task 5 row 21).

---

## Decided by the planner

Each is a fork the spec leaves open. Marked where it is used.

| # | DECIDED BY THE PLANNER — owner may revisit | Why |
|---|---|---|
| P1 | The override is the prefix `ALLOW_CI_OVER_CAPACITY=1`, read from the command text by the hook and from the environment by `--ask` | §9 D2 asks for the shape of the default-branch push hook's escape; one name serves the hook and `batch-ci.py` |
| P2 | When the gate CANNOT RUN (`gh` down, a timeout, a corrupt reservation file) it DENIES a counted command, with NOT RUN and the override in the text | "cannot run is a failure, never a pass"; an outage that stops `gh` also stops the push, so the denial costs little |
| P3 | The resource table is `scripts/ci-capacity.json`; the lock and the reservations are `<git common dir>/concurrency/lock` and `<git common dir>/concurrency/ci-reservations.json` | §5.2 says "the same `flock` as layer 2", which is not built (S5); S1 creates the one lock file and S5 reuses it |
| P4 | The hook has no `if:` filter; the script returns, printing nothing, before any `git` or `gh` call when `has_trigger(command)` (*Interfaces*, Task 3 step 3) is false. The early return IS the trigger, one rule in one place (round 8: the old `push`/`\bgh\b` pattern let `g\h pr create` return early). The rule exists in the script ONLY: no shell file tests it (Phase 6) | one `if:` pattern cannot name six commands; the early return keeps an unrelated `Bash` call at one Python start. The early return only skips work: passing it does not make text a start (Review Focus 7). `gh` alone, not `gh pr`, because a global option may sit between them (`gh -R o/r pr create`, round-2 F4) |
| P5 | A push typed as the outer command to a `batch/` branch is counted as a heavy start | §5.2 defines a batch push as heavy; §5.1's table lists only the script's push |
| P6 | `gh pr ready` is refused at the limit but writes no reservation | §5.1 says "gated anyway" and that it starts nothing today; a reservation for no run would block others for ten minutes |
| P7 | The layer-4 line is counted by importing `ci-capacity.py`'s functions, with its own `gh` call inside the hook's existing deadline | §6.1 says "the same `gh` query", but that query lists pull requests, not runs; importing keeps one rule |
| P8 | `batch-ci.py` asks through its injectable `run` (`python3 scripts/ci-capacity.py --ask …`) and reads the exit code only | the script's cause is its rc, never its text; a contract case binds the argv to the real parser |
| P9 | The S1b group key is `ci-heavy` for a SAME-REPOSITORY `pull_request` event or a `batch/` ref, and today's key otherwise (a fork's pull request included); `cancel-in-progress: false` | §5.5: one group for the two heavy kinds, today's keys for the schedule and the master push |
| P10 | The S1b probe runs on two throwaway pull requests whose branches carry the group change. It is NOT timed against the nightly schedule: a `schedule` run always uses master's `ci.yml`, so the probe branches cannot put it in their group, and the schedule clause is owed to Task 13 (round-1 H5) | a `pull_request` run uses the workflow file of its own merge commit, so the group can be measured before `ci.yml` changes on master |
| P11 | Lines beside an ADMIT travel as the hook's PreToolUse `additionalContext`, measured first (Task 5 Step 1). If that measurement FAILS, S1 STOPS at Task 5 Step 1 and returns to the owner: no fallback channel is built in this plan (round-2 F5). Never `systemMessage`: `scripts/check-usage-pace.py` records that it reaches the OWNER, not the model (round-1 M3, X4) | the admit lines are advice to the coordinator model, and the spec (§5.2) requires them beside an ADMIT; a fallback needs its own per-call correlation, which is a design the owner should choose, not a branch this plan carries unbuilt |
| P17 | `run-hook.sh` runs a `ci-capacity*` hook from the session's MAIN checkout, as it runs a `usage-pace-*` hook (backlog #513). When that checkout lacks the hook, the launcher keeps the ordinary NOT RUN exit 1 for EVERY input: it never denies (Phase 6 withdrew round 2's fixed deny, the cause of round-3 C1) | a capacity gate governs a resource every worktree shares, so it must not change with the branch being edited; an older linked worktree without the hook would otherwise bypass the gate silently (round-2 F2, still closed by the routing). The owner's 2026-10-27 rule (a missing hook is non-blocking) now holds for this hook too. The cost is a stated bound: a main checkout without the hook is not gated, and says so on stderr |
| P12 | The override passes CANNOT RUN as well as REFUSE. Under the override a CANNOT RUN becomes an ADMIT that prints the NOT RUN line and writes NO reservation (the file or the lock may be the broken thing) | P2 must not lock the coordinator out (round-1 H4, X7) |
| P13 | A corrupt reservation file is never overwritten. `--repair` (under the lock) renames it to `ci-reservations.json.corrupt-<epoch>`, starts an empty file, and prints both names; every CANNOT RUN about the file names that command | a recovery path that loses nothing silently (round-1 X7) |
| P14 | The lock is taken with `LOCK_NB` and retried until a 15-second lock deadline; the whole invocation (lock wait plus `gh` and `git`) has a 40-second deadline, below the hook's 60-second timeout; a self-test case asserts both numbers against `.claude/settings.json` | a hook killed by its timeout is non-blocking, so the script must give up first and deny (round-1 M1, X note) |
| P15 | The reservation records the hook's `tool_use_id`; a PostToolUseFailure hook releases the reservations of a call that failed. Built in S1 only if Task 5 Step 1 measures the `tool_use_id` seam; otherwise a failed command's reservation lives to 600 seconds, the refusal prints `--release <id>`, and the docstring says so | a command that never ran must not block the clone for ten minutes (round-1 M2) |
| P16 | A command's starts are decided together: reservations are written only when EVERY start of the command is admitted | a refused compound command must leave no reservation behind (round-1 M2) |
| P18 | **The command reader is INVERTED** (second Phase 6). A segment whose text SPELLS a start (`has_trigger`, Task 3 step 3, P20: the word `gh`, or a word `git` with a later word `push`, by basename and in any letter case, in either of two PAIRING-FREE readings after one shared pre-step that marks every backslash-newline join-or-split (P21: one deletes backslashes, quotes and every `$`; one deletes the quotes and every `$` and decodes every backslash escape wherever it sits); anywhere, in a substitution or a heredoc body too) COUNTS unless Task 3 step 5 PROVES it starts nothing. What is neither read as a start nor proven is kind `unread`: `counts=True`, `branch=None`, refused at the limit and, since P19, never reserved. **The price:** a command that only mentions the words and has no proof (`rg -n 'git push' docs`, `grep 'git push' f`, `git commit -m "… git push …"`, `python3 x.py --pr $(gh pr view 7 …)`) is refused at the limit, and below it is admitted with no reservation (P19: the price below the limit is zero). MEASURED on a PROTOTYPE (not the built reader) over 40,051 distinct `Bash` commands of this project's recent session transcripts, 3,325 of which pass P4's early return. With round 7's two proofs and whole-command rule: 785 read as a start, 904 proven, **1,289 `unread`** (38.8% of the 3,325; 3.2% of all). With round 6's proof list it was 805 / 2,025 / 148 (4.5%). Of the 1,141 that moved, 1,121 were proven before and 20 read as a start (a start beside an unread segment now reports the command as unread, which still counts). The cause counts overlap (a command has several): a `git` segment no longer proven, a `python3` segment, a file write, `sed`/`awk`/`sort`/`uniq` in a pipeline. One owner's commands, so a bound on nothing else. **The price rose about ninefold** in commands refused at the limit. **Round 8's first fold over-approximated the trigger and was withdrawn** (P20: 41.5% of all commands `unread`). **P20's literal-spelling trigger, re-measured** (the same prototype and the same 40,051 commands, the trigger swapped, counts only; P4's early return is `has_trigger` itself): `has_trigger` true for 3,078 (round 7: 3,081), 785 read as a start, 904 proven, **1,287 `unread`** (3.2% of ALL commands; round 7: 1,289), 37,075 trigger-free. No command gains the trigger; three lose it, each where a deleted quote or backslash joins a letter to the word (`gh\b` in a `grep` pattern twice, `push's` in heredoc prose once), none a command word. Below the limit it was a null-branch reservation to 600 seconds per command until P19 took the stated alternative: an `unread` start is refused at the limit and reserves NOTHING below it (P6's shape), so the price below the limit is zero and a wrapper-hidden start is unreserved until its run appears | five rounds found a new surface form each round (ten findings; round 5's was a BLOCKER): a reader that must recognise a wrapper to see a start fails OPEN on every wrapper it has not met. Inverted, an unknown wrapper costs a refusal, never an admission. The spec permits it: §5.4 says the hook "reads the text of the outer command" and "when in doubt it counts", and no FAILS IF clause forbids refusing a command that starts nothing; `block-default-branch-push.sh` already refuses shell syntax it cannot read (PR #542) |
| P19 | **An `unread` start is REFUSED AT THE LIMIT and writes NO reservation below it** (P6's shape; coordinator decision 2026-12-04, owner AFK, owner may revisit). Below the limit it is admitted, nothing is written, no `--release` is owed, and a later sibling of the same command does not count it as a provisional reservation (Task 4). At the limit `decide` refuses it like any counted start, with the ordinary refusal text naming `ALLOW_CI_OVER_CAPACITY=1` (Task 5). Under the override it is admitted and still writes nothing. The cost, stated: a real start hidden behind a wrapper (`sudo gh pr create`, `bash -c '…'`, `( cd x && git push … )`) below the limit is unreserved until its run appears, so a second start in the same clone in that window can be admitted; Task 8's "more heavy runs than the limit" line is the lagging check (*Bounds*) | round 7's fold measured `unread` at 1,289 of 3,325 trigger-bearing commands (38.8%) of one owner's corpus (P18); a 600-second null-branch reservation for each would throttle ordinary work, and dev speed is the owner's first priority. It does NOT change the spec's doubt list: §5.1 ("When in doubt it counts") names a pushed commit the hook cannot resolve from the refspec, a fetch that fails, and a `merge-tree` exit other than 0 or 1. Each is a `git push` READ by Task 3's precise reader, never `unread` (an unresolvable refspec: step 4's last sentence, row 11's first command, row 25; a failed fetch or a `merge-tree` exit other than 0 or 1: *How a push is classified* step 4), so each still counts and still reserves. The spec's reservation (§5.2) is for a start the gate reads; a start inside a wrapper or a script is §5.1's and §5.4's stated bound ("It does not see a `git push` or a `gh` call made INSIDE a Python or shell script"), and §5.4's FAILS IF covers the §5.1 commands "typed as the outer command", which `unread` is not |
| P20 | **The trigger is SOUND for every LITERAL spelling of a start word and does not see a command word BUILT at run time** (coordinator decision 2026-12-04, owner AFK, owner may revisit; the soundness is the decision's intent, TESTED on Task 3 row 43's fourteen spellings and row 44's differential fuzz against bash, not proven for every spelling). Before matching, `has_trigger` takes two PAIRING-FREE readings of the text (P21, round 10; round 9's pairing of `$'…'` bodies is deleted): after one shared pre-step that turns every backslash-newline into a join-or-split mark (round 11), A deletes backslashes, single and double quotes and every `$`; B deletes the same quotes and every `$` and decodes every backslash escape wherever it sits (round 9: `$'…'` is QUOTING, so `$'\x67h'` is a literal spelling of `gh`). It lower-cases each reading, and then matches round 7's WORDS (`[A-Za-z0-9_./+-]+`, a `/`-prefixed path reduced to its last part): `gh`, or `git` with a later word `push`. So `g\it push`, `'g'it push`, `"g"h pr create`, `GIT push`, `G\H pr create`, `$'\x67h' pr create` and `$'\147h' pr create` trigger (Task 3 row 43). A word built by an expansion, a brace, a glob or an alias (`G=gi; ${G}t push`, `g{h,} pr create`, `/usr/local/bin/g? pr create`) is NOT seen (Task 3 row 41, *Bounds*); the lagging check is Task 8's "more heavy runs than the limit" line. The whole-command no-execute rule for PROOFS (Task 3 step 5) is unchanged: it decides whether a TRIGGERED command is proven, not whether a command triggers. | The spec bounds the gate as best-effort on the OUTER command text: §4.2 "best-effort with §5.1's bound: `python -c`, a wrapper script or an alias is not seen"; §5.1 "It reads the text of the outer command. It does not see a `git push` or a `gh` call made INSIDE a Python or shell script, behind an alias"; §5.4's FAILS IF covers the §5.1 commands "typed as the outer command". A literal spelling IS the outer command typed, so it must be seen (the round-8 BLOCKER); a word the shell builds is the same "not seen" class as an alias or a wrapper script. **The measured price of each option** (the r7 prototype, NOT the built reader, the same 40,051 distinct commands, counts only; `unread` is what is refused at the limit): round 7's words, 3,081 triggered / 1,289 `unread` (3.2% of all); round 8's over-approximation (substrings plus every `$`, backtick, brace, glob, shell name, `eval`/`source`/`.`, `xargs`, `alias`, `shopt`), 20,207 / 16,635 (41.5%), so about 2 in 5 ordinary commands (`echo $HOME`, `ls *`) refused at the limit, against dev speed, the owner's first priority; P20 with WORDS, 3,078 / 1,287 (3.2%); P20 with case-insensitive SUBSTRINGS of the same spliced text, 5,472 / 2,774 (6.9%), 3.7 points more than words, so words were kept; round 9's `$'…'` decode, re-measured the same way, 3,078 / 1,287 (3.21%), no command gains or loses the trigger (426 of the 40,051 hold `$'`, none an undecodable escape); round 10's two pairing-free readings (P21), the same way, 3,078 / 1,287 (3.21%), no command gains or loses the trigger against round 9's, and no command triggers in reading A alone or in reading B alone; round 11's continuation pre-step and every-`$` deletion, the same way, 3,078 / 1,287 (3.21%), no command gains or loses the trigger against round 10's, and still none triggers in A alone or B alone; round 12's NUL truncation, the same way, 3,078 / 1,287 (3.21%), no command gains or loses the trigger against round 11's (30 of the 40,051 hold an escape that decodes to NUL, at most 7 in one command, none over `NUL_RUNS_LIMIT`; the whole corpus through the new `has_trigger` in 5.9 s) |
| P21 | **The trigger's readings are PAIRING-FREE; the falsifier is bash itself** (coordinator decision 2026-12-04, owner AFK, owner may revisit). **First, ONE PRE-STEP shared by both readings (round 11, F1): every backslash-newline becomes a JOIN-OR-SPLIT mark.** Bash removes a line continuation BEFORE it tokenises, so `g$\⏎'\x68'` is `g$'\x68'`, `gh`; but a backslash that ends a comment, sits inside `'…'` or `$'…'`, or is the second half of `\\` is no continuation (MEASURED, bash 3.2.57: `# x\⏎git push origin feat` runs git, `echo 'a\⏎b'` prints the backslash and the newline, `$'g\⏎h'` runs nothing), and a pairing-free read cannot tell which, so a word is spelled when any run of consecutive pieces between marks spells it. DELETING every pair instead (the coordinator's first form) was MEASURED unsound: it joins `# x\⏎g$'\x69't` into `xgit` (row 43, thirteenth command; the extended fuzz, 11 missed). Round 10 made the mark inside reading B's escape decoder, AFTER the `$` before a quote was deleted, so a continuation between them hid the quote (F1). **At the TOP level no other character is removed before tokenising:** man bash 3.2 (QUOTING) names only this one ("the \<newline> is treated as a line continuation (that is, it is removed from the input stream and effectively ignored)"); `bash -c` cannot carry a NUL; history expansion is off in a non-interactive shell; an alias is P20's bound. **A BACKTICK body is parsed again after a backslash removal of its own (round 13, Claude F1: `` `g$'\\x68' pr create` `` runs gh; round 11's sentence said nothing else is removed, which is false there).** man bash 3.2, *Command Substitution*: "When the old-style backquote form of substitution is used, backslash retains its literal meaning except when followed by `$`, `` ` ``, or `\`." So the body loses the backslash of each `\\`, `` \` `` and `\$` before it is parsed, once per nesting level, and inside double quotes `\"` too (MEASURED, bash 3.2.57: ```x="`\"g\"$'\\x68' pr create`"``` runs gh). **Every other context in the same page was checked:** `$(…)` removes nothing ("all characters between the parentheses make up the command; none are treated specially"; MEASURED: `$(g$'\\x68' pr create)` runs no gh); double quotes ("The backslash retains its special meaning only when followed by one of the following characters: `$`, `` ` ``, `"`, `\`, or <newline>") and an unquoted here-document ("`\` must be used to quote the characters `\`, `$`, and `` ` ``") remove the SAME set, one level, and their text is parsed again only when it is fed to a shell or `eval`, P20's run-time class (MEASURED: `bash -c "g\$'\\x68' pr create"`, `eval` of the same, and an unquoted here-document `g$'\\x68' pr create` fed to `bash` run gh; a quoted here-document does not); the same unescape levels read both. `eval` and `source` re-read text at RUN time and stay P20's bound. **The UNESCAPE LEVELS (round 13), pairing-free:** the whole text is read again with one level removed wherever a pair sits, each `\\`, `` \` ``, `\$` and `\"` replaced by its second character, left to right as bash pairs backslashes (`_UNESC`), and each level goes through every reading below (the pre-step, A, B and the NUL truncations), up to `BT_DEPTH` (6, step 2's nesting cap) levels after the text as typed. Past that, a text that still unescapes and holds a backtick FIRES (fail closed; MEASURED: seven and eight levels deep trigger). Level 0 is the text as typed and the trigger is the OR over levels, so a level can only ADD a trigger, never remove one; no quote is paired, so nothing can mislead it. `\"` is in the set because bash unescapes it inside double-quoted backticks; dropping it was MEASURED unsound (row 44 extended, seed 1111: 36 missed). Corpus: no command gains or loses the trigger (3,078 either way). Then reading A deletes every `\`, `'`, `"` and `$`, one character at a time. Reading B deletes the quotes and every `$`, then decodes EVERY backslash escape, left to right, wherever it sits: `\xHH`, `\NNN` (8 bits), `\uHHHH`, `\UHHHHHHHH` (a value past U+10FFFF or a surrogate keeps its digits), `\cX`, and any other `\X` as X (bash's unquoted reading; the controls `\t` `\n` … of `$'…'` are never a start word's letter, so reading `\t` as t loses nothing and keeps `g$'\x69'\t push`); a backslash before the mark returns the mark. **Every `$` is deleted, not only one before a quote** (round 11): a `$` is no start letter, and a word bash runs beside a `$` it KEEPS is no start (`gh$` is the word `gh$`, `$gh` an expansion), so deleting a `$` can only JOIN pieces, never split one; it replaces the lookahead `\$(?=['"])` that F1 defeated. The reviewer's lookahead over continuations, `\$(?=(?:\\\n)*['"])` (over marks, after the pre-step), also passes every case and fuzz run here, and is NOT kept: the every-`$` rule is simpler and has no lookahead to defeat (MEASURED: no corpus command gains or loses the trigger). **A NUL ends an ANSI-C quoted body (round 12, Codex: `g$'\c@junk'h pr create` runs gh).** Bash 3.2 decodes `$'…'` into a C string, so the first escape that decodes to NUL (`\0`, `\00`, `\000`, `\400`, `\x0`, `\x00`, `\c@`, `` \c` ``, `\c` then a space) ENDS the body: the rest of it, up to its closing quote, is dropped (MEASURED, bash 3.2.57: each of those spellings between `g` and `junk'h` runs `gh`; `$'\u0000'` is not decoded by bash 3.2 and runs nothing, but is read as NUL too, which can only add triggers). Reading B kept the junk. The fix is a UNION, never a replacement: B is also taken with NUL escapes TRUNCATED, where a truncated escape drops itself and the text after it up to the next `'` that is not the second half of a backslash pair (`(?:\\.|[^'\\])*`), or to the end of the text. **It is pairing-free** because it looks only FORWARD from the escape to the next quote character: it never decides which quote OPENED a body, so no earlier comment, heredoc or substitution can shift it. A NUL escape that bash does NOT truncate (in a comment, in `'…'`, `"…"` or unquoted) is still read kept, and since one such escape before a start would otherwise drop the start's own letters up to ITS quote (`# \0⏎g$'\c@x'h`, row 43), each CONTIGUOUS run of the text's NUL escapes is truncated on its own and the rest kept: a start word's own NUL escapes are one such run, since every NUL escape inside a word bash runs as a start sits in a `$'…'` of that word (anywhere else it leaves a backslash or a digit in the word). That is n(n+1)/2 extra readings for n NUL escapes; past `NUL_RUNS_LIMIT` (32) the trigger simply fires (fail closed, inside P14's deadline; the corpus's most is 7). **The escape class is closed by row 45** (top-level `$'…'`; the unescape levels are rows 43 and 44's, row 44 wrapping starts in backticks), not by this argument: every escape form bash 3.2's `$'…'` accepts is decoded by bash and by the plan's decoder and compared, truncation included (1,907 forms; 12 could lose a start letter before this fold, all NUL forms, and 0 after; the 182 remaining mismatches only ADD letters where bash's word holds a backslash, a control character or a quote, so it is no start: `\q` `\x` `\$` and the other unknown escapes bash keeps as written, `\u`/`\U` that bash 3.2 does not decode, `\c\\`, `\'` and `\"`, and the two lines bash refuses). **Linux bash 5, MEASURED by CI (PR #701, row 45 on Ubuntu): 1,907 forms, 137 mismatches, ONE loss, `\Uffffffff`, which bash 5 decodes to NOTHING (`printf %s $'g\Uffffffffh'` printed `gh`), so the fix is a UNION: reading B is also taken, whole and on every truncated run, with each invalid `\u`/`\U` escape (past U+10FFFF, or a surrogate) read as EMPTY, and row 45's model includes that reading.** The trigger fires when either reading spells `gh`, or `git` then `push`. Round 9's lexical scan and plain pairing are DELETED, not kept as a third reading: their only job was soundness, which B carries without pairing, and they are the grammar-dependent part misled in rounds 8, 9 and 10 (measured: deleting them changes no command's trigger in the corpus). Round 9's DOUBT for an undecodable escape is withdrawn: bash keeps such an escape as written (MEASURED, bash 3.2.57: `$'\q'` is `\q`, `$'\x'` is `\x`, `$'\c'` is `\`), so its word holds a backslash and is never a start word; detecting it pairing-free would fire on every `\s` in a `grep` pattern. `echo $'\q'` is now trigger-free (row 41). Reading A is not load-bearing on any case found (corpus: no command triggers in A alone; the fuzz with A dropped: 0 misses at N 2,000, and 0 outside the excluded class under round 11's extended generator, seed 1111), so no mutation names it; it is kept because it costs nothing measured. **Why B can differ from bash only by EXTRA letters** (argued, then tested by row 44, not proven): a word bash runs as a start is g h i t p u s (any case, or a path ending in them) between unquoted separators, each letter literal, `\L`, or a decoded `$'…'` escape, with only empty quotes and continuations between (a continuation may sit ANYWHERE, between a `$` and its quote too, F1: the pre-step marks it first and every `$` is deleted, so neither separates two letters). B deletes the quotes, reads `\L` as L (no start letter opens a numeric escape: `\u` followed by `s` has no hex digit and reads as u), and decodes the same escape to the same letter, because deleting the closing quote lets a greedy decode run on only into a following hex or octal digit, and no start word has one after its first letter (h i t u s h are not in 0-9a-f) nor is a separator one: `$'\u67'` then `h` decodes as `gh` both ways; `$'\u67'a` would differ, but no start word has an `a`. Where a closing quote TRUNCATES bash's escape, bash yields at most a 1-hex-digit (under 0x10) or 2-octal-digit (under 64) value, a control character, never a letter, so that word is not a start and B's longer decode only adds letters. Where B decodes a backslash bash reads literally (inside `'…'`, in a comment, the second half of `\\`), bash's word holds a backslash and is no start; B's decode consumes only hex or octal digits, a `\c`'s one character (a separator becomes a control character, still a boundary), or one character it returns unchanged, so it never removes a start letter or a separator. bash 3.2 does not decode `\u` at all (MEASURED: `$'\u67a'` is printed as written); B does, which only adds letters there. | round 10 was the fifth fix-induced BLOCKER in the classifier (rounds 6–10), and every one of rounds 8–10 had one shape: a read that PAIRS quotes needs bash's grammar (comments, heredocs, nesting) and a grammar it does not track misleads it. Tracking comments would move the hole to heredocs, `$(…)` and `case` patterns. A pairing-free read has no state for a context to mislead. The falsifier is not another hand-picked case: row 44 asks bash which spellings it runs |

---

## File map

| File | Slice | Change |
|---|---|---|
| `scripts/ci-capacity.py` | S1, S1b | NEW: the rule, the reservation, `--hook`, `--ask`, `--release`, `--status`, `--self-test`; S1b adds `--post-hook` |
| `scripts/ci-capacity.json` | S1 | NEW: the resource table |
| `scripts/mutations/ci-capacity.json` | S1, S1b | NEW: the mutation manifest |
| `.claude/hooks/ci-capacity.sh` | S1 | NEW: thin PreToolUse wrapper |
| `.claude/hooks/ci-capacity-post.sh` | S1b | NEW: thin PostToolUse wrapper |
| `.claude/settings.json` | S1, S1b | one PreToolUse entry; S1b one PostToolUse entry |
| `.claude/hooks/run-hook.sh`, `scripts/check-run-hook.py` | S1 | the `ci-capacity*` main-checkout routing (P17); a missing hook keeps the ordinary NOT RUN exit 1 |
| `scripts/batch-ci.py` | S1 | asks before the `batch/` push and once at the start of `land`; releases |
| `scripts/mutations/batch-ci.json` | S1 | entries for the two call sites |
| `scripts/check-stalled-work.py` | S1, S1b | the "more heavy runs than the limit" line; S1b names a cancelled run on an open pull request's head |
| `scripts/mutations/check-stalled-work.json` | S1, S1b | entries for the new line |
| `docs/dev-process.md` | S1 | reword the draft-pull-request line; one pointer row |
| `docs/process-checklists.md` | S1 | the full row for the new check |
| `.github/workflows/ci.yml` | S1, S1b | **[COORDINATOR]** S1: a self-test step; S1b: the `concurrency:` block |
| `scripts/mutations/expected_mutations.py`, `scripts/sweep-growth.jsonl`, `docs/backlog.md` | S1, S1b | **[COORDINATOR]** pins, growth line, status ticks |
| `scripts/sweep-costs.json` and the registries Task 9 names | S1 | the new target's rows |

## Interfaces (fixed here; every task uses these names)

The executor writes the bodies. A later task relies on exactly these names and types.

```python
from typing import Callable, NamedTuple, Optional

Run = Callable[[list], tuple]   # run(argv) -> (rc, stdout, stderr); injected, as in batch-ci.py

class CannotRun(Exception): ...

class WorkflowRun(NamedTuple):
    id: int
    workflow: str        # the workflow's name, e.g. "CI"
    event: str           # "pull_request", "push", "schedule", "workflow_dispatch"
    branch: str          # gh's headBranch
    sha: str             # gh's headSha
    status: str          # anything but "completed" is in flight
    conclusion: str      # "" while in flight
    created: float       # epoch seconds, from createdAt

class OpenPR(NamedTuple):
    number: int
    branch: str          # headRefName
    sha: str             # headRefOid
    base: str            # baseRefName

class Start(NamedTuple):
    kind: str            # "pr-create" "push" "pr-reopen" "pr-ready" "pr-update" "rerun" "api" "batch" "land" "dispatch" "unread" "none"
    branch: Optional[str]
    sha: Optional[str]
    counts: bool         # True: this command starts a heavy run, or it is in doubt
    replaces: frozenset  # run ids this start replaces; empty unless kind == "push"
    run_id: Optional[int] = None   # the run a "rerun" names

class Reservation(NamedTuple):
    id: str
    holder: str
    kind: str
    branch: Optional[str]  # None: identified by release or expiry only (round-1 X1)
    sha: Optional[str]     # the pushed commit, when known
    run_id: Optional[int]  # a rerun's run
    seen: frozenset        # EVERY heavy run id the query returned when it was written, completed or not; never "its own run" (round-2 F3)
    tool_use_id: Optional[str]
    at: float

class Answer(NamedTuple):
    verdict: str         # "ADMIT" "REFUSE" "CANNOT-RUN" "IGNORE"
    lines: tuple         # what is printed: the refusal, the light runs, the queue-rule lines
    reservation: Optional[str]

HEAVY_WORKFLOW = "CI"
RESERVATION_TTL_S = 600
CLOCK_SKEW_S = 60
LOCK_DEADLINE_S = 15
INVOCATION_DEADLINE_S = 40      # below the hook's 60-second timeout (P14)
PR_LIMIT = 1000
OVERRIDE = "ALLOW_CI_OVER_CAPACITY"
IN_FLIGHT_STATUSES = ("queued", "in_progress", "waiting", "requested", "pending")

def load_table(path) -> dict: ...
def is_heavy(r: WorkflowRun) -> bool: ...
def in_flight(runs: list) -> list: ...
def heavy_in_flight(runs: list) -> list: ...
def run_all(run: Run, argvs: list) -> list: ...                # every argv at once, results in argv order (below)
def gh_in_flight(run: Run, limit: int = 100) -> list: ...      # the ONLY completeness source for the heavy count
def gh_recent(run: Run, limit: int = 100) -> list: ...         # adds only: never CannotRun on its size
def gh_runs(run: Run, limit: int = 100) -> list: ...           # gh_in_flight ∪ gh_recent, by id, issued together
def has_trigger(text: str) -> bool: ...                        # P18 (below)
def gh_prs(run: Run, limit: int = PR_LIMIT) -> list: ...
def classify(command: str, cwd: str, prs: list, runs: list, run: Run) -> list: ...   # one Start per start found
def decide(start: Start, runs: list, reservations: list, limit: int) -> str: ...     # "ADMIT" or "REFUSE"
def is_own_run(r: Reservation, run: WorkflowRun) -> bool: ...                         # Task 4's identification rule
def with_reservation(common_dir: str, now: float, fn: Callable) -> object: ...       # holds the flock around fn
def answer(command: str, cwd: str, run: Run, now: float, override: bool) -> Answer: ...
def main(argv=None, run: Run = None, stdin_text: Optional[str] = None, now: Optional[float] = None, out=print) -> int: ...
def overlap_verdict(a: dict, b: dict, samples: list) -> str: ...   # S1b, Task 10 Step 0: "HELD" "OVERLAPPED" "STARVED" "CANCELLED" "INCONCLUSIVE"
```

Two functions (with `has_trigger`'s helpers, P21) are fixed as CODE, because every later rule leans on their exact
behaviour (second Phase 6; both were run, with the cases named in the review document):

```python
import re
from concurrent.futures import ThreadPoolExecutor

# THE PRE-STEP, shared by both readings (P21, round 11). Bash removes a backslash-newline (a line
# continuation) BEFORE it tokenises, so `g$\⏎'\x68'` is `g$'\x68'`, which is `gh`. A backslash that ends a
# comment, sits inside `'…'` or is itself escaped is NOT one (`# x\⏎git push` runs git), and pairing-free
# reading cannot tell which, so every backslash-newline becomes a JOIN-OR-SPLIT mark before either reading:
# a word matches if any run of consecutive pieces between marks spells it.
_CONT = "\\\n"
_MARK = "\ue000"
# Two PAIRING-FREE readings (P20, P21, round 10). Neither pairs a quote, so no comment, heredoc, substitution
# or `case` pattern can mislead it: each looks at one character, or one backslash escape, at a time.
# Reading A deletes every backslash, single and double quote, and EVERY `$` (round 11: a `$` is never a start
# word's letter, and a word bash runs beside a `$` it keeps is no start, so deleting a `$` can only join).
_A = re.compile(r"[\\'\"$]")
# Reading B deletes the quotes and every `$`, then decodes EVERY backslash escape wherever it sits, left to
# right, as ANSI-C quoting would: `\xHH` `\NNN` `\uHHHH` `\UHHHHHHHH` `\cX`, and any other `\X` as X (bash's
# unquoted reading; the controls `\t` `\n` … of `$'…'` are never a start word's letter, so reading them as
# letters loses nothing; a backslash before the mark returns the mark). An escape past U+10FFFF or a
# surrogate keeps its digits.
_QUOTES = re.compile(r"['\"$]")
_ESC = re.compile(r"\\(?:x([0-9A-Fa-f]{1,2})|([0-7]{1,3})|u([0-9A-Fa-f]{1,4})|U([0-9A-Fa-f]{1,8})|c(.)|(.)?)",
                  re.S)
_WORD = re.compile(r"[A-Za-z0-9_./+\ue000-]+")


def _escape(m):
    x, o, u, big, c, one = m.groups()
    if x or o:
        return chr(int(x, 16) if x else int(o, 8) & 0xFF)
    if u or big:
        n = int(u or big, 16)
        return (u or big) if n > 0x10FFFF or 0xD800 <= n <= 0xDFFF else chr(n)
    if c is not None:
        return chr(ord(c) & 0x1F)
    return one or ""


# THE NUL TRUNCATION (P21, round 12). Bash ends an ANSI-C quoted body at the first NUL it decodes (`\0`, `\x00`,
# `\c@`, ...) and drops the rest of that body: `g$'\c@junk'h` is `gh`. Pairing-free, a NUL escape is read BOTH ways:
# kept (reading B) and truncated, where it drops itself and the text after it up to the next `'` that is not part
# of an escape (or the end of the text); it looks only FORWARD to the next quote character and pairs nothing. A
# start word's own NUL escapes are one CONTIGUOUS run of the text's NUL escapes (a NUL escape outside `$'...'`
# keeps a backslash or a digit in its word), so each contiguous run is truncated on its own, the rest kept.
_NUL_TAIL = re.compile(r"(?:\\.|[^'\\])*", re.S)
NUL_RUNS_LIMIT = 32                 # more NUL escapes than this: the trigger fires (fail closed; P14's deadline)


def _nul_spans(text):
    return [(m.start(), _NUL_TAIL.match(text, m.end()).end()) for m in _ESC.finditer(text) if _escape(m) == "\0"]


def _truncated(text, spans):
    """The text once for each contiguous run of `spans`, that run's spans dropped."""
    for i in range(len(spans)):
        for j in range(i, len(spans)):
            out, at = [], 0
            for s, e in spans[i:j + 1]:
                if s >= at:
                    out.append(text[at:s])
                at = max(at, e)
            yield "".join(out) + text[at:]


def _reading_a(text):
    return _A.sub("", text)


def _reading_b(text):
    return _ESC.sub(_escape, _QUOTES.sub("", text))


def _spells(text):
    """`gh`, or `git` with a later `push`, as WORDS of the text, lower-cased, `/`-paths by their last part."""
    found = []                                                   # (word, first piece, last piece) in order
    for w in _WORD.findall(text.lower()):
        pieces = w.split(_MARK)
        for i in range(len(pieces)):
            for j in range(i, len(pieces)):
                found.append(("".join(pieces[i:j + 1]).rsplit("/", 1)[-1], len(found), j))
    if any(p == "gh" for p, _, _ in found):
        return True
    return any(p == "git" and any(q == "push" for q, _, _ in found[k + 1:]) for p, k, _ in found)


# THE UNESCAPE LEVELS (P21, round 13). Inside backticks bash removes the backslash of `\\`, `\``, `\$` (and,
# within double quotes, `\"`) BEFORE it parses the body, so `` `g$'\\x68' pr create` `` runs `g$'\x68'`, `gh`.
# Pairing-free, the WHOLE text is read again with one such level removed wherever a pair sits (left to right, as
# bash pairs backslashes), up to BT_DEPTH levels, each through every reading above. A union: level 0 is the text
# as typed, so a level can only ADD a trigger. Past BT_DEPTH, a text still unescaping that holds a backtick fires.
_UNESC = re.compile(r"\\([\\`$\"])")
BT_DEPTH = 6                        # step 2's nesting cap; deeper is doubt there, a trigger here


def _spelled(text):
    """Either pairing-free reading, or reading B with a NUL run truncated, spells a start (one unescape level)."""
    text = text.replace(_CONT, _MARK)                            # the pre-step, before either reading
    if _spells(_reading_a(text)) or _spells(_reading_b(text)):
        return True
    spans = _nul_spans(text)                                     # round 12: B again, each NUL run truncated
    return len(spans) > NUL_RUNS_LIMIT or any(_spells(_reading_b(t)) for t in _truncated(text, spans))


def has_trigger(text):
    """True when any reading of the text, at any backtick unescape level, SPELLS a CI-start word pair: `gh`,
    or `git` with a later word `push`, in any letter case, wherever it sits (quoted, commented, wrapped,
    nested). A command word BUILT at run time (an expansion, a brace, a glob, an alias) is not spelled, so not
    seen: the spec's best-effort bound."""
    for _ in range(BT_DEPTH + 1):                                # level 0 is the text as typed
        if _spelled(text):
            return True
        nxt = _UNESC.sub(r"\1", text)                           # round 13: one unescape level, everywhere
        if nxt == text:
            return False
        text = nxt
    return "`" in text                                           # still unescaping past BT_DEPTH: fail closed

def run_all(run, argvs):
    """Every argv through `run` at the same time; results in argv order. One failure raises."""
    with ThreadPoolExecutor(max_workers=len(argvs)) as pool:
        return list(pool.map(run, argvs))
```

The `gh` queries, with the field names `gh` version 2.88.1 lists for `--json` (MEASURED 2026-12-04 from
the tool's own field list; none names `mergeable`). **One completeness source per question** (second
Phase 6): the heavy COUNT is complete because of `gh_in_flight` alone; `gh_recent` can only add a run.

- `gh_in_flight` — heavy runs IN FLIGHT, whatever their age (round-4 B1):
  `gh run list --workflow ci.yml --limit 100 --json databaseId,workflowName,event,headBranch,headSha,status,conclusion,createdAt --status <s>`,
  once for each `s` in `IN_FLIGHT_STATUSES` (the values `gh run list --help` lists for `-s, --status`,
  MEASURED 2026-12-04 from gh 2.88.1's help text; that the filter selects by a re-run's CURRENT status is
  RECORDED, not measured). Each answer certifies ITSELF by one rule: fewer than `limit` rows is the whole
  set (`gh` pages internally up to `--limit`); exactly `limit` rows is CANNOT RUN naming the status and the
  limit, whatever the rows say. A failed status query is CANNOT RUN: a partial union is never returned.
  (Only `CI` runs can be heavy, so the filter is `--workflow ci.yml`, round-3 C5. `gh run list --help` lists
  `-w, --workflow`; that it accepts the FILE name is RECORDED from `gh`'s documentation, not measured:
  Task 9 Step 7's live check is where a wrong filter shows, as a missing refusal.)
- `gh_recent` — the same command with no `--status`: the newest 100 `CI` runs, completed or not. It serves
  three things and decides none of them alone: the id of a completed run a `gh run rerun` names (Task 3),
  the `seen` set of a reservation (Task 4), and a run whose status word is not among the five. **Its row
  count is never tested**: 100 rows with the last one in flight is a valid answer (round 3's rule, which
  round-5 R5-4 showed to be redundant and able to hold the gate at CANNOT RUN for as long as one old run
  stays in flight, is deleted).
- `gh_runs` returns the union of the two, by `databaseId` (a run in both is one run), and issues all six
  queries together through `run_all`. ⚠ Stated bound: a run in an in-flight status NOT among the five (a
  new GitHub status word) is counted only while it is among the recent 100. ⚠ There is no single query
  with a checkable total: `gh run list` takes one `--status`, and GitHub's REST runs endpoint, which does
  return a `total_count`, also filters by one status (RECORDED from the documentation, not measured: this
  review made no network call). Five self-certifying answers are the smallest complete set found.
- **Cost.** The gate path makes eight `gh` calls (five status, one recent, the light list, the open pull
  requests) and one `git fetch`. The six of `gh_runs` run at once, so their wall time is about the slowest
  ONE (ESTIMATE for real `gh`; MEASURED only with stand-in children: five 1-second children through the
  real `Budget.call` returned in about 1 second). All of it is inside `INVOCATION_DEADLINE_S` (P14), so a
  slow `gh` is CANNOT RUN, never a hook timeout. Whether GitHub throttles six simultaneous list calls is
  NOT MEASURED; a throttled call is a non-zero rc, which is CANNOT RUN.
- light runs, for Task 6's lines and `--status` only: `gh_recent`'s command without `--workflow`. A list that may
  be truncated here adds the line `light runs: the list may be incomplete`; it is never CANNOT RUN and never
  changes a verdict
- pull requests: `gh pr list --state open --limit 1000 --json number,headRefName,headRefOid,baseRefName`
  (`gh` pages internally up to `--limit`; exactly 1000 rows is CANNOT RUN, round-1 X5/L2)

The resource table, `scripts/ci-capacity.json`:

```json
{
  "schema": 1,
  "runner_slots": {"value": 20, "source": "RECORDED, ci.yml (PR #445)"},
  "heavy_jobs_per_heavy_run": {"value": 39, "source": "MEASURED, ci.yml: verify + 38 shards"},
  "heavy_runs_in_flight": {"limit": 1, "source": "a decision, spec section 9 Q1"},
  "not_limited": [
    {"what": "a push to master", "jobs": 2, "source": "MEASURED, the two workflow files"},
    {"what": "the nightly sweep", "jobs_at_once": 12, "source": "MEASURED, ci.yml max-parallel"},
    {"what": "a strace-measure run", "jobs": 6, "source": "MEASURED, strace-measure.yml"}
  ]
}
```

## The standard per-task footer

Every task ends with these, in this order. A task's own steps come before them.

- [ ] Run `python3 scripts/ci-capacity.py --self-test` (and the self-test of every other script the task
      touched). Read the rc as its own command, never after a pipe. Expected: rc 0 and the count in the docstring.
- [ ] Run each new manifest entry locally: `python3 scripts/check-plan-code.py --mutate . --only <script>`.
      Expected: every entry goes red via the case it names. Do not pass `--allow-long-local`.
- [ ] Commit with `git commit -F <file>`, naming explicit paths.
- [ ] Report as FINAL TEXT: the sha, the self-test count, each rc. Do not wait on CI.

---

# Slice S1 — the capacity gate

## Task 1: The resource table and the count

**Files:** Create `scripts/ci-capacity.py`, `scripts/ci-capacity.json`, `scripts/mutations/ci-capacity.json`.

**Produces:** `load_table`, `WorkflowRun`, `is_heavy`, `in_flight`, `heavy_in_flight`, `decide` for a `Start`
with an empty `replaces`, `--self-test`, and the script's docstring (purpose, the §5.4 bound, the exit codes,
`--self-test  # N cases`).

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | A pull-request run of `CI` is heavy | `event="pull_request"`, `workflow="CI"` | `is_heavy` is True |
| 2 | A batch push is heavy; a master push is not | `event="push"`, branch `batch/x` and then `master` | True, then False |
| 3 | Another workflow's pull-request run is light | `workflow="strace-measure"`, `event="pull_request"` | False |
| 4 | Any status but `completed` is in flight | statuses `queued`, `in_progress`, `waiting`, `requested`, `pending`, `brand-new-word`, `completed` | the first six are in flight; `completed` is not |
| 5 | Below the limit a counted start is admitted | no heavy run, no reservation, limit 1 | `decide` returns `ADMIT` |
| 6 | At the limit a counted start is refused | one heavy run in flight | `REFUSE` |
| 7 | A pull-request run and a batch run are not both admitted | a batch run in flight, a `pr-create` start; then the reverse | `REFUSE` both ways |
| 8 | A start that does not count is admitted at the limit | `counts=False`, one heavy run in flight | `ADMIT` |
| 9 | The table's 39 equals the workflow | read `ci.yml`: one `verify` job plus the shard list's length | equals `heavy_jobs_per_heavy_run`; the case fails when the list changes |
| 10 | The table's 12 and 6 equal the workflows | `max-parallel` in `ci.yml`; the shard list in `strace-measure.yml` | equal |
| 11 | A workflow gains a `types:` line | a fixture workflow text with `types: [ready_for_review]` under `pull_request` | the scan reports it; the repository's own three workflow files report none |
| 12 | `ci.yml` gains a dispatch trigger | fixture text with `workflow_dispatch:` under `on:` of the `CI` workflow | the scan reports it; the real `ci.yml` reports none |
| 13 | A table with a missing key or a limit below 1 | fixture JSON | `CannotRun`, naming the key |

- [ ] **Step 1: Write the failing cases.** Add the self-test harness (the `case(name, got, want)` shape of
      `scripts/check-agent-long-call.py`) and rows 1–13 as cases. Rows 9–12 read the workflow files as TEXT by
      a line scan, as `scripts/check-python-pin.py` does (PyYAML is not installed).
- [ ] **Step 2: Run** `python3 scripts/ci-capacity.py --self-test`. Expected: rc 1, every case failing on a
      missing name.
- [ ] **Step 3: Implement** `load_table`, `is_heavy`, `in_flight`, `heavy_in_flight`, `decide` and the two
      workflow scans. Write `scripts/ci-capacity.json` exactly as in *Interfaces*.
- [ ] **Step 4: Run the self-test.** Expected: rc 0.
- [ ] **Step 5: Manifest.** Add to `scripts/mutations/ci-capacity.json`:

| Edit (the logic change; the executor fixes the exact strings) | Case that must go red |
|---|---|
| `is_heavy` accepts any workflow name | row 3 |
| `is_heavy` drops the `batch/` prefix test (every push is heavy) | row 2 |
| `in_flight` tests `status == "in_progress"` instead of `!= "completed"` | row 4 |
| `decide` compares with `>` instead of `>=` | row 6 |
| `decide` counts only runs whose event equals the start's kind | row 7 |
| the 39 check reads the table's own value on both sides | row 9 |

- [ ] The standard per-task footer.

## Task 2: Reading GitHub, and CANNOT RUN

**Files:** Modify `scripts/ci-capacity.py`, `scripts/mutations/ci-capacity.json`.

**Consumes:** Task 1. **Produces:** `run_all`, `gh_in_flight`, `gh_recent`, `gh_runs`, `gh_prs`, `CannotRun`,
`--status`, the default `Run` (a
subprocess runner that kills its process group at the invocation deadline (`INVOCATION_DEADLINE_S`, P14), the
pattern of `Budget` in `scripts/check-stalled-work.py`).

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Rows become `WorkflowRun`s | a fake `run` returning two JSON rows | two values, fields mapped as in *Interfaces* |
| 2 | `gh` exits non-zero | fake rc 1, stderr "HTTP 502" | `CannotRun` |
| 3 | `gh` prints something that is not a JSON list | fake stdout `{}` and then `not json` | `CannotRun` both times |
| 4 | `gh` is missing or the deadline passes | fake raising `FileNotFoundError`; a real child that sleeps past a 1-second test deadline | `CannotRun`; the sleeping child is dead afterwards |
| 5 | The recent answer adds and never certifies (second Phase 6, R5-4) | the recent query returns exactly `limit` rows, the LAST one in flight (run 7), and the `--status in_progress` query returns run 7 too; the other four return `[]` | no `CannotRun`; `heavy_in_flight` holds run 7 exactly ONCE (the union is by `databaseId`) |
| 6 | `--status` prints the count and each run in flight | one heavy and one light run in flight | rc 0; one line each, the heavy one marked; the limit printed |
| 7 | `--status` cannot run | fake rc 1 | rc 2; the text contains `CANNOT RUN` and `NOT RUN` |
| 8 | Neither query names `mergeable` | the argv each function builds | no element contains `mergeable` |
| 9 | A row missing a field | a row without `status` | `CannotRun`, never a default |
| 10 | The open-PR answer may be truncated | `gh_prs` given exactly `PR_LIMIT` rows, none of them the target branch; the same at `PR_LIMIT - 1` rows | `CannotRun` naming the limit; then a list (round-1 X5: a target beyond the returned page never reads as "no pull request") |
| 11 | Empty or whitespace stdout from either query | fake rc 0, stdout `""`, then `"\n"` | `CannotRun` each time; stdout `[]` is a valid empty list |
| 12 | The heavy count does not depend on other workflows' rows (round-3 C5) | every argv `gh_runs` builds; then a fake whose unfiltered list holds 100 completed `Schema gates` rows and whose `ci.yml` list holds one `CI` pull-request run in flight | each of the six argvs holds `--workflow` and `ci.yml`; `in_flight` returns that one run |
| 13 | A truncated LIGHT list is advice | the unfiltered query returns exactly `limit` rows, the last not completed | no `CannotRun`; the lines hold `light runs: the list may be incomplete` |
| 14 | An in-flight re-run behind 100 newer completed runs is counted (round-4 B1) | a fake `run` answering by argv: the recent `ci.yml` query returns 100 completed `CI` pull-request runs, all created after run 7; the `--status in_progress` query returns run 7 (a `CI` pull-request run, `in_progress`, created before all 100); the other four status queries return `[]`; then `decide` for a `pr-create` at limit 1 | `heavy_in_flight` holds run 7; `decide` returns `REFUSE`. The argv list holds one `--status` query for each of the five statuses |
| 15 | A full in-flight status answer is truncation | the `--status queued` query returns exactly `limit` rows, every one `queued`; then `limit - 1` rows | `CannotRun` naming `queued` and the limit; then a list |
| 16 | The six queries are in flight together (second Phase 6, R5-3) | a fake `run` that waits on a `threading.Barrier(6, timeout=5)` before answering: it is released only when all six calls wait at once | `gh_runs` returns; the six argvs are the five statuses and the one with no `--status` |
| 17 | One failed status query fails the whole answer | the `--status waiting` query returns rc 1; the other five answer | `CannotRun`, never the union of the five that answered |

- [ ] **Step 1: Write rows 1–17 as failing cases.** `main` is driven with `run=` and `out=` injected.
      `run_all` and `has_trigger` are copied from *Interfaces* as written.
- [ ] **Step 2: Run the self-test.** Expected: rc 1 on the new cases only.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the self-test.** Expected: rc 0.
- [ ] **Step 5: Manifest.**

| Edit | Case |
|---|---|
| `gh_runs` returns `[]` when rc is non-zero | row 2 |
| the union keeps a run once per answer that holds it (no de-duplication by `databaseId`) | row 5 |
| a full recent answer whose last row is in flight raises `CannotRun` (round 3's rule restored) | row 5 |
| `--status` returns 0 on `CannotRun` | row 7 |
| a missing `status` defaults to `"completed"` | row 9 |
| the open-PR truncation test is removed | row 10 |
| empty stdout is parsed as `[]` | row 11 |
| the heavy query drops `--workflow ci.yml` | row 12 |
| a truncated light list returns `CannotRun` | row 13 |
| the five in-flight status queries are dropped (heavy runs come only from the recent 100) | row 14 |
| the truncation test on a status answer is removed (exactly `limit` rows is accepted) | row 15 |
| the six queries are issued one after another | row 16 |
| a status query that fails is skipped | row 17 |

- [ ] The standard per-task footer.

## Task 3: Which commands start a run, and whether a push does

**Files:** Modify `scripts/ci-capacity.py`, `scripts/mutations/ci-capacity.json`.

**Consumes:** Tasks 1–2. **Produces:** `Start`, `classify`, and `decide` for a push with a non-empty
`replaces`.

**How a command is read** (round-1 H1, H2, H3, L6; INVERTED by the second Phase 6, P18).

The reader does not have to recognise a wrapper to see a start. Text that spells a start COUNTS unless it is
proven to start nothing, so a form nobody listed costs a refusal, never an admission.

1. **Heredocs.** A body runs from a `<<[-]['"]?WORD` operator to the line that is exactly `WORD` (with `<<-`,
   after leading tabs). The body is part of the TEXT of the segment that holds its operator (step 3 reads
   it), and is never split into segments itself. One exception: when that segment's command word is
   `python3`, `python`, `node`, `ruby` or `perl`, the body is a script in another language, which is §5.4's
   stated bound, and is not read. A heredoc whose terminator never appears is doubt when the whole text
   holds a trigger.
2. **Segments.** The rest is split on `&&`, `||`, `;`, `|`, `&` and NEWLINE outside quotes and outside
   substitutions (a backslash-newline joins lines). A substitution is `$(…)`, backticks, `<(…)` or `>(…)`,
   inside double quotes too. Each substitution body is read as a command of its own by these same steps;
   a start the reader finds there is recorded as doubt (`branch=None`), since its directory and its moment
   are not the outer command's. A segment's TEXT includes its substitution bodies and its heredoc body.
   A segment that holds an unquoted parenthesis outside a substitution (a subshell, a function body, a
   `case` arm) is not read by steps 4 and 5: it is unread when it holds a trigger (step 6), since its
   directory and its grouping are not what the words alone say.
   Unbalanced quotes or substitutions, or nesting deeper than six, is doubt when the text holds a trigger.
3. **The trigger** (P20, P21: meant to be sound for every LITERAL spelling, tested on rows 43 and 44; a word built at
   run time is not seen).
   `has_trigger(text)` of *Interfaces* first turns every backslash-newline into a join-or-split mark (P21's
   PRE-STEP, round 11: bash removes a continuation before it tokenises, but not after a comment, inside
   `'…'` or after `\\`), then takes two PAIRING-FREE readings of the text (P21, round 10): no
   quote is paired, so no comment, heredoc body, substitution or `case` pattern can mislead either. Reading A
   deletes every backslash, single and double quote and every `$`. Reading B deletes the
   same quotes and every `$`, then decodes EVERY backslash escape wherever it sits, as ANSI-C quoting would
   (round 9: `$'…'` is QUOTING, decoded when bash reads the line): `\xHH` (one or two hex digits),
   `\NNN` (one to three octal digits, kept to 8 bits as bash 3.2 does: `\547` is `g`), `\uHHHH`,
   `\UHHHHHHHH`, `\cX`, and any other `\X` as X (so `\t` is t, bash's unquoted reading). A word is
   spelled when any run of consecutive pieces between the pre-step's marks spells it. An escape bash
   cannot decode is no longer doubt (P21: bash keeps it as written, so its word holds a backslash).
   Reading B is also taken once for each contiguous run of the text's NUL-producing escapes with that run
   TRUNCATED (P21, round 12: bash ends an ANSI-C quoted body at its first NUL, so `g$'\c@junk'h` is `gh`):
   each escape of the run drops itself and the text after it up to the next `'` not escaped (or the end).
   Every reading is taken again at each UNESCAPE LEVEL (P21, round 13: a backtick body loses the backslash of
   `\\`, `` \` `` and `\$` before bash parses it, so `` `g$'\\x68' pr create` `` is `gh`): the whole text
   with each `\\`, `` \` ``, `\$` and `\"` replaced by its second character, up to six levels; past six, a
   text that still unescapes and holds a backtick triggers.
   It then lower-cases each reading and reads its WORDS, maximal runs of `[A-Za-z0-9_./+-]`, each reduced to
   its last `/` part: the word `gh` (so `/usr/local/bin/gh` too), or a word `git` with a later word that is
   exactly `push`. So `g\it push`, `g\h pr create`, `'g'it push`, `"g"h pr create`, `g''h pr create`, a
   backslash-newline inside `git`, `GIT push`, `G\H pr create`, `$'\x67h' pr create`, `$'\147h' pr create`
   `$'\x67it' pu$'\x73'h`, `# $'⏎g$'\x68' pr create`, `# x\⏎g$'\x69't push`, `g$'\x69'\t push`,
   `g$\⏎'\x68' pr create`, `git pu$\⏎'\x73'h`, `` `g$'\\x68' pr create` `` and
   ``` echo `echo \`g$'\\\\x68' pr create\`` ``` all trigger (row 43; round 8's BLOCKER was the first two, where round 7's words split on the backslash;
   round 9's was the three `$'…'` spellings; round 10's was the comment that misled the pairing), and row
   44 checks the trigger against bash itself on 2,000 generated spellings and on 3,003 more from the
   extended generator, backtick-wrapped ones included (round 13). Case-insensitive because on this
   machine's case-insensitive file system `GIT --version` and `GH --version` run git and gh (MEASURED,
   round 8). A segment whose text has no trigger is NOT a start and nothing more is asked of it: `ls -la`,
   `npm test`, `python3 scripts/check-docs.py`, `python3 foo.py --push`, `hub pull-request`, `echo $HOME`,
   `ls *`, `git checkout gh-pages`, `echo high`, `echo $'\q'` (row 41).
   **Not seen, by the spec's bound** (P20): a command word BUILT at run time, by a parameter or command
   expansion (`G=gi; ${G}t push`, `$(printf gh) pr create`, an expansion's default `${x:-gh} pr create`, an
   empty positional before a literal `$1gh`; round 13 F3), a brace (`g{h,}`), a glob
   (`/usr/local/bin/g?`), an alias, git resolving a subcommand at run time (`help.autocorrect`, a git alias, a
   `git-*` program on its exec-path: *Bounds*), or text fed to a shell, `eval` or `source` that the line does not spell.
   It is the spec's "not seen" class, like an alias or a wrapper script (§4.2 "best-effort with §5.1's
   bound: `python -c`, a wrapper script or an alias is not seen"; §5.4's FAILS IF names commands "typed
   as the outer command"); the lagging check is Task 8's "more heavy runs than the limit" line (*Bounds*).
   Round 8's first fold triggered on every such builder and measured `unread` at 41.5% of all commands
   (P20). Where such a command ALSO spells `gh` or `git` … `push` (`X=$(gh api x); $X`, `bash -c 'gh pr
   create'`), it triggers, and step 5's whole-command rule still refuses it a proof.
4. **The precise reader** gives a triggered segment a resolved `Start`. It skips only PLAIN leading words:
   `NAME=value`, `env` followed by `NAME=value` words, `command`, `nohup`, `nice`, `time`,
   `timeout DURATION` (digits, with an optional `s`, `m`, `h` or `d`), and the shell words `if then elif else
   while until do ! {`. **No option of any wrapper is read** (round 4's `env` option table and `timeout`'s
   and `nice`'s flags are removed): a wrapper with an option, like any wrapper not listed, leaves the
   segment unread, and step 6 counts it. A leading `cd <dir>` segment and `git -C <dir>` change the
   directory the rest is resolved in; for a push, `git -c k=v` and `--git-dir=…`/`--work-tree=…` are git
   global options, skipped (a `--git-dir` the reader cannot resolve is doubt).
   What is left is a START only when its argv is `git [global options] push …`, `gh pr <sub>`,
   `gh run <sub>`, `gh workflow <sub>`, `gh api …` or `gh repo sync …`. `gh pr|run|workflow` subcommands
   are read through an explicit NON-STARTING allowlist — `gh pr`: `view list checks diff status merge
   comment close edit review checkout develop lock unlock`; `gh run`: `view list watch download cancel
   delete`; `gh workflow`: `view list enable disable` — and the starting ones below; ANY other subcommand
   counts with `branch=None`. `gh api` counts (`kind="api"`, `branch=None`) when its method is not GET
   (`-X`/`--method` other than GET, or `-f`/`-F`/`--field`/`--raw-field`/`--input` without `-X GET`), except
   a path ending in `/merge` (a merge is never a start); a GET is a read.
   **`gh` options before the subcommand** (round-2 F4). Between `gh` and its command word, and between
   `pr|run|workflow` and its subcommand, the reader skips `-R X`, `--repo X` and `--repo=X`. Any OTHER word
   beginning with `-` in either position, or a `gh` whose command word cannot be found, is doubt: `counts=True`,
   `branch=None`. (`gh --version` and `gh --help` alone hold no command word and are doubt too: they cost one
   refusal at the limit, never a missed start.)
   **`gh repo sync`** (round-3 C7) with `-b <branch>` or `--branch <branch>` updates a branch on the server,
   a `synchronize` when that branch heads an open pull request (RECORDED from `gh`'s documentation, not
   measured). It is read like `gh pr update-branch`: kind `pr-update`, `counts=True`, `branch` from the flag,
   `replaces` empty. `gh repo sync` with no branch flag is doubt.
   A `git push` whose refspec or directory cannot be resolved (a `$VAR`, a glob, `--all`, `--mirror`, an
   unresolvable `--git-dir`) is doubt: `counts=True`, `branch=None`.
5. **The proofs (round 7: the second Phase 6's stop condition, executed).** Failure (1) of that review fired
   twice through the proof list (round 6's `git grep -O<cmd>`, round 7's F1 and F2), so the list is cut to
   `gh`'s own allowlist and `batch-ci.py` alone. A triggered segment that step 4 did not read as a start is
   NOT a start only when ONE of these two holds AND the whole-command rule below holds. The list is closed:
   an entry is added only with a row, and only for a command that executes nothing it is given.
   - **(a) a read-only `gh`.** The command word is `gh`; after `-R X`/`--repo X`/`--repo=X` (step 4's
     skip), the command and subcommand are one of the pairs below, and every option is in that pair's
     CLOSED set (`--opt=value` and an attached short value allowed; `--` ends the options; ANY other option,
     an unknown pair, an alias or an extension: not proven). Sets read from `gh <sub> --help` of gh 2.88.1.
     `J` = `--json -q --jq -t --template` (a jq filter or a Go template formats output; neither runs a
     command).
     `pr view` `-c --comments J`; `pr list` `-d --draft --app -a --assignee -A --author -B --base -H --head
     -l --label -L --limit -S --search -s --state J`; `pr checks` `--fail-fast --required --watch -i
     --interval J`; `pr diff` `--name-only --patch --color -e --exclude`; `pr status` `-c --conflict-status
     J`; `run list` `-a --all -b --branch -c --commit --created -e --event -L --limit -s --status -u --user
     -w --workflow J`; `run view` `--exit-status --log --log-failed -v --verbose -a --attempt -j --job J`;
     `run watch` `--compact --exit-status -i --interval`; `issue view` `-c --comments J`; `issue list`
     `--app -a --assignee -A --author -l --label -L --limit --mention -m --milestone -S --search -s --state
     J`; `repo view` `-b --branch J`; `api` `-i --include --paginate --slurp --silent --verbose -H --header
     --hostname -q --jq -t --template -p --preview` (so a GET with no method flag, no `-f -F --field
     --raw-field --input`, no `--cache`); and two that WRITE but are listed on purpose: `pr merge` `-s
     --squash -m --merge -r --rebase -d --delete-branch --auto --disable-auto --admin --match-head-commit -t
     --subject -b --body -F --body-file -A --author-email` (§5.2: a merge is never refused; its body text is
     stored on the server and executed by nothing here) and `run cancel` (no option; it frees capacity).
     EXCLUDED, each because it stores or sends text or runs a configured program: `pr|issue create`,
     `comment`, `edit`, `review`, `close`, `gist`, `release`, `config`, `repo clone` (`--upload-pack=<cmd>`),
     `--web` (a configured browser), `api` with `-X`/`--method` (even `-X GET`: a closed set is cheaper
     than reading a method) or a field flag.
   - **(d) `batch-ci.py` without `--push`.** `python3` or `python` followed by a path ending
     `scripts/batch-ci.py`, then nothing, or `plan` with no option but `--exclude X`, or `status <branch>`
     with no option, or `land <branch>` with no option but `--land`. Options are matched EXACTLY: argparse
     accepts an abbreviation, so `--pu` is `--push` and is not proven. (Letters a and d are kept from
     round 6 so rows and mutations keep their names; b, c and e are REMOVED.)

   **The whole-command rule (F1's class, closed by scope).** A proof holds only when NO segment of the
   whole command line (every segment step 2 makes, across `;` `&&` `||` `|` `&` and newlines, and every
   segment of every substitution body at every depth) can execute text. Every segment must be ONE of:
   a shape of (a) or (d); a trigger-free INERT shape (`cd pwd sleep date true echo cat head tail wc cut grep
   egrep fgrep jq ls`, the shell words `done fi }`, `printf` with no option, `[`/`test` whose words starting
   with `-` are among `-z -n -eq -ne -lt -le -gt -ge -f -d -e -s`, a `for … in …` header, or `NAME=value`
   words alone); and in addition no segment anywhere:
   - is a shell or an interpreter, or any command word not in the inert list (`sh bash zsh eval source .
     xargs exec python -c node -e perl -e` and every other program: the list is CLOSED, so an executor
     nobody named is unproven, which is round 6's lesson);
   - has a command word that is itself an expansion (`$X`, `$(…)`, backticks);
   - writes a file (a redirect `>`, `>>`, `>|`, `N>` or `&>` whose target is not `/dev/null` or `&N`; a
     heredoc into a file; `tee`);
   - carries an ENVIRONMENT (a `NAME=value` or `env` among the words step 4 skipped before a command:
     `GH_PAGER=sh gh pr view 7`, F2's `GIT_EDITOR=sh git commit --amend`);
   - holds an unquoted parenthesis outside a substitution (step 2).
   When the rule fails, every triggered segment that is not a start of step 4 is `unread` (step 6).
   F1 (`git commit … -m '<push text>' && git log -1 --format=%s | sh`) counts twice over: `git commit` is
   no longer proven, and `sh` breaks the rule. F2 counts the same way (`git commit` unproven; an
   environment on the second segment). Rows 38–42 hold them.

   **The round-7 audit question, for every entry and every future one** (F3): can this command run text it
   is given, or text something else stored, through (1) an OPTION, (2) the ENVIRONMENT (`GH_PAGER`,
   `GIT_EDITOR`, `PAGER`, `BROWSER`), (3) a HOOK, editor, pager or configured program, or (4) DURABLE STATE
   a later segment or a later command reads (a commit message, a file, a config value)? The answers for
   the two entries: (a) the options are closed and exclude `--web`, `--editor` and every field and method
   flag; an environment is refused by the rule; `gh` runs a configured pager on a terminal, which the hook's
   commands do not have (RECORDED from gh's documentation, not measured), and `gh config`, which would set
   one, is excluded; `pr merge` stores its body on the server, where nothing here executes it. (d) its
   argparse has no option that runs a given command (read from `scripts/batch-ci.py`), and `--push` is the
   only one that starts anything. Durable state written by ANOTHER command is out of reach of any
   per-command proof; the rule refuses the executor in the same command, and an executor in a later
   command is that command's own segment, read on its own (*Bounds*).
6. **Unread counts.** A triggered segment that is neither a start of step 4 nor proven by step 5 yields one
   `Start` with kind `unread`: `counts=True`, `branch=None`, `sha=None`, `replaces` empty. `sudo gh pr
   create`, `timeout -k 5 60 gh pr create`, `bash -c 'gh pr create'`, `sh -c 'git push origin feat'`
   (round-5 R5-1), `xargs git push`, `env -u FOO gh pr create`, `( cd x; git push )`. It is refused at the
   limit and writes NO reservation below it (P19; Task 4, Task 5 row 30).
7. Several refspecs in one push yield one `Start` each.

**How a push is classified** (§5.1). For `git push [flags] [<remote> [<refspec>…]]`:
1. Target branch and pushed commit come from the refspec (`src:dst`, a bare name, `HEAD`), or, with no
   refspec, from the current branch and its upstream. A delete (`:dst`, `--delete`) and a tag start nothing.
2. Target is the default branch: `counts=False` (2 jobs, never refused). Target under `batch/`: counts (P5).
3. No open pull request has that branch as its head: `counts=False`. A pull request whose base is not listed
   by `ci.yml`'s `pull_request: branches:` filter (read by the same line scan as Task 1 rows 9–12; a scan that
   finds no filter, or cannot parse it, counts every base) starts no `CI` run: `counts=False` (round-1 L1).
4. Exactly one does: `git fetch origin <base>`, then `git merge-tree --write-tree origin/<base> <sha>`.
   Exit 0 counts; exit 1 does not; a failed fetch or any other exit counts.
5. `replaces` is the ids of the `CI` runs in flight with event `pull_request` whose branch is that head.
   When two open pull requests share the head, `replaces` is empty and the push counts.

`decide` for a push at the limit: `ADMIT` only when every heavy run in flight is in `replaces` and there is NO
live reservation, on any branch (round-1 X2). A reservation for the same branch is a start not yet resolved;
the second push waits until the first one's run is identified (then it is in `replaces`) or the reservation
is released or expires. Below the limit `decide` counts heavy runs plus live reservations, as before.

`gh pr update-branch <n>` is a server-side merge of the base into the head, a `synchronize`: kind `pr-update`,
`branch` = that pull request's head, `counts=True`, `replaces` empty (doubt: the spec's exception is for a
push, and this plan does not widen it).

**Where a `gh pr` start gets its `branch` and `sha`** (round-3 C4). A start with `branch=None` holds its
reservation to 600 seconds (Task 4; an `unread` start holds none, P19), so `None` is for doubt only, never a default:
- `pr-create`: the value of `--head` or `-H` (an `owner:branch` value gives `branch`); with neither, the
  current branch of the command's directory. `sha` is that branch's local tip.
- `pr-ready <n>` and `pr-update <n>`: the head of pull request `<n>` in the open-PR query; with no argument,
  the current branch.
- `pr-reopen <n>` names a CLOSED pull request, which the open-PR query does not hold: it is doubt
  (`branch=None`) unless its argument is a branch name. Its reservation therefore ends by release or at 600
  seconds: a stated cost, chosen over a third `gh` query.
- Anything that cannot be resolved (a detached HEAD, a number the query lacks, a URL): doubt, `branch=None`.

**Enumerated Behaviors** (fixtures are real repositories in a temporary directory with a local bare `origin`;
`gh` is the fake `run`)

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | `gh pr create` counts, draft or not | `gh pr create --draft --fill`, then without `--draft` | one `Start`, kind `pr-create`, `counts=True`, both times |
| 2 | `gh pr reopen`, `gh pr ready`, `gh run rerun` of a heavy run count | each command; the rerun's id names a completed `CI` pull-request run | kinds `pr-reopen`, `pr-ready`, `rerun`; `counts=True` |
| 3 | A rerun of a light run, and `gh workflow run`, do not count | a rerun id of a `Schema gates` run; `gh workflow run strace-measure.yml` | `counts=False`; kind `dispatch` for the second |
| 4 | A rerun whose id is not in the list | an unknown id | `counts=True` |
| 5 | A push whose commit merges cleanly with the base | open pull request for `feat`; the pushed commit merges cleanly | `counts=True`; `replaces` holds that pull request's own run |
| 6 | A push whose commit still conflicts with the base | same, the pushed commit conflicts with `origin/master` | `counts=False` |
| 7 | A merge commit that resolves the conflict | the pull request was conflicting before; the pushed merge commit is clean | `counts=True`, exactly as row 5 |
| 8 | One branch, two open pull requests | two fake pull-request rows with the same head | `counts=True`, `replaces` empty |
| 9 | The directory comes from `cd` or `-C` | `cd <fixture> && git push origin HEAD:refs/heads/feat`; `git -C <fixture> push origin feat`, run from another cwd | the same `Start` as row 5 |
| 10 | Two starts in one command | `git push origin feat && gh pr create --fill` | two `Start`s |
| 11 | A push the reader cannot resolve | `git push origin "$BR"`; `(cd x; git push)`; `` `git push` `` | `counts=True`, `branch=None` |
| 12 | The override prefix does not hide the command | `ALLOW_CI_OVER_CAPACITY=1 git push origin feat` | the same `Start` as row 5 |
| 13 | A push to a branch with no pull request, to the default branch, a delete, a tag | four commands | `counts=False` each |
| 14 | A push to `batch/x` typed directly | `git push origin batch/x` | kind `batch`, `counts=True` |
| 15 | The fetch fails, or `merge-tree` exits 2 | `origin` removed; a fake `run` giving rc 2 for `merge-tree` | `counts=True` both times |
| 16 | The answer ignores `mergeable` | row 5's and row 7's fake rows carrying `"mergeable": "CONFLICTING"`, `"UNKNOWN"`, `"MERGEABLE"` in turn | three identical `Start`s each |
| 17 | The own-run exception | limit 1; the only heavy run in flight is in `replaces` | `decide` returns `ADMIT` |
| 18 | The exception is exact | same push; another pull request's run, then a batch run, also in flight | `REFUSE` both times |
| 19 | A merge is never a start | `gh pr merge 12 --squash`, `python3 scripts/batch-ci.py land …` | no `Start` |
| 20 | A command with none of the words | `ls -la`, `git status` | no `Start`, and `run` was never called |
| 21 | A push on a later line | `git add x⏎git push origin feat` (a real newline) | the push `Start` of row 5 |
| 22 | A heredoc body is part of its segment's text, and no text tool proves it (round 7) | `cat <<'EOF'⏎git push origin feat⏎EOF`; then the same followed by a line `git push origin feat`; then `bash <<'EOF'⏎git push origin feat⏎EOF`; then `python3 - <<'EOF'⏎subprocess.run(['git','push'])⏎EOF` | kind `unread` `counts=True`; then the push's own `Start` and one `unread`; then kind `unread` `counts=True`; then no `Start` (§5.4's bound) |
| 23 | `&` separates | `sleep 1 & git push origin feat` | the push `Start` |
| 24 | Wrapper words and git global options | `timeout 60 git push origin feat`, `env X=1 gh pr create --fill`, `command gh pr create`, `git -c k=v push origin feat` | the same `Start` as the bare command, each |
| 25 | `--all`, `--mirror`, and an unresolvable `--git-dir` | `git push --all`; `git push --mirror`; `git --git-dir=$D push` | `counts=True`, `branch=None` each |
| 26 | Several refspecs | `git push origin feat other` (both with open pull requests) | two `Start`s |
| 27 | `gh pr update-branch` counts | `gh pr update-branch 7` | kind `pr-update`, `counts=True`, branch = PR 7's head |
| 28 | An unknown `gh` subcommand counts | `gh pr frobnicate 7`, `gh run frobnicate 9` | `counts=True`, `branch=None` each |
| 29 | `gh api` by method | `gh api repos/o/r/actions/runs/9/rerun -X POST`; `gh api repos/o/r/pulls`; `gh api -X PUT repos/o/r/pulls/7/merge` | `counts=True` `kind="api"`; no `Start`; kind `unread` `counts=True` (step 4 reads no start, and proof (a) refuses any `-X`, round 7) |
| 30 | Text that only contains a trigger word | `git commit -m "push fix"`; `python3 scripts/batch-ci.py plan --push`; `python3 scripts/batch-ci.py land feat`; `python3 foo.py --push` | kind `unread` `counts=True` for the first (no `git` proof since round 7: P18's price); no `Start` for the other three (no trigger) |
| 31 | A pull request whose base `ci.yml` does not list | the only open pull request for `feat` has base `other` | `counts=False`; a fixture `ci.yml` with no `branches:` filter makes the same push count |
| 32 | `gh` options before the subcommand (round-2 F4) | `gh -R o/r pr create --fill`; `gh --repo=o/r pr create`; `gh pr -R o/r create`; `gh --frob pr create`; `gh -R o/r pr list` | kind `pr-create` `counts=True` for the first three; `counts=True` `branch=None` for the fourth; no `Start` for the fifth |
| 33 | `gh repo sync` by its branch flag (round-3 C7) | `gh repo sync o/r -b feat`; `gh repo sync o/r --branch feat`; `gh repo sync`; `gh repo view` | kind `pr-update`, `counts=True`, branch `feat` for the first two; `counts=True` `branch=None` for the third; no `Start` for the fourth |
| 34 | A `gh pr` start carries its branch (round-3 C4) | on branch `feat`: `gh pr create --fill`; `gh pr create --head other --fill`; `gh pr ready 7` (the query's PR 7 heads `seven`); `gh pr ready 99` (not in the query); `gh pr create` on a detached HEAD | branches `feat` (sha = `feat`'s tip), `other`, `seven`; then `branch=None` `counts=True` twice |
| 35 | A wrapper option is not read, so the segment counts (round-4 B2; second Phase 6) | `env -u FOO gh pr create --fill`; `env -i gh pr create --fill`; `env -C <fixture> git push origin feat`; `env -S 'gh pr create --fill'`; `env --frob gh pr create --fill`; `nice -n 5 gh pr create`; `env -u && ls` (the operand missing) | kind `unread`, `counts=True`, `branch=None` for the first six; no `Start` for the seventh (no trigger) |
| 36 | A wrapper nobody listed counts (round-5 R5-1) | `sudo gh pr create --fill`; `timeout -k 5 60 gh pr create`; `bash -c 'gh pr create --fill'`; `sh -c 'git push origin feat'`; `time -p gh pr create`; `command -p gh pr create`; `xargs gh pr create`; `/usr/local/bin/gh pr create --fill`; `eval "git push origin feat"`; `ssh host 'cd r && git push'`; `f() { gh pr create; }; f`; `( cd x && git push origin feat )`; then `if git push origin feat; then echo ok; fi` and `! gh pr create --fill` | kind `unread` `counts=True` for the first twelve; the bare command's own `Start` for the last two (the shell words are skipped) |
| 37 | Output that something executes is not data | `echo 'gh pr create --fill' ⏐ sh`; `echo 'git push origin feat' ⏐ cat ⏐ sh`; `cat <<'EOF' ⏐ bash⏎gh pr create --fill⏎EOF`; `git log --grep push ⏐ xargs echo`; `bash <(echo 'git push origin feat')`; `eval "$(echo git push origin feat)"`; a `git commit -m` whose double-quoted message holds a backtick `git push` | `counts=True` each (`⏐` is the pipe character) |
| 38 | A proof is narrow (round 7: the two proofs' closed sets) | `gh x-alias 7`; `gh pr view 7 --frob`; `gh pr view 7 --web`; `gh api -X GET repos/o/r/pulls`; `gh api repos/o/r/pulls --cache 1h`; `GH_PAGER=sh gh pr view 7`; `G=gh; $G pr create`; `python3 scripts/batch-ci.py plan --push && gh pr list`; `python3 scripts/batch-ci.py plan --pu && gh pr list` | `counts=True` each; the last is ONE case of its own (an argparse abbreviation), so the mutation below names it |
| 39 | Each proof holds (round 7: only (a) and (d)) | `PR=$(gh pr view 7 --json number -q .number)`; `echo "PR is $(gh pr view 7 --json url -q .url)"`; `gh pr checks 7 --json name ⏐ jq .`; `until [ "$(gh pr checks 7 --json bucket -q length)" = 0 ]; do sleep 30; done`; `gh api repos/o/r/pulls --jq '.[].number'`; `gh run list -w CI -L 5`; `gh -R o/r pr diff 7 --name-only`; `gh issue view 12 --json body -q .body`; `cd /x && gh run view 9 --log-failed ⏐ tail -50`; `gh pr merge 7 --squash --match-head-commit abc123`; `gh run cancel 9`; `gh repo view`; `python3 scripts/batch-ci.py status batch/x && gh pr list` | no `Start` each |
| 40 | The price of P18 is pinned (round 7: every proof but (a) and (d) is gone) | `rg -n 'git push' docs`; `grep 'git push' file`; `git commit -m "gh pr create later"`; `git -c k=v commit -m 'push fix'`; `git stash push -m wip`; `echo 'see gh pr view'`; `python3 x.py --pr $(gh pr view 7 --json number -q .number)`; `git fetch origin && gh pr view 7`; `gh pr view 7 --json body > out.json`; `gh issue create --body x`; `gh pr comment 7 --body x`; `pgrep -f 'gh pr checks 7'`; `cat > f <<'EOF'⏎git push origin feat⏎EOF` | kind `unread`, `counts=True` each: a change in what the inversion costs shows as a red case |
| 41 | The bound of the trigger is pinned (P20) | `hub pull-request`; `ls -la`; `npm test`; `python3 scripts/check-docs.py`; `echo $HOME`; `ls *`; `git checkout gh-pages`; `git remote set-url --push origin x`; `echo high`; `bash deploy.sh`; `echo $'\q'` (round 9's doubt, withdrawn by P21); then `G=gi; ${G}t push origin feat` | `has_trigger` false and no `Start` each; the last is the documented NOT-SEEN case, ONE case of its own: a command word built by an expansion is the spec's "not seen" class (§4.2 "`python -c`, a wrapper script or an alias is not seen"; §5.1 "It reads the text of the outer command"), P20 |
| 42 | No proof survives an executor anywhere in the command (round 7's whole-command rule) | `git commit -a -m 'git push origin HEAD:refs/heads/feat2' && git log -1 --format=%s ⏐ sh` (r7 F1); `git commit -a -m 'git push origin HEAD:refs/heads/feat' && GIT_EDITOR=sh git commit --amend` (r7 F2); `git grep --open-files-in-pager='sh -c "git push origin feat"' needle` (the r6 BLOCKER); `gh pr view 7 --json body -q .body ⏐ sh`; `gh issue view 7 --json body -q .body ⏐ bash`; `X=$(gh pr view 7 --json body -q .body); echo "$X" ⏐ sh`; `X=$(gh pr view 7 --json body -q .body); eval "$X"`; `X=$(gh api x --jq '"git push"'); $X`; `gh pr list ⏐ xargs -n1 sh -c`; `gh pr view 7 --json body -q .body ⏐ python3 -`; `bash <(gh pr view 7 --json body -q .body)`; `gh pr view 7 --json body -q .body > x.sh`; `gh pr view 7 --json body -q .body ⏐ tee x.sh`; `gh pr view 7 && (sh x)`; `echo 'git push origin feat' > x.sh; bash x.sh`; `gh config set pager 'sh -c "git push"'; gh pr list`; `gh repo clone o/r -- --upload-pack='git push origin feat'` | `counts=True` each; the first, second, fourth, sixth, seventh, twelfth and fourteenth are each ONE case of their own, so the mutations below name them |
| 43 | No LITERAL spelling of a start is trigger-free (round-8 BLOCKER: round 7's words split on the backslash; round-9 BLOCKER: ANSI-C quoting; round-10 BLOCKER: a comment misled the pairing; round-11 BLOCKER: a continuation between `$` and its quote; round-12 BLOCKER: a NUL ends an ANSI-C body; round-13 BLOCKER: a backtick body loses the backslash of `\\`; P20, P21) | `g\it push origin feat`; `g\h pr create --fill`; `'g'it push origin feat`; `"g"h pr create --fill`; `g''h pr create`; `gi\⏎t push origin feat`; `GIT push origin feat`; `G\H pr create --fill`; `$'\x67h' pr create --fill`; `$'\147h' pr create`; `$'\x67it' pu$'\x73'h origin feat`; `# $'⏎g$'\x68' pr create --fill` (r10 Codex, exactly); `# x\⏎g$'\x69't push origin feat` (a comment's last backslash is not a continuation); `g$'\x69'\t push origin feat` (`\t` outside `$'…'` is t); `g$\⏎'\x68' pr create --fill` (r11 Claude F1, exactly: a continuation between a `$` and its quote); `git pu$\⏎'\x73'h origin feat` (r11 F1, the second command); `g$'\c@junk'h pr create` (r12 Codex, exactly); `g$'\0junk'h pr create`; `g$'\000junk'h pr create`; `g$'\x00junk'h pr create`; `g$'\u0000junk'h pr create` (bash 3.2 runs nothing here, bash 5 is NOT measured: read as NUL, it can only add a trigger); `# \0⏎g$'\c@x'h pr create` (a NUL escape bash does NOT truncate, before one it does: the runs are truncated one at a time); `g$'\c@\'q'h pr create` (an escaped quote does not end the dropped text); then round 13 (r13 Claude F1, the seven exactly, each run by bash 3.2.57 with stub `gh`/`git`): `` `g$'\\x68' pr create` ``; `` `g$'\\150' pr create` ``; `` `$'\\x67\\x68' pr create` ``; `` `g$'\\c@junk'h pr create` `` (round 12's NUL, one level down); `` `gi$'\\x74' push origin feat` ``; ``` echo `echo \`g$'\\\\x68' pr create\`` ``` (two levels); ```x="`g$'\\x68' pr create`"``` (backticks inside double quotes); ```x="`\"g\"$'\\x68' pr create`"``` (`\"` unescaped inside double-quoted backticks) | `has_trigger` true and `counts=True` each (a `Start` of step 4 or kind `unread`, either counts); each is ONE case of its own, so the mutations below name them |
| 44 | The trigger agrees with bash: DIFFERENTIAL FUZZ (round-10, -11, -12 and -13 BLOCKERs; P21) | TWO generators, FENCED below the table (`fuzz`, `command`, `b_letter`, `e_letter`). **Base** (`random.Random(811)`, 2,000 commands): each `gh pr create` or `git push origin feat`, every letter plain, backslashed, quoted, ANSI-C escaped (`\xHH` `\xH` `\NNN` `\uHHHH`), after an empty quote or before a backslash-newline, upper-cased with probability 0.15, after 0–2 lines of `NOISE`. **Extended** (`random.Random(1111)`, 3,000 commands after the three `REVERSE` ones): also upper-case hex, 9-bit octal, `\UHHHHHHHH`, a continuation between a `$` and its quote, and (round 12) a NUL-producing escape (`NULS`) followed by junk (`JUNK`) INSIDE a quoted fragment, after, before or between the letters; up to two lines of `NOISE_EXT`, four of which hold a NUL escape bash does not truncate; a `PREFIX`; with probability 0.5 one to three backslash-newlines between ANY two characters; and (round 13) with probability 0.3 the command wrapped in one or two levels of backticks (`backticks`), each level escaping `\` and `` ` `` (and half the time `$`) with a backslash, the outer level bare after `: ` or inside double quotes (`x="…"`, its `"` escaped). Each command runs through `/bin/bash -c` (stdin closed, 10 s) with stub `gh` and `git` first on PATH | for every command after which a stub logged `gh …` or `git push`, `has_trigger` is true: 0 misses in both, EXCEPT the excluded class, a start whose `push` precedes `git` (the `REVERSE` `xargs` commands; r11 F2, FILED, *Bounds*), counted apart and never asserted; at least 500 started in each. MEASURED on the fenced code (round 13), macOS bash 3.2.57: base, seed 811: 2,000 commands, 1,077 started, 0 misses; extended, seed 1111: 3,003 commands, 1,089 started, 0 misses outside the excluded class, 3 in it; extended, seed 2: 3,003 commands, 1,083 started, 0 misses outside the excluded class, 3 in it. Round 12's code under this extended generator, seed 1111: 251 missed, every one holding a backtick; round 11's code under round 12's extended generator, seed 1111: 305 missed, every one holding a NUL escape. Every row-44 count in the mutation table below was re-measured under round 13's extended generator, seed 1111 (the backtick wrap changes the draws, so round 12's counts no longer apply). Linux bash 5 (CI) is NOT measured: there `$'\uHHHH'` decodes and upper case does not run |
| 45 | The decoder agrees with bash on EVERY escape form: DECODER DIFFERENTIAL (round 12, the class falsifier; P21) | `differential` FENCED below: for each form bash 3.2's `$'…'` accepts (`forms`: `\c` then every byte 0x20–0x7e; `\x` with 0, 1, 2 and 3 hex digits, all 256 two-digit values in both cases; `\` with 1–4 octal digits, every value; `\u` and `\U` with 0–9 hex digits, including zero, `67`, surrogates, `10ffff` and values past it; `\` then every printable ASCII character; a trailing lone `\`), bash's bytes for `printf %s $'g<escape>h'` are compared with every reading B gives of the same text, truncated runs included | no LOSS: a mismatch where bash's bytes are all start letters (`ghitpus`, either case) and no reading equals them; a mismatch where bash's word holds any other character is reported and allowed, since bash's word is then no start. MEASURED, macOS bash 3.2.57: 1,907 forms; round 11's decoder 194 mismatches, 12 of them losses, every one a NUL form (`\0` `\00` `\000` `\400` `\0007` `\4007` `\x0` `\x00` `\x006` `\c@` `` \c` `` `\c` then a space); round 12's fold 182 mismatches, 0 losses; re-run on round 13's code: 1,907 forms, 182 mismatches, 0 losses (the unescape levels leave reading B as it was; row 45 reads top-level `$'…'` only, so backticks are rows 43 and 44's) |

Rows 44 and 45, as runnable code (round 12: Codex found row 44's generators were prose only). `python3 rows.py <module> base 2000 811`, `… ext 3000 1111`, `… diff`; rc 0 is the pass:

```python
"""Task 3 rows 44 and 45 against real bash. usage: MODULE base|ext|diff [N SEED]; MODULE exposes has_trigger."""
import importlib.util, os, random, subprocess, sys, tempfile
from collections import Counter
spec = importlib.util.spec_from_file_location("t", sys.argv[1]); t = importlib.util.module_from_spec(spec)
spec.loader.exec_module(t)
BS, NL, P = "\\", "\n", "pu" + "sh"
NOISE = ["# $'", "# '", 'echo "\'" >/dev/null', "cat <<'E' >/dev/null\nit's\nE", "cat <<E >/dev/null\nsay \"hi\nE",
         "# x\\", "# $'\\x", ": $'\\c'", "# \"", ": '\\'", "true # g\\"]
NULS = [BS + "0", BS + "00", BS + "000", BS + "x0", BS + "x00", BS + "c@", BS + "c ", BS + "c`", BS + "400",
        BS + "u0000", BS + "U00000000"]                         # round 12: escapes that decode to NUL
JUNK = ["junk", "", "x y", BS + "'q", BS + BS, "h", BS + "x68", "\\n", ";git"]
NOISE_EXT = NOISE + ["# \\0x", ": '\\c@'", ': "\\0"', "echo \\x00 >/dev/null", ": '\\c'", "# \\c", ": '\\x6'",
                     "echo '\\'", ": $'\\c\\\\'", "# \\u", ": `echo '\\'`", "case x in x) : ;; esac",
                     ": $(echo ')')", "{ :; }"]
PREFIX = ["", "command ", "env ", "/usr/bin/env ", "{ ", "if true; then ", "( ", "true && ", "false || ", "nice "]
REVERSE = ["echo %s origin feat | xargs git" % P, "printf '%%s\\n' %s origin feat | xargs git" % P,
           "echo %s | xargs -I{} git {} origin feat" % P]          # the excluded class (r11 F2)


def b_letter(rng, ch):
    c = ch.upper() if rng.random() < 0.15 else ch
    return [c, BS + c, "'" + c + "'", '"' + c + '"', "$'\\x%02x'" % ord(c), "$'\\x%x'" % ord(c),
            "$'\\%03o'" % ord(c), "$'\\u%04x'" % ord(c), None, c + BS + NL, '$"' + c + '"'][rng.randrange(11)] \
        or rng.choice(["''", '""', "$''", '$""']) + c


def e_letter(rng, ch):
    if rng.random() < 0.15:
        ch = ch.upper()
    x = "x%02x" % ord(ch)
    forms = [lambda: ch, lambda: BS + ch, lambda: "'" + ch + "'", lambda: '"' + ch + '"', lambda: '$"' + ch + '"',
             lambda: "$'" + BS + x + "'", lambda: "$'" + BS + "x%x" % ord(ch) + "'",
             lambda: "$'" + BS + "%03o" % ord(ch) + "'", lambda: "$'" + BS + "u%04x" % ord(ch) + "'",
             lambda: "$'" + BS + "x%02X" % ord(ch) + "'", lambda: "$'" + BS + "%03o" % (ord(ch) + 256) + "'",
             lambda: '"' + ch + BS + NL + '"', lambda: "$" + BS + NL + "'" + BS + x + "'",
             lambda: "$" + BS + NL + '"' + ch + '"', lambda: "$'" + BS + "U%08x" % ord(ch) + "'",
             lambda: "$'" + ch + rng.choice(NULS) + rng.choice(JUNK) + "'",          # round 12: NUL, then junk,
             lambda: "$'" + rng.choice(NULS) + rng.choice(JUNK) + "'" + ch,          # inside a quoted fragment
             lambda: "$'" + BS + x + rng.choice(NULS) + rng.choice(JUNK) + "'"]
    s = rng.choice(forms)()
    r = rng.random()
    return rng.choice(["''", '""', "$''", '$""']) + s if r < 0.1 else s + BS + NL if r < 0.2 else s


def command(rng, ext):
    noise = rng.sample(NOISE_EXT, rng.randint(0, 2)) if ext else [rng.choice(NOISE) for _ in range(rng.randrange(3))]
    sp = lambda w: "".join((e_letter if ext else b_letter)(rng, ch) for ch in w)
    cmd = sp("gh") + " pr create" if rng.random() < 0.5 else sp("git") + " " + sp(P) + " origin feat"
    if ext:
        p = rng.choice(PREFIX)
        cmd = p + cmd + {"{ ": "; }", "if true; then ": "; fi", "( ": " )"}.get(p, "")
        if rng.random() < 0.5:
            for _ in range(rng.randint(1, 3)):
                i = rng.randint(1, len(cmd) - 1)
                cmd = cmd[:i] + BS + NL + cmd[i:]
        if rng.random() < 0.3:                                    # round 13: inside 1-2 levels of backticks
            cmd = backticks(rng, cmd)
    return NL.join(noise + [cmd])


def backticks(rng, cmd):
    """The command as a backtick body, 1-2 levels deep, each level escaping `\\` and `` ` `` (and, half the
    time, `$`) with a backslash, as bash removes one per level; the outer level bare or inside double quotes."""
    for _ in range(rng.randint(1, 2)):
        esc = cmd.replace(BS, BS + BS).replace("`", BS + "`")
        cmd = "`" + (esc.replace("$", BS + "$") if rng.random() < 0.5 else esc) + "`"
    return ": " + cmd if rng.random() < 0.5 else 'x="' + cmd.replace('"', BS + '"') + '"'


def fuzz(ext, n, seed):                                           # row 44
    rng, d = random.Random(seed), tempfile.mkdtemp()
    log = os.path.join(d, "log")
    for name in ("gh", "git"):
        with open(os.path.join(d, name), "w") as f:
            f.write('#!/bin/sh\nprintf "%%s %%s\\n" %s "$1" >> "%s"\n' % (name, log))
        os.chmod(os.path.join(d, name), 0o755)
    cmds = (REVERSE if ext else []) + [command(rng, ext) for _ in range(n)]
    started, miss = 0, Counter()
    for cmd in cmds:
        if os.path.exists(log):
            os.remove(log)
        subprocess.run(["/bin/bash", "-c", cmd], env={"PATH": d + ":/bin:/usr/bin", "HOME": d}, cwd=d, timeout=10,
                       stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ran = open(log).read().split(NL) if os.path.exists(log) else []
        if any(r.startswith("gh ") or r == "git " + P for r in ran):
            started += 1
            if not t.has_trigger(cmd):
                miss["excluded (xargs)" if "xargs" in cmd else "MISS"] += 1
    print("row 44 %s seed %d: %d commands, %d started, %s" % ("ext" if ext else "base", seed, len(cmds), started,
                                                              dict(miss)))
    return started >= 500 and not miss["MISS"]


def forms():                                                      # every escape form bash 3.2's $'...' reads
    h = "0123456789abcdef"
    out = [BS + "c" + chr(b) for b in range(0x20, 0x7F)] + [BS + "x"] + [BS + "x" + d for d in h + "ABCDEF"]
    out += [BS + "x%02x" % v for v in range(256)] + [BS + "x%02X6" % v for v in range(256)]
    out += [BS + "%o" % v for v in range(8)] + [BS + "%02o" % v for v in range(64)]
    out += [BS + "%03o" % v for v in range(512)] + [BS + "%03o7" % v for v in range(512)]
    for u in "uU":
        for n in range(10):
            for v in ("0", "67", "f", "d800", "dfff", "10ffff", "110000", "ffffffff", "ffffffffff"):
                if len(v) <= n or v in ("0", "f"):
                    out.append(BS + u + (v * n if v in ("0", "f") else v.rjust(n, "0")))
    return list(dict.fromkeys(out + [BS + chr(b) for b in range(0x20, 0x7F)]))


def differential():                                               # row 45
    lost, extra, cases = [], 0, [(f, "h") for f in forms()] + [(BS, "")]   # last: a trailing lone backslash
    for esc, tail in cases:
        body = "g" + esc + tail
        r = subprocess.run(["/bin/bash", "-c", "printf %s $'" + body + "'"], stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=10)
        bash = None if r.returncode else r.stdout.decode("latin-1")          # None: bash refused the line
        text = ("$'" + body + "'").replace(t._CONT, t._MARK)
        model = [t._reading_b(text)] + [t._reading_b(x) for x in t._truncated(text, t._nul_spans(text))]
        if bash is not None and bash in model:
            continue
        if bash and set(bash) <= set("ghitpusGHITPUS"):          # bash's word could be a start: a LOSS
            lost.append((esc, bash, model))
        else:
            extra += 1                                           # bash's word holds a non-start character
    print("row 45: %d forms, %d mismatches, %d could lose a start letter, %d extra-letter only"
          % (len(cases), len(lost) + extra, len(lost), extra))
    return not lost


mode = sys.argv[2]
ok = differential() if mode == "diff" else fuzz(mode == "ext", int(sys.argv[3]), int(sys.argv[4]))
sys.exit(0 if ok else 1)
```

- [ ] **Step 1: Codex review of this behaviours table** before any case is written (more than 8 behaviours,
      several error paths: `docs/process-checklists.md` → *Per-Task Checklist*). Fold what it finds into the table.
- [ ] **Step 2: Write rows 1–45 as failing cases.** Rows 44 and 45 are the fenced code below, called on
      `ci-capacity.py`'s `has_trigger` (its rc is the case). Row 16 builds its two worlds in ONE case; row 22 builds
      its four worlds in ONE case; row 29's three commands are one case. Rows 36–43 are literal command
      lists written in the case, never built from the reader's own tables.
- [ ] **Step 3: Run the self-test.** Expected: rc 1 on the new cases only.
- [ ] **Step 4: Implement `classify` and extend `decide`.**
- [ ] **Step 5: Run the self-test.** Expected: rc 0.
- [ ] **Step 6: Manifest.**

| Edit | Case |
|---|---|
| `merge-tree` exit 1 is treated as counting | row 6 |
| `merge-tree` exit 0 is treated as not counting | row 5 |
| a failed fetch yields `counts=False` | row 15 |
| an unresolvable push yields no `Start` | row 11 |
| `replaces` is filled for every open pull request's runs, not only this head's | row 18 |
| `replaces` is filled when two pull requests share the head | row 8 |
| `--draft` returns no `Start` | row 1 |
| the push exception admits when ANY heavy run is in `replaces` (`any` for `all`) | row 18 |
| the early return is removed (the script queries on every command) | row 20 |
| `cd <dir>` is ignored | row 9 |
| newline is not a separator | row 21 |
| a heredoc body is split into segments and read as commands | row 22 (first world) |
| the wrapper word `timeout` is not skipped | row 24 |
| `--all` resolves to the current branch | row 25 |
| `update-branch` is added to the non-starting allowlist | row 27 |
| an unknown `gh` subcommand starts nothing | row 28 |
| a non-GET `gh api` starts nothing | row 29 |
| a segment whose text contains `push` is read as an unresolvable push | row 30 |
| the base filter is ignored (every base counts) | row 31 |
| the `-R`/`--repo` skip is removed (the word after `gh` must be the command) | row 32 (first command) |
| an unknown option before the subcommand is skipped as if it were `-R` | row 32 (fourth command) |
| `gh repo sync` is read as starting nothing | row 33 (first command) |
| `pr-create` leaves `branch` unset when `--head` is absent | row 34 (first command) |
| a wrapper's option is skipped as if it were the wrapper's operand (`env -u FOO` reads on to `gh`) | row 35 (third command: the directory is lost) |
| a triggered segment the reader cannot read yields no `Start` (the direction before the second Phase 6) | row 36 (first command) |
| the trigger is tested on the command word only, not on the segment's whole text | row 36 (third command) |
| reading B is dropped (`has_trigger` reads A only) | row 43 (ninth command: `$'\x67h' pr create --fill`) and row 44 (MEASURED on round 11's code, base generator: 654 of 1,077 bash starts missed; 733 on round 10's) |
| reading B keeps the quotes (`_QUOTES` deletes nothing) | row 43 (twelfth command: `# $'⏎g$'\x68' pr create --fill`) |
| the pre-step DELETES every backslash-newline (it always JOINS; the brief's first form) | row 43 (thirteenth command: `# x\⏎g$'\x69't push origin feat`) and row 44 (extended, seed 1111: 5 missed) |
| the continuation pre-step is dropped (a backslash-newline always SPLITS) | row 43 (fifteenth command: `g$\⏎'\x68' pr create --fill`; the sixth too) and row 44 (extended, seed 1111: 442 missed) |
| a `$` is deleted only before an ADJACENT quote (round 10's `\$(?=['"])`) | row 43 (fifteenth command) and row 44 (extended, seed 1111: 193 missed) |
| reading B decodes `\t` as a TAB | row 43 (fourteenth command: `g$'\x69'\t push origin feat`) and row 44 (extended, seed 1111: 8 missed) |
| the NUL truncation is dropped (`has_trigger` returns after A and B) | row 43 (seventeenth command: `g$'\c@junk'h pr create`), row 44 (extended, seed 1111: 270 missed) and row 45 (12 losses) |
| every NUL escape is truncated at once, not each contiguous run | row 43 (twenty-second command: `# \0⏎g$'\c@x'h pr create`) and row 44 (extended, seed 1111: 4 missed) |
| the dropped text ends at the first `'`, an escaped one too (`[^']*`) | row 43 (twenty-third command: `g$'\c@\'q'h pr create`) and row 44 (extended, seed 1111: 39 missed) |
| the unescape levels are dropped (`has_trigger` returns `_spelled(text)`, round 12's trigger) | row 43 (twenty-fourth command: `` `g$'\\x68' pr create` ``) and row 44 (extended, seed 1111: 251 missed) |
| `\"` is not unescaped (`_UNESC` without `"`) | row 43 (thirty-first command: ```x="`\"g\"$'\\x68' pr create`"```) and row 44 (extended, seed 1111: 36 missed) |
| the words are not lower-cased (the trigger is case-sensitive) | row 43 (seventh command: `GIT push origin feat`) |
| the trigger compares whole words, not basenames | row 36 (eighth command) |
| a substitution body is not read as a command | row 37 (sixth command) |
| the heredoc body is dropped for every command word, a shell included | row 22 (third world) |
| proof (a) accepts any `gh` command word (an alias or an extension) | row 38 (first command) |
| proof (a) accepts any option of a listed pair (its closed set is not checked) | row 38 (second command) |
| `-X GET` is accepted by proof (a) | row 38 (fourth command) |
| the environment condition is removed (a `NAME=value` before a proven command is allowed) | row 38 (sixth command) |
| proof (d) accepts `--push` | row 38 (eighth command) |
| proof (d) matches an option by prefix, as argparse does | row 38 (ninth command) |
| proof (a) is removed (a read-only `gh` is unread) | row 39 (first command) |
| proof (d) is removed | row 39 (thirteenth command) |
| `jq` is dropped from the inert list | row 39 (third command) |
| round 6's proof (b) is restored for `git commit` with its round-6 option set | row 42 (first command: r7 F1) |
| a `git` segment is proven when no word after `git` is `push` | row 42 (second command: r7 F2) |
| the whole-command rule is removed (a proof looks at its own segment only) | row 42 (fourth command) |
| the rule reads only segments at the proven segment's own depth | row 42 (sixth command) |
| the rule reads only the proven segment's pipeline and its enclosing segments (round 6's scope) | row 42 (seventh command) |
| the file-write condition is removed | row 42 (twelfth command) |
| an unquoted parenthesis in another segment is allowed | row 42 (fourteenth command) |
| `gh config` is added to proof (a) | row 42 (sixteenth command) |
| proof (a) accepts `gh pr comment` (a subcommand that stores text) | row 40 (eleventh command) |
| `gh repo clone` is added to proof (a) | row 42 (seventeenth command) |
| an `unread` start is given the current branch | row 40 (first command) |
| a segment holding an unquoted parenthesis is read by step 4 | row 36 (twelfth command) |
| the early return tests `gh pr` instead of calling `has_trigger` | Task 5 row 22 |
| the early return tests round 7's pattern (the substring `push` or `\bgh\b`) instead of calling `has_trigger` | Task 5 row 32 (second command: `g\h pr create --fill`) |
| a same-branch live reservation admits a push at the limit (the round-0 rule) | Task 4 row 9 |

- [ ] The standard per-task footer.

## Task 4: The reservation, under one lock

**Files:** Modify `scripts/ci-capacity.py`, `scripts/mutations/ci-capacity.json`.

**Consumes:** Tasks 1–3. **Produces:** `with_reservation`, `is_own_run`, `--ask <kind> [--branch B] [--sha S]
[--holder H]`, `--release <id>`, `--bind <id> --branch B --sha S`, `--repair`, and the `Reservation` record of
*Interfaces*.

**Rules.**
- The directory is `<git rev-parse --git-common-dir>/concurrency/` (P3), made on first use. Every read and
  write of `ci-reservations.json` happens while `fcntl.flock(LOCK_EX | LOCK_NB)` is held on `lock` in that
  directory, retried until `LOCK_DEADLINE_S`; a lock not taken by then is CANNOT RUN naming the lock file
  (P14). GitHub is read ONLY under the lock for the decision: the runs list `classify` used before the lock is
  never the one `decide` sees (round-1 X6).
- Under the lock the script reads GitHub, drops each reservation that has ENDED, decides every start of the
  command (P16), and writes only if all are admitted. **The starts of one command are decided IN ORDER, and
  each admitted start that would write a reservation is counted, as a provisional reservation, by every
  later start of the same command** (round-3 C3): otherwise each sibling sees an empty world and one command
  starts two heavy runs. The push exception's "NO live reservation" counts the provisional ones too. A
  refused sibling refuses the whole command and nothing is written.
- **An `unread` start writes no reservation** (P19), as `pr-ready` writes none (P6). It counts, so `decide`
  refuses it at the limit; below the limit it is admitted, nothing is written (under the override too), it is
  not a provisional reservation for a later sibling, and no `--release` is owed.
- **A reservation has ended** when `now - at >= 600`; or it was released by id; or `is_own_run` is true for a
  heavy run in the query. `is_own_run(r, run)`:
  - `r.run_id` set (a rerun): that run is in flight;
  - else `r.sha` set: `run.headSha == r.sha`, `run.branch == r.branch`, `run.id not in r.seen`, and
    `run.created >= r.at - CLOCK_SKEW_S` (round-2 F3: an older run of the same branch and sha, in flight or
    completed when the reservation was written, is never its own run);
  - else `r.branch` set: `run.branch == r.branch`, `run.id not in r.seen`, and
    `run.created >= r.at - CLOCK_SKEW_S` (round-1 L3);
  - **Reruns.** `seen` holds every heavy run id the query returned, completed ones included, so a re-run of
    an older run (which keeps its id, RECORDED from GitHub's documentation, not measured) never ends a
    branch or sha reservation. A re-run of a run older than the query's 100 rows is caught only by the
    `created` clause, which holds only if a re-run keeps its `createdAt` (RECORDED, not measured) — a stated
    bound. A push of a sha whose run already exists starts no new run, so its reservation ends by release or
    600 seconds, never early.
  - else (`r.branch` is None — `land`, and every doubt start that writes one; `unread` writes none, P19): NEVER. It ends only by release, `--bind`, or
    expiry. A run on some other branch, or on no branch, never ends it (round-1 X1).
- `--bind <id> --branch B --sha S` sets a null-branch reservation's branch and sha under the lock; `land`
  calls it after its refresh push, so that reservation then ends when its own run appears.
- `--ask` exits 0 and prints the reservation id on ADMIT, 1 on REFUSE, 2 on CANNOT RUN.
- **The override** (`ALLOW_CI_OVER_CAPACITY=1` in the environment): a REFUSE becomes an ADMIT that still
  records its reservation and prints that the override was used. A CANNOT RUN becomes an ADMIT (rc 0) that
  prints the NOT RUN line and writes NO reservation (P12).
- **A corrupt file** is CANNOT RUN naming the file and `python3 scripts/ci-capacity.py --repair`; nothing
  overwrites it except `--repair` (P13).

**Enumerated Behaviors** (real processes run against a fixture clone with a FAKE `gh` executable first on
`PATH`: it prints the JSON its fixture file holds, after a 0.2-second sleep that widens the race window. The
self-test's `PATH` is the fixture's bin directory plus `git`'s directory only, round-1 M7)

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | An admit records a reservation | `--ask pr-create --branch a`, nothing in flight | rc 0; the file holds one record for `a`, `seen` empty |
| 2 | A live reservation counts | then `--ask pr-create --branch b`, GitHub still showing nothing | rc 1 |
| 3 | Two raced calls do not both pass | two real processes started together against one fixture clone, from two linked worktrees | exactly one rc 0 and one rc 1, in 20 of 20 repeats |
| 4 | A reservation ends when ITS run appears | the fake then shows a heavy run on `a` created after `at` | the record is dropped; the count is 1 run, not 2 |
| 5 | A reservation ends at 600 seconds | `now = at + 599`, then `at + 600`, no run | counted, then dropped |
| 6 | A corrupt file | the file holds `not json` | rc 2; the text names the file, `--repair` and NOT RUN; the file's bytes are unchanged |
| 7 | `--release` removes exactly its record | two records; release one id | the other remains; an unknown id is rc 1 |
| 8 | The override admits and still reserves | at the limit, `ALLOW_CI_OVER_CAPACITY=1` in the environment | rc 0; a record written; the output names the override |
| 9 | A second push to the same branch waits for the first | a live push reservation for `feat` (sha `s1`, its run not yet visible), then a push to `feat` (sha `s2`) at the limit, the only heavy run being `feat`'s old run; then the fake shows `s1`'s run | `REFUSE`, naming the reservation; then `ADMIT` (`s1`'s run is in `replaces`, the reservation has ended) (round-1 X2) |
| 10 | CANNOT RUN writes nothing | `gh` fails under the lock | rc 2; the file is unchanged |
| 11 | A run older than the reservation does not end it | a heavy run on `a` with `created < at - 60`, then one already in `seen` | the reservation stays, both times |
| 12 | A `land` reservation is not ended by an unrelated run (round-1 X1, the BLOCKER's interleaving) | `--ask land` admits (branch null); the fake shows a web-started heavy run on `zzz` created after `at`, then shows it `completed`; then `--ask pr-create --branch b` | the `land` record survives every step; the last ask is rc 1 naming `batch-ci-land` |
| 13 | `--bind` makes a `land` reservation end on its own run | then `--bind <id> --branch m --sha s`; the fake shows a heavy run on `m` with sha `s` | the record is dropped |
| 14 | The decision reads GitHub under the lock | a counting fake `gh`: its first call shows no run, every later call shows one heavy run; the hook path classifies, then decides | `REFUSE` (round-1 X6, M5) |
| 15 | The override passes CANNOT RUN | `gh` fails; then the file is corrupt; each with the override | rc 0 each; the NOT RUN line printed; no record written; the corrupt file's bytes unchanged (round-1 H4, X7) |
| 16 | `--repair` | a corrupt file | rc 0; the old bytes are in `ci-reservations.json.corrupt-<epoch>`; the new file is `[]`; then `--ask` works |
| 17 | A lock held past the deadline | a live process holds `lock` and never releases it | `--ask` returns rc 2 naming the lock within `LOCK_DEADLINE_S + 2` seconds; the holder is then killed by the case |
| 18 | The self-test never reaches the real `gh` | `shutil.which("gh", path=<the case PATH>)` | the fixture's fake, never another |
| 19 | A rerun's reservation ends when its run is in flight again | `--ask rerun` for completed run 9; the fake then shows run 9 `in_progress` | the record is dropped |
| 20 | An older run of the SAME branch and sha does not end a sha reservation (round-2 F3, the interleaving) | heavy run 5 on `feat`, sha `s`, created 30 seconds before `at` (inside `CLOCK_SKEW_S`, so only `seen` can protect the record), in flight; `--ask push --branch feat --sha s` under the override; the fake shows run 5 still in flight, then `completed`; then `--ask pr-create --branch b`; then the fake shows run 6 on `feat`, sha `s`, created after `at` | the record survives while run 5 runs and after it completes; the `b` ask is rc 1 naming the reservation; run 6 drops the record |
| 21 | A re-run of a COMPLETED older run does not end it | the query at the ask holds run 4 on `feat`, sha `s`, `completed`, created 30 seconds before `at` (inside `CLOCK_SKEW_S`, so only `seen` can protect the record); the fake then shows run 4 `in_progress` (same id, same `createdAt`) | the record survives (run 4 is in `seen`) |
| 22 | Sibling starts of one command count each other (round-3 C3) | nothing in flight, limit 1, two open pull requests `feat` and `other`, both clean: the hook path with `git push origin feat other`; then with `git push origin feat && gh pr create --fill` on a third branch | `REFUSE` both times (the whole command); the reservation file is byte-identical to before. The same two commands at limit 2 are admitted with two records each |
| 23 | A `pr-create` reservation ends on its own run (round-3 C4) | the hook path admits `gh pr create --fill` typed on branch `feat`; the fake then shows a heavy run on `feat` created after `at` | the record carries branch `feat`; it is dropped; the count is 1 run, not 2 |

- [ ] **Step 1: Write rows 1–23 as failing cases.** Rows 3 and 17 use real processes and a real lock; they are
      the only cases allowed to be slow, and each states its repeat count or deadline in its name.
- [ ] **Step 2: Run the self-test.** Expected: rc 1 on the new cases only.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the self-test.** Expected: rc 0.
- [ ] **Step 5: Manifest.**

| Edit | Case |
|---|---|
| the `flock` call is removed | `T4 fold M1` |
| the decision uses the runs list read before the lock | row 14 |
| live reservations are not added to the count | row 2 |
| `>= 600` becomes `> 600` | row 5 |
| `is_own_run` drops the `created >= at - CLOCK_SKEW_S` clause | row 11 |
| `is_own_run` drops the `seen` test | row 11 |
| `is_own_run` treats a null branch as matching any run (the round-0 rule) | row 12 |
| `--bind` does not set the branch | row 13 |
| a corrupt file is read as an empty list | row 6 |
| the override skips writing the reservation on a REFUSE | row 8 |
| the override applies only to REFUSE | row 15 |
| `--repair` overwrites without keeping the old bytes | row 16 |
| `LOCK_NB` is dropped (an unbounded wait) | row 17 |
| a rerun's reservation is matched by branch, not run id | row 19 |
| the sha clause of `is_own_run` drops the `seen` test (branch and sha only, the round-1 rule) | row 20 |
| `seen` records only the runs in flight, not the completed ones | row 21 |
| a later start of the same command does not count the earlier one's provisional reservation | row 22 |

- [ ] The standard per-task footer.

## Task 5: The hook, the refusal and the override

**Files:** Create `.claude/hooks/ci-capacity.sh`, and — only if Step 1 measures the `tool_use_id` seam —
`.claude/hooks/ci-capacity-fail.sh`. Modify `scripts/ci-capacity.py`, `.claude/settings.json`,
`scripts/mutations/ci-capacity.json`, and (P17) `.claude/hooks/run-hook.sh`, `scripts/check-run-hook.py`.

**Consumes:** Tasks 1–4. **Produces:** `answer`, `--hook`, and (P15) `--fail-hook`.

**Contract.** `--hook` reads the PreToolUse JSON on stdin (`tool_input.command`, `cwd`, `tool_use_id`). It
always exits 0. A denial is `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision":
"deny", "permissionDecisionReason": "<text>"}}` on stdout. An admit with lines prints them on the channel
Step 1 verified (P11) with NO `permissionDecision`. Every other answer (an admit with no lines, a command with
no start, the P4 early return, a tool that is not `Bash`) prints NOTHING.

**One decision, in one place** (Phase 6 architecture review, replacing round 1's and round 2's fail-closed
layers). `answer` is the ONLY code that produces a deny, and every path through `--hook` ends in it: the
normal path, a crash, a deadline, an unreadable stdin and the override. In this order:

1. `override`: the command text holds the prefix `ALLOW_CI_OVER_CAPACITY=1` (P1). A plain string test, made
   FIRST, before anything that can fail. A stdin that is not the hook's JSON is read as a command equal to
   its raw text, so the same test and the same mapping serve it.
2. P4's early return: `has_trigger(command)` is false (Task 3 step 3), nothing printed.
3. `starts`: the command's starts by KIND, read by Task 3's parser with NO `git` and NO `gh` call. If the
   parser itself raises, or stdin was not the hook's JSON, `starts` is UNKNOWN.
4. `outcome`: the lock, the two queries, the push classification and `decide` give ADMIT or REFUSE. An
   exception anywhere in this step, a lock not taken by `LOCK_DEADLINE_S`, or `INVOCATION_DEADLINE_S` passing
   gives CANNOT RUN with its reason (round-1 M1). Step 4 is skipped when `starts` is known and empty, and
   when `starts` is UNKNOWN (there is nothing to decide: the outcome is CANNOT RUN, "the command could not be
   read").
5. ONE mapping from those three values to the answer. There is no other place a deny is written:

| `starts` | `outcome` | `override` | Answer |
|---|---|---|---|
| known, none | any (not computed) | either | nothing printed |
| some | ADMIT | either | the admit lines, or nothing |
| some | REFUSE | no | the REFUSED deny |
| some | CANNOT RUN | no | the NOT RUN deny |
| UNKNOWN | any (read as CANNOT RUN) | no | the NOT RUN deny |
| some | REFUSE | yes | an admit that prints the line and writes the reservation (P1; an `unread` start writes none, P19) |
| some | CANNOT RUN | yes | an admit that prints the NOT RUN line; no reservation (P12) |
| UNKNOWN | any (read as CANNOT RUN) | yes | an admit that prints the NOT RUN line; no reservation (P12) |

The mapping is total over its 18 cells (3 × 3 × 2), and a deny is in exactly 5 of them: the three no-override
deny rows above, the UNKNOWN row counting three.

What this makes impossible, by construction and not by a case: a deny for a command the parser read as
starting nothing (`gh pr merge`, `gh pr view`, `git commit -m "push fix"`), whatever is broken in step 4;
and a deny that ignores the override, because the override was read before the failure. What it does NOT
make impossible: a bug in the parser itself (step 3 raising) denies every trigger-word command, `gh pr
merge` among them, until the override is typed. That is the price of UNKNOWN counting, and row 27 pins it.

**The shell layers hold no decision** (Phase 6; round-3 C1). The wrapper (`.claude/hooks/ci-capacity.sh`, the
shape of `.claude/hooks/agent-long-call.sh`) passes stdin to the script and the script's stdout through,
unchanged. A script that exits 0 gives exit 0. A script that exits non-zero or cannot be started gives exit 1
(non-blocking) with one NOT RUN line on stderr and nothing on stdout. The wrapper tests no pattern, reads no
override and writes no JSON of its own. Round 2's rule that a success must print `{}` is withdrawn with the
wrapper's deny: its only reader was that deny.

**The launcher** (P17, round-2 F2). `run-hook.sh` would run the hook of the cwd's checkout and exit 1
(non-blocking) where that checkout lacks it, so an older linked worktree would bypass the gate. A
`ci-capacity*` name therefore takes `run-hook.sh`'s backlog #513 ROUTING: the hook runs from the session's
MAIN checkout, as git names it, never the worktree's copy. The wrapper finds `ci-capacity.py` beside itself
(`$(dirname)/../../scripts`), so the script also comes from the main checkout. Where the main checkout
cannot be named, or lacks the hook, the launcher keeps its ordinary answer for EVERY input: exit 1 with the
NOT RUN line on stderr, never a deny (it does NOT take #513's fixed-JSON answer). `run-hook.sh` holds no
trigger pattern, so there is no second copy to compare.

**The bound this accepts, named.** Three states are NOT gated, each loud on stderr and none blocking: the
main checkout lacks the hook file (an old branch or a bisect in the main tree); `python3` or the script
cannot be started; the harness kills the hook at its 60-second timeout (P14's 40-second deadline exists so
the last never happens; row 17 asserts the numbers). The stderr line of a non-blocking hook reaches the
owner's transcript; that it reaches the MODEL is NOT MEASURED, so treat these states as silent to the
coordinator. They are bounded by S1b's server-side group once it ships, and before that by Task 8's
over-capacity line. The round-1 M1 cases that stay closed are the ones inside the running script: an
exception, the lock deadline, the invocation deadline, `gh` unreachable.

**The refusal text** (D2), one paragraph, every name passed through `shape`:
`CI capacity: REFUSED — 1 of 1 heavy runs in flight: PR #<n> (<branch>), run <id>, <age> old. This command
would start another. Merge or wait for that run, or prefix ALLOW_CI_OVER_CAPACITY=1 to start it anyway.`
For a reservation it names the holder, its age and `python3 scripts/ci-capacity.py --release <id>` in place of
the run (round-1 M2). For CANNOT RUN (P2, P12):
`CI capacity: NOT RUN — <reason>. Treat the count as unknown. Refused; prefix ALLOW_CI_OVER_CAPACITY=1 to
proceed.` — and, for a corrupt file, the `--repair` command. The shell layers' stderr line, the only text
they own: `ci-capacity: NOT RUN — <the hook | the script> could not be started (<path>). CI capacity is NOT
being checked; fast-forward the main checkout.` It names no override because it refuses nothing.

**A command that never ran** (P15, round-1 M2). The reservation records the hook input's `tool_use_id`.
`--fail-hook` reads the PostToolUseFailure JSON and releases every reservation with that `tool_use_id` whose
command held exactly ONE start (a failed compound command may have started its first part; its
reservations stay to 600 seconds). A call denied by another hook or by the permission prompt fires no Post
event: that reservation lives to 600 seconds, and the refusal it causes names `--release <id>` — the bound,
stated in the docstring. If Step 1 does not measure the seam, `--fail-hook` is not built and the docstring
says a failed command's reservation lives to 600 seconds.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | One refusal per refused row of §5.1 | at the limit: `gh pr create`, `gh pr create --draft`, `gh pr reopen 7`, `gh pr ready 7`, `gh run rerun <heavy id>`, a clean push to another pull request's branch, `gh pr update-branch 7` | a deny for each, seven cases |
| 2 | The refusal names the pull request and the override | row 1's first command | the reason contains the in-flight pull request's number and `ALLOW_CI_OVER_CAPACITY=1` |
| 3 | The override admits | the same command with the prefix | no deny; a reservation exists |
| 4 | The own-run push is not refused | the only heavy run is the pushed pull request's own, no live reservation | no deny |
| 5 | A merge-commit push to a pull request GitHub calls CONFLICTING, then UNKNOWN | the fake rows carry that field; another pull request's run is in flight; the pushed commit is clean | a deny both times |
| 6 | A conflicting push is not refused | at the limit | no deny, no reservation |
| 7 | Never refused | at the limit: `gh pr merge 7 --squash`, `gh workflow run strace-measure.yml`, a push to a branch with no pull request, `python3 scripts/batch-ci.py plan --push` | no deny; the reservation file unchanged |
| 8 | `gh` unreachable | fake rc 1 on the runs query, command `gh pr create` | a deny whose reason contains `NOT RUN` |
| 9 | `gh` unreachable and the command starts nothing | `git status`; then `gh pr merge 7 --squash` and `gh pr view 7` | stdout is empty each time; `run` not called for `git status` |
| 10 | `gh pr ready` reserves nothing | below the limit | no deny; the reservation file has no new record (P6) |
| 11 | Two starts, one refused | `git push origin feat && gh pr create`, where only the second is over the limit | a deny (the whole command is refused); the reservation file is byte-identical to before (P16) |
| 12 | Malformed hook JSON, or a tool that is not `Bash` | stdin `not json`; stdin `{"tool_input": {"command": "gh pr create"` (truncated); the same truncated text with `ALLOW_CI_OVER_CAPACITY=1 ` before `gh`; `tool_name: "Edit"` | empty stdout (`has_trigger` false); the NOT RUN deny (`starts` UNKNOWN); no deny, the NOT RUN line on the admit channel; empty stdout. Exit 0 every time |
| 13 | The wrapper reaches the script | run `.claude/hooks/ci-capacity.sh` with row 1's JSON against a fixture | the same deny JSON |
| 14 | The hook is registered | read `.claude/settings.json` | one PreToolUse `Bash` entry runs `run-hook.sh ci-capacity.sh`, with no `if:` and `"timeout": 60` |
| 15 | A crash inside the script denies a start | an injected `RuntimeError` in the push classification (step 4), then in `decide`; command `gh pr create` | the NOT RUN deny both times (round-1 M1) |
| 16 | A script that cannot start does not deny, and says so (Phase 6, round-3 C1) | the REAL wrapper pointed at a script path that does not exist, then at a stub that exits 3 after printing a deny JSON; commands `gh pr create`, `gh pr merge 7 --squash`, `git status` | exit 1 every time; stdout EMPTY every time (the stub's JSON is not passed on); stderr holds `NOT RUN` and the path |
| 17 | The deadlines fit the timeout | `LOCK_DEADLINE_S`, `INVOCATION_DEADLINE_S`, and the settings entry's `timeout` | `LOCK_DEADLINE_S < INVOCATION_DEADLINE_S < timeout`; the case fails if any number changes alone |
| 18 | The override passes CANNOT RUN at the hook | fake rc 1 on the runs query, `ALLOW_CI_OVER_CAPACITY=1 gh pr create` | no deny; the NOT RUN line on the admit channel; no reservation written (P12) |
| 19 | A failed single-start command releases its reservation (only if P15 is built) | `--hook` admits `gh pr create` with `tool_use_id` `t1` and another start with `t2`; `--fail-hook` with `t1` | `t1`'s record is gone; `t2`'s stays |
| 20 | A failed compound command keeps its reservations (only if P15 is built) | row 11's command, both admitted, then `--fail-hook` | both records stay |
| 21 | A trigger word that starts nothing passes the REAL wrapper (round-2 F1) | at the limit, and again with the fake `gh` failing: `.claude/hooks/ci-capacity.sh` run as a process with the hook JSON of `python3 scripts/batch-ci.py plan --push`, of `gh pr view 7 --json number -q .number` (proof (a), round 7: `git commit -m "push fix"` now counts, Task 3 row 30), of `gh pr merge 7 --squash` | the wrapper exits 0 with empty stdout (no deny) in all six runs; the reservation file is byte-identical to before |
| 22 | A `gh` global option reaches the gate (round-2 F4) | at the limit, `--hook` with `gh -R owner/repo pr create --fill` | a deny naming the in-flight pull request |
| 23 | The shell files hold no decision (Phase 6) | read `.claude/hooks/ci-capacity.sh` as text; then run it with a stub script that prints one deny JSON line and exits 0 | the text holds neither `permissionDecision` nor `ALLOW_CI_OVER_CAPACITY` nor the word `deny`; the stub's line comes out byte-identical |
| 24 | An older linked worktree runs the MAIN checkout's gate (P17, round-2 F2; in `check-run-hook.py`) | a real main checkout holding a probe `ci-capacity-probe.sh` that prints a marker; a linked worktree whose checkout lacks it; `run-hook.sh ci-capacity-probe.sh` from the worktree | the main copy's marker; exit 0 — never the NOT RUN exit 1 |
| 25 | A main checkout lacking the gate does not deny (P17, Phase 6; in `check-run-hook.py`) | `run-hook.sh ci-capacity-missing.sh` where no checkout holds it, stdin the hook JSON of `gh pr create`; then of `gh pr merge 7 --squash`; then of `ls` | exit 1 with the NOT RUN stderr line and EMPTY stdout, all three times |
| 26 | The override passes a crash (round-3 C1) | an injected `RuntimeError` in the push classification, then in `decide`, then the lock held past its deadline; command `ALLOW_CI_OVER_CAPACITY=1 gh pr create` each time | no deny; the NOT RUN line on the admit channel; no reservation written |
| 27 | A parser crash is UNKNOWN, and the override still passes | an injected `RuntimeError` in the Task 3 parser; `gh pr merge 7 --squash`, then the same with the override prefix, then `ls` | the NOT RUN deny (the stated bound); no deny; empty stdout |
| 28 | One mapping, every cell | `answer`'s final mapping called directly with each combination of `starts` (none, some, UNKNOWN), `outcome` (ADMIT, REFUSE, CANNOT RUN) and `override`: 18 cells, compared with a literal table written in the case | equal; a deny in exactly 5 cells (some+REFUSE, some+CANNOT RUN, and UNKNOWN with each of the three outcomes, all without the override); no deny in any of the 9 override cells or the 6 known-none cells |
| 29 | A wrapper the reader does not read reaches the gate (round-4 B2, round-5 R5-1) | at the limit, `--hook` with `env -u FOO gh pr create --fill`, then `sudo gh pr create --fill`, then `bash -c 'gh pr create --fill'` | a deny naming the in-flight pull request, three times |
| 30 | An `unread` start reserves nothing below the limit and is refused at it (P19) | `--hook` with `rg -n 'git push' docs`, below the limit; then the same command at the limit | no deny, the reservation file byte-identical to before, and no `--release` in the admit lines; then a deny naming the in-flight pull request and `ALLOW_CI_OVER_CAPACITY=1`, the file again byte-identical |
| 31 | A command that stores a start and executes it reaches the gate (round 7 F1) | at the limit, `--hook` with `git commit -a -m 'git push origin HEAD:refs/heads/feat2' && git log -1 --format=%s ⏐ sh` | a deny naming the in-flight pull request |
| 32 | A spliced spelling of a start reaches the gate (round-8 BLOCKER; round-10 BLOCKER; round-12 BLOCKER; P20, P21) | at the limit, `--hook` with `g\it push origin feat` (a clean push to another pull request's branch, row 1's world), `g\h pr create --fill`, `'g'it push origin feat`, `"g"h pr create --fill`, then the r10 Codex command exactly, `# $'⏎g$'\x68' pr create --fill`, then the r12 Codex command exactly, `g$'\c@junk'h pr create` | a deny naming the in-flight pull request, six times |

- [ ] **Step 1: [COORDINATOR] Measure the two hook seams** (P11, P15). A subagent cannot do this: hooks are
      read at session start. In a scratch directory, write a settings file registering (a) a PreToolUse
      `Bash` hook that prints `additionalContext` holding a sentinel word and logs its stdin, (b) a
      PostToolUse and a PostToolUseFailure `Bash` hook that log their stdin. Run
      `claude -p --settings <scratch.json> --allowedTools Bash "Run: echo hi; then run: false; then report any sentinel word you were shown"`
      and record the Claude Code version (`claude --version`). `--allowedTools Bash` is pinned (round-3 C6;
      the flag is in `claude --help`): without it a headless call may be denied by the user's own settings,
      and a denied call fires no Post event (RECORDED from the documentation, not measured).
      **NOT RUN, not a FAIL, IF** the PreToolUse log is empty, or holds no entry for `echo hi` and for
      `false`: the hook never fired (settings not loaded, the tool denied, a wrong matcher). Fix the harness
      and re-run. Only a LOGGED PreToolUse can fail either claim below.
      **FAILS IF** (P11) the PreToolUse was logged and the sentinel is not in the answer. Then S1 STOPS here (round-2 F5): write the
      observation and the version into backlog #811, and notify the owner in one line with the question
      "PreToolUse additionalContext does not reach the model on Claude Code <version>; ship S1 with the
      queue-rule line delivered on a PostToolUse channel (a new design with its own per-call correlation), or
      ship it without the line, or wait?" No task after this step is dispatched until the owner answers.
      **FAILS IF** (P15) the logged PreToolUse and PostToolUseFailure inputs of the `false` call do not carry
      one equal, non-empty `tool_use_id`, or PostToolUseFailure does not fire for it — then `--fail-hook` and
      rows 19–20 are not built. Record both results, the version, and the scratch files' text in the script's
      docstring.
- [ ] **Step 2: Write rows 1–32 (without P15, every row but 19–20) as failing cases.** Rows 24–25 go in
      `check-run-hook.py`'s self-test, over its real `git worktree add` worlds.
- [ ] **Step 3: Run the self-test.** Expected: rc 1 on the new cases only.
- [ ] **Step 4: Implement `answer`, `--hook`, the wrapper, the `run-hook.sh` exception (P17) and the settings
      entry** (and, with P15, `--fail-hook`, its wrapper, and a PostToolUseFailure `Bash` entry with no `if:`).
      `run-hook.sh` changes take effect only from the main checkout, after the merge (its own L2). The
      PreToolUse settings entry:

```json
{
  "type": "command",
  "command": "bash \"${CLAUDE_PROJECT_DIR:-.}\"/.claude/hooks/run-hook.sh ci-capacity.sh",
  "timeout": 60
}
```

- [ ] **Step 5: Run the self-test**, then `python3 scripts/check-run-hook.py --self-test` and
      `bash .claude/hooks/block-default-branch-push.sh --self-test`. Expected: rc 0 each (the push hook is
      unchanged). Hooks on one event may run in parallel (RECORDED, Claude Code documentation; not measured):
      no ordering between this hook and the push hook is assumed anywhere.
- [ ] **Step 6: Manifest.**

| Edit | Case |
|---|---|
| `--hook` prints nothing on REFUSE | row 1 (`gh pr create`) |
| the refusal omits the override's name | row 2 |
| CANNOT RUN prints nothing | row 8 |
| the override check is always true | row 1 (`gh pr reopen 7`) |
| `pr-ready` is dropped from the commands read | row 1 (`gh pr ready 7`) |
| `rerun` is dropped from the commands read | row 1 (`gh run rerun`) |
| a compound command stops at its first `Start` | row 11 |
| reservations are written per start, before every start is decided | row 11 |
| `pr-ready` writes a reservation | row 10 |
| the broad `except` returns no output | row 15 |
| the wrapper passes the script's stdout on when the script exits non-zero | row 16 |
| the override passes only REFUSE at the hook | row 18 |
| `--fail-hook` releases every reservation, not those with its `tool_use_id` (only with P15) | row 19 |
| step 4 runs, and its CANNOT RUN denies, when `starts` is known and none | row 21 (`gh pr merge`, `gh` failing) |
| the override is read after step 4 (a crash loses it) | row 26 |
| UNKNOWN `starts` is read as none | row 27 (first command) |
| the mapping denies under the override on CANNOT RUN | row 28 |
| a triggered segment the reader cannot read yields no `Start` | row 29 (second command) |
| an `unread` start writes a null-branch reservation (P18's old price) | row 30 (below the limit) |
| an `unread` start is exempted from the count, as if it started nothing | row 30 (at the limit) |
| round 6's proof (b) is restored for `git commit` (the Task 3 mutation, seen through the hook) | row 31 |
| reading B is dropped (the Task 3 mutation, seen through the hook) | row 32 (fifth command) |
| the early return tests round 7's pattern (the substring `push` or `\bgh\b`) | row 32 (second command) |
| (`run-hook.sh`) the `ci-capacity*` case arm is removed (the cwd's checkout is used) | row 24 |
| (`run-hook.sh`) a missing `ci-capacity*` hook takes the `usage-pace-*` fixed-JSON answer | row 25 |

      ⚠ `check-plan-code.py --mutate` mutates `scripts/<stem>.py` only, never a shell file (the docstring of
      `scripts/check-run-hook.py` says so). The rows above that edit a SHELL file — the wrapper row (16)
      and the two `run-hook.sh` rows — are applied as in-self-test mutants, the way
      `check-run-hook.py` already kills `run-hook.sh`'s: `ci-capacity.py --self-test` copies the wrapper,
      applies each edit, runs the named case against the copy and fails if it stays green; the two
      `run-hook.sh` mutants join `check-run-hook.py`'s own set.

- [ ] The standard per-task footer.

## Task 6: What is printed beside an admit

**Files:** Modify `scripts/ci-capacity.py`, `scripts/mutations/ci-capacity.json`.

**Consumes:** Task 5. **Produces:** the light-run lines and the queue-rule line in `Answer.lines`.

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Light runs in flight are printed | an admit while a `schedule` run of `CI`, a master push and a `strace-measure` run are in flight | three lines, each with the workflow, the event and the table's job count for it |
| 2 | Nothing light in flight | an admit, nothing else in flight | no light-run line |
| 3 | The queue-rule line | an admit for branch `a`; open pull request `b` is not merged, its latest `CI` pull-request run concluded `success`, and `git merge-tree --write-tree <a> <b>` exits 1 | one line naming `b`'s pull request: merge it first, or this run is voided when it merges |
| 4 | No line when the two do not conflict | same, `merge-tree` exits 0 | no line |
| 5 | No line when `b`'s latest run is not green | conclusion `failure`; then still in flight | no line |
| 6 | `b`'s head is not in the local object store | the fake row names a sha the fixture lacks | a line saying NOT RUN for that pair, never silence |
| 7 | The line is advice | row 3 | the verdict is still `ADMIT` |
| 8 | "Latest" is by creation time | `b` has an older `success` and a newer `failure` | no line |
| 9 | The lines also ride a refusal | a refusal while the nightly sweep is in flight | the reason contains the light-run line |

- [ ] **Step 1: Write rows 1–9 as failing cases.** Row 3 and row 4 are built in one case with two worlds.
- [ ] **Step 2: Run the self-test.** Expected: rc 1 on the new cases only.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run the self-test.** Expected: rc 0.
- [ ] **Step 5: Manifest.**

| Edit | Case |
|---|---|
| the light-run lines are not appended | row 1 |
| the queue-rule test accepts any conclusion | row 5 |
| the queue-rule test treats `merge-tree` exit 0 as a conflict | row 4 |
| a missing object prints nothing | row 6 |
| "latest" takes the first row, not the newest | row 8 |
| a queue-rule line turns the verdict into `REFUSE` | row 7 |

- [ ] The standard per-task footer.

## Task 7: `batch-ci.py` asks for itself

**Files:** Modify `scripts/batch-ci.py`, `scripts/mutations/batch-ci.json`. Modify `scripts/ci-capacity.py`
only to expose its argument parser as `parse_args(argv)`.

**Consumes:** Task 4's `--ask` and `--release`. **Produces:** two call sites and one release.

**Where.** The gate's path is built from the script's own root (`root / "scripts" / "ci-capacity.py"`), never
a cwd-relative `scripts/ci-capacity.py` (round-1 M6). In `plan`, after the `if not push:` DRY RUN return and
BEFORE the `_git(run, root, "push", …)` of the batch branch: `run(["python3", <gate>, "--ask", "batch",
"--branch", branch, "--sha", <the batch commit>, "--holder", "batch-ci"])`. In `land`, before its first merge
and only when `do_land` is true: `--ask land --holder batch-ci-land:<branch>` (branch null, Task 4). `_refresh`
does NOT ask: the admission at the start of `land` covers its one push. After `_refresh`'s push succeeds,
`land` runs `--bind <id> --branch <member head> --sha <pushed sha>`, so the reservation ends when that run
appears (round-1 X1). When `land` returns without having called `_refresh`'s push, it runs `--release <id>`
with the id the ask printed. Because the hook reads any `batch-ci.py` invocation as no start (Task 3 row 30),
the script is gated exactly once. rc 1 is `STOP — CI capacity: …` and returns 1 with nothing
pushed or merged; rc 2 is the script's existing `CANNOT RUN — … Treat this as NOT RUN.` with rc 2. The
override reaches the child through the environment (P1).

**Enumerated Behaviors** (driven through `main(argv, run=fake)`, as the script's existing cases are)

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | The batch push asks first | a pushing run; the fake admits | the ask argv is recorded BEFORE the push argv |
| 2 | Refused, it pushes nothing | the fake answers the ask with rc 1 | rc 1; output begins `STOP`; no push argv was run |
| 3 | A dry run does not ask | no push flag | no ask argv |
| 4 | `land` asks once, before its first merge | two members, both clean; the fake admits | exactly one ask; it precedes the first `gh pr merge` argv |
| 5 | `land` refused at its start merges nothing | the fake answers rc 1 | rc 1; `STOP`; no merge argv, no push argv |
| 6 | An admitted `land` is not asked again at its refresh, and binds | two members; the second is DIRTY after the first lands | one ask in total; the refresh push argv runs; then one `--bind <id>` argv naming that member's head and the pushed sha; no release |
| 7 | `land` releases when it exits without a refresh | row 4; then a `land` that stops on an existing STOP path after the ask | one `--release <id>` argv with the id the ask printed, in both |
| 8 | The gate cannot run | the fake answers rc 2 | rc 2; `CANNOT RUN`; nothing pushed or merged |
| 9 | A `land` that only reports (`do_land` false) does not ask | the report form | no ask argv |
| 10 | The argv is the gate's real grammar | each argv this script builds, parsed by `ci-capacity.py`'s `parse_args` (loaded by path) | each parses; a misspelled flag would not |
| 11 | The ask is skipped by nothing else | a pushing run with every optional flag the script has | row 1's order still holds |
| 12 | The composed path: the REAL gate decides (spec §5.4, "seeded by running the script") | `main([... "plan", "--push"], run=router)`, where `router` sends any argv naming `ci-capacity.py` to the real `ci_capacity.main(argv[2:], run=fake_gh)` (loaded by path) and records every other argv; `fake_gh` shows one heavy run in flight; then none | rc 1, `STOP`, no push argv; then rc 0 with the push argv after the ask (round-1 M6) |
| 13 | The gate path does not depend on the cwd | row 1 run with the process cwd set to a temporary directory | the ask argv names `<root>/scripts/ci-capacity.py` |

- [ ] **Step 1: Write rows 1–13 as failing cases** in `batch-ci.py`'s self-test.
- [ ] **Step 2: Run** `python3 scripts/batch-ci.py --self-test`. Expected: rc 1 on the new cases only.
- [ ] **Step 3: Implement the two asks and the release.**
- [ ] **Step 4: Run both self-tests.** Expected: rc 0 each.
- [ ] **Step 5: Manifest** (`scripts/mutations/batch-ci.json`).

| Edit | Case |
|---|---|
| the ask before the batch push is removed | row 1 |
| a refusal before the batch push is ignored (rc not read) | row 2 |
| the ask in `land` moves after the first merge | row 4 |
| a refusal in `land` is ignored | row 5 |
| `_refresh` asks again and stops on rc 1 | row 6 |
| the release is removed | row 7 |
| rc 2 from the ask is treated as an admit | row 8 |
| the `--bind` after the refresh push is removed | row 6 |
| the ask argv uses `--status` in place of `--ask batch` (rc 0 whatever the count) | row 12 |
| the gate path is the cwd-relative `scripts/ci-capacity.py` | row 13 |

- [ ] The standard per-task footer, with `--only scripts/batch-ci.py` as a second mutation run.

## Task 8: Layer 4's line — more heavy runs than the limit

**Files:** Modify `scripts/check-stalled-work.py`, `scripts/mutations/check-stalled-work.json`.

**Consumes:** `gh_in_flight`, `heavy_in_flight`, `load_table` from `ci-capacity.py`, loaded by path (P7).
This line asks one question, how many heavy runs are in flight, so it calls the completeness source alone:
five `--status` queries, issued together by `run_all`, and NOT `gh_recent` (second Phase 6, R5-3: six serial
calls did not fit this hook's 15-second `DEADLINE_S`). What it gives up is a run whose status word is not
among the five; the gate still sees that one within the recent 100.
**Produces:** one new state, `OVER-CAPACITY`, in `STALLED_STATES` and in the FIRST tier of `HOOK_TIERS`
(it is waste happening now), and a `runs=` parameter on `collect` (`scripts/check-stalled-work.py`, beside its
`prs=`), threaded through `run` and `main` as `prs=` is. The runs call goes through `collect`'s `Budget`
(`b.call`), never `ci-capacity.py`'s own default runner and deadline (round-1 L5).

**The line.** `OVER-CAPACITY: <n> heavy CI runs in flight, limit <limit>: <branch> run <id>, …`, the runs in
KEEP order — in progress before queued, then the earlier start (createdAt: the run fields carry no startedAt),
then the lower id — with the action `cancel down to the limit, keeping run <id>, … (running first, then
oldest): gh run cancel <id>; …`, which keeps the first `<limit>` runs and names ONLY the excess (round-1
fold, R1-CX-B2 + R1-CL-M3: cancelling a running run throws its work away). Its age is since the limit was
first exceeded, clamped at 0. Reservations are not counted here: this line reports
what GitHub is running. The five queries run inside a SHARE of the hook's `Budget` (half its deadline, R1-CL-M2:
a slow query is one NOT RUN note, never the whole check CANNOT RUN), each through `b.call`
from its own thread (`Budget.call` holds no shared state but the deadline it reads; MEASURED: five 1-second
children through it from five threads returned in about 1 second, and five 5-second children against a
1-second `Budget` raised `CannotRun`).

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | Two heavy runs in flight, limit 1 | injected `runs` returning two | one `OVER-CAPACITY` line naming both runs |
| 2 | One heavy run | one | no such line |
| 3 | Light runs do not count | one heavy run plus the nightly sweep and a master push | no such line |
| 4 | The limit is the table's | a fixture table with limit 2, two heavy runs; then three | no line; then a line |
| 5 | The runs query cannot run | the REAL `ci_capacity.gh_in_flight` (loaded by path) given a fake `run` returning rc 1, so the exception raised is `ci_capacity.CannotRun`, not this script's own `CannotRun` class | one line saying the heavy-run count was NOT RUN and why; every other line of the check is unchanged (round-1 M5: the handler catches the class the real path raises) |
| 6 | The line survives the hook's line cap | `--hook` with nine other items | the `OVER-CAPACITY` line is among the lines printed |
| 7 | Branch names are shaped | a run whose branch holds a plan-like slug | the printed text passes through `shape` |
| 8 | The count is the gate's count | the same runs list given to `ci-capacity.heavy_in_flight` and to this line | the two numbers are equal, at two different lists in ONE case |
| 9 | The line asks five queries, together (second Phase 6, R5-3) | the REAL `ci_capacity.gh_in_flight` given a fake `run` that records each argv and waits on a `threading.Barrier(5, timeout=5)` | exactly five argvs, each with `--status`, none without; the call returns (a sixth or a serial call breaks the barrier) |

- [ ] **Step 1: Write rows 1–9 as failing cases** in `check-stalled-work.py`'s self-test.
- [ ] **Step 2: Run** `python3 scripts/check-stalled-work.py --self-test`. Expected: rc 1 on the new cases only.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run it.** Expected: rc 0, the docstring's count raised by the number of new cases.
- [ ] **Step 5: Manifest** (`scripts/mutations/check-stalled-work.json`).

| Edit | Case |
|---|---|
| the comparison `> limit` becomes `>= limit` | row 2 |
| the line counts every run in flight, not the heavy ones | row 3 |
| the limit is the literal 1 | row 4 |
| `CannotRun` from the runs query prints nothing | row 5 |
| `OVER-CAPACITY` moves to the last tier | row 6 |
| the line calls `gh_runs` (six queries) instead of `gh_in_flight` | row 9 |

- [ ] The standard per-task footer, with `--only scripts/check-stalled-work.py`.

## Task 9: Registration, the reworded rule, and the slice's gates

**Files:** `docs/dev-process.md`, `docs/process-checklists.md`, `scripts/sweep-costs.json`, the registries
below, and the **[COORDINATOR]** files.

- [ ] **Step 1: Reword the draft-pull-request rule** (§5.2's last paragraph). In `docs/dev-process.md`, the
      `scripts/check-plan-code.py` row of *What is mechanically enforced* ends "open a DRAFT PR at slice
      start". Replace those words with: "open a DRAFT PR once `ci-capacity.py --status` shows no heavy run in
      flight (the gate refuses it otherwise)". Add ONE pointer row to the same table:
      `.claude/hooks/ci-capacity.sh` + `scripts/ci-capacity.py` — "a command that would start a second heavy
      CI run is refused (`ALLOW_CI_OVER_CAPACITY=1`); best-effort, the bound is in the script". Put the full
      row (the command table of §5.1, the bound of §5.4, P1–P8) in `docs/process-checklists.md` →
      *Mechanically enforced checks — the full rows*.
- [ ] **Step 2: Price the new target.** Time `python3 scripts/ci-capacity.py --self-test` three times, take
      the median, multiply by 1.44, round up, and add the `scripts/ci-capacity.py` row and its `hand-timed:`
      source line to `scripts/sweep-costs.json`, in the form of the `scripts/check-regen-features-hook.py` row.
      Re-price `scripts/batch-ci.py` and `scripts/check-stalled-work.py` the same way if their self-tests
      grew by more than a second.
- [ ] **Step 3: Run each registry and do what its message says.** Each is a separate command; read each rc.
      `python3 scripts/check-selftest-counts.py --changed`; `python3 scripts/check-ratchet-contract.py`;
      `python3 scripts/check-guard-coverage.py`; `python3 scripts/check-fixture-variation.py`;
      `python3 scripts/check-shipping-sets.py --map docs/marketplace/components.json`; `python3 scripts/check-plan-code.py --self-test`
      (its shipped-manifest list names every manifest). Expected: rc 0 each after the entries they ask for.
- [ ] **Step 4: [COORDINATOR]** Add the pin for `scripts/ci-capacity.py` (and raise the pins of the two
      extended manifests) in `scripts/mutations/expected_mutations.py`. Append the growth line to
      `scripts/sweep-growth.jsonl` with the seconds Step 2 measured. Add the `ci-capacity self-test` step to
      `.github/workflows/ci.yml` beside the `check-agent-long-call self-test` step.
- [ ] **Step 5: Run the document and PR-only gates**, each as its own command:

```bash
python3 scripts/check-docs.py
python3 scripts/check-anchors.py
python3 scripts/check-plan-file-tags.py
python3 scripts/check-reference-namespace.py --base origin/master
python3 scripts/check-doc-citations.py --base origin/master
```

      Expected: rc 0 each. The two `--base` gates read the COMMITTED tree: commit first.
- [ ] **Step 6: [COORDINATOR]** In `docs/backlog.md`, mark backlog #811's interim rule ("CI runs on the FRONT
      pull request only while landing a queue") as replaced by the gate and the queue rule, and tick S1 in
      the roadmap, in this slice's pull request. Open the pull request when
      `python3 scripts/ci-capacity.py --status` shows no heavy run in flight.
- [ ] **Step 7: Activation, then the live check, once, after the merge** (round-1 M4). Hooks are read from the
      main checkout at session start. First fast-forward the main checkout to the merged master, then confirm
      the hook is LIVE in the running session (`/hooks` lists `ci-capacity.sh`, or the owner restarts the
      session; a hook not live makes this check NOT RUN — activation, never a FAIL of the logic). Then, with a
      heavy run in flight, type `gh pr create --draft --fill` on a scratch branch. **FAILS IF** no refusal is
      printed, or the refusal names no pull request. Repeat the command with the cwd in a linked worktree cut
      BEFORE the merge (it lacks the hook): **FAILS IF** no refusal is printed (P17, round-2 F2). Record the
      commit it was verified against, and how
      activation was confirmed, in the pull request's merge note.

---

# Slice S1b — GitHub's group behind the gate

S1b starts only after S1 is merged. Its first task is a measurement, and the slice stops there if it fails or
is INCONCLUSIVE twice. It ships as TWO pull requests (round-1 M4): S1b-1 is Task 11 alone, verified live;
S1b-2 is Task 12's `ci.yml` change, merged only after S1b-1 is merged AND active in the coordinator's session
(Task 11 Step 7).

## Task 10: The probe (runs FIRST)

**[COORDINATOR]** for Steps 1–7 — they touch GitHub and a workflow file. Nothing in the repository's master
changes. No single wait over about 270 seconds: the observation is a background poll the coordinator reads.
Step 0 is a subagent's.

**What it measures** (§5.5, "NOT MEASURED"): on this account, do two heavy runs in ONE group run one at a
time, when one of them is started from GitHub's web page. The nightly-schedule clause is NOT measured here: a
`schedule` run uses master's `ci.yml`, whose key the probe branches cannot change, so no probe outcome could
fail it (round-1 H5). It is owed to Task 13 Step 3, and S1b merges with it unmeasured until then.

**Positive evidence is required** (round-1 X3, H5). Two runs only, so the one-pending rule (a third start
cancels a waiting one) cannot hide the result. **No re-run is used** (round-2 F7): the web-page start is the
OPENING of a pull request, a fresh run whose `attempt` is 1, so each run's `createdAt` is the moment it was
requested, with no dependence on how GitHub stamps a re-run.

**The verdict is code, tested on fixtures** (round-2 F6, F7), **and it is a lookup, not a rule list** (Phase 6
architecture review, round-3 C2). `overlap_verdict(a, b, samples)` in `scripts/ci-capacity.py` reads two runs
(`createdAt`, `attempt`, `conclusion`, and each job's `status`, `startedAt`, `completedAt`) and the poll
samples, and returns one word. EARLY is the run with the earlier `createdAt`, LATE the other; E_end is the
latest `completedAt` of EARLY's jobs; L_start the earliest `startedAt` of LATE's jobs.

Two guards come first, as before:

1. `INCONCLUSIVE` if either run's FINAL `status` is not `completed` (the poll ended first — S1b-1 round 1: a
   final view whose listed jobs are done can still grow jobs), either `attempt` is not 1, any of those timestamps
   is missing, either run has no job with a `startedAt`, or `LATE.createdAt >= E_end` (LATE was not requested
   while EARLY was in flight). A job whose `conclusion` is `skipped` never ran and is left out of E_end and
   L_start.
2. `CANCELLED` if either conclusion is `cancelled`.

**`startedAt` is a start time only in a FINAL view** (MEASURED 2026-12-06 on run 47659165981, S1b-1 round 1): a
job still `queued` for a runner carries `startedAt` ≈ its run's `createdAt` (14:09:39 for a run created 14:09:38),
rewritten when it starts (job 146112486877: 14:09:39 while `queued`, 14:19:30 at `in_progress`); an unfinished
job's `completedAt` is gh's zero time `0001-01-01T00:00:00Z`. So a SAMPLE's shape is read from job `status`,
never from `startedAt`; E_end and L_start come from the final views only.

Then the evidence is reduced to a SET, and the word is read from the set. Each sample taken while EARLY's RUN was
not `completed` and LATE's run was not `completed` has exactly one SHAPE (S1b-1 round 2: the window is the RUN's
status, not "EARLY had a job `in_progress`" — EARLY between jobs while LATE runs is overlap, and discarding that
sample let a requeued LATE read HELD). A job whose `conclusion` is `skipped` never ran and is left out of a
sample's jobs too:

- `NOJOB`: LATE has no (non-skipped) job yet — the shape of a run waiting on its group (RECORDED from GitHub's
  documentation, not measured: it is the premise the probe tests);
- `QUEUED`: LATE has at least one job and every one of them is `queued`, `waiting`, `pending` or `requested` —
  waiting for a RUNNER (20 slots, 39 jobs a run: plausible);
- `RUNNING`: a job of LATE is `in_progress` or `completed`.

A view of either run, on any line, that lacks a string `status` or a `jobs` list, or holds a job that is not an
object or whose `status` is not one of the six above, is not evidence: the reader stops with CANNOT RUN naming
the line (never reads it as `NOJOB` or `QUEUED`).

`shapes` is the set of shapes seen, plus `RUNNING` when `L_start < E_end` (the final timestamps are evidence
of the same kind as a sample). The verdict is one lookup on that set, total over its 8 possible values:

| `shapes` | Word |
|---|---|
| holds `RUNNING` (4 sets) | `OVERLAPPED` |
| exactly `{NOJOB}` | `HELD` |
| exactly `{QUEUED}` | `STARVED` |
| `{NOJOB, QUEUED}`, or empty | `INCONCLUSIVE` |

There is no order among these rows and no "at least one sample" clause, so a log that shows LATE in two
waiting shapes cannot be `HELD`: `HELD` is set EQUALITY. That is what round-3 C2 found possible, and what a
grace period would only have moved (how long is long enough for jobs to appear is not known).

| # | Fixture | Expected |
|---|---|---|
| 1 | held: LATE created during EARLY, every in-window sample `NOJOB`, L_start after E_end | `HELD` |
| 2 | overlapping: L_start before E_end | `OVERLAPPED` |
| 3 | starved: L_start after E_end, every in-window sample `QUEUED` | `STARVED` |
| 4 | LATE created after E_end | `INCONCLUSIVE` |
| 5 | LATE's `attempt` is 2 | `INCONCLUSIVE` |
| 6 | a job's `completedAt` missing | `INCONCLUSIVE` |
| 7 | EARLY `cancelled`, timestamps otherwise as row 2 | `CANCELLED` |
| 8 | the order of `a` and `b` swapped in rows 1 and 2 | the same words (EARLY is by `createdAt`, not by argument) |
| 9 | L_start exactly equal to E_end, with row 1's samples | `HELD` (the boundary is `<`) |
| 10 | runner starvation behind one early sample (round-3 C2): one `NOJOB` sample, then 63 `QUEUED`, L_start after E_end | `INCONCLUSIVE` |
| 11 | row 10 with the `NOJOB` sample LAST | `INCONCLUSIVE` (a set has no order) |
| 12 | every one of the 8 subsets of the three shapes, given to the lookup directly and compared with a literal table written in the case | equal: 4 `OVERLAPPED`, 1 `HELD`, 1 `STARVED`, 2 `INCONCLUSIVE` |
| 13 | no in-window sample, L_start after E_end | `INCONCLUSIVE` (no evidence is never `HELD`) |
| 14 | every sample `NOJOB`, but L_start before E_end | `OVERLAPPED` (the timestamps are evidence too) |

Rows 1–14 were run on a transcription of the lookup before this text was committed (scratch `ov2.py`, rc 0),
and the old rule ("`NOJOB` is in the set") gives `HELD` on row 10's set. That shows the table is consistent
with the fixtures. It does not show the implementation will match the table: Step 0's cases do.

- [x] **Step 0 (subagent, on the S1b-1 branch, before Step 1):** write rows 1–14 as failing cases in
      `ci-capacity.py`'s self-test, implement `overlap_verdict` and `--overlap-verdict <log.jsonl>` (prints the
      word, the six timestamps and the set of shapes with a count of samples per shape; rc 0 for any word,
      rc 2 for an unreadable log), run the self-test (rc 0), and add to the manifest: `<` becomes `<=` in the
      `RUNNING` timestamp test (row 9); `HELD` is membership, not equality (row 10); `NOJOB` and `QUEUED` are
      one shape (row 3 reads `HELD`); an empty set reads `HELD` (row 13); the `attempt` test is dropped
      (row 5); EARLY is the first argument (row 8). The standard per-task footer. It ships with S1b-1.
- [x] **Step 1:** Cut two scratch branches from master, `probe-group-a` and `probe-group-b`. On each, change
      ONLY `ci.yml`'s `concurrency:` block to the block in Task 12, and add one differing comment line so the
      two heads differ. Push both: a push to a branch that is neither master nor `batch/**` starts no `CI` run
      (`ci.yml`'s `push: branches:`), so nothing runs yet.
- [x] **Step 2:** Open pull request A with `gh pr create` (under the override). Its run is P.
- [x] **Step 3:** Within 60 seconds of P's creation, open pull request B for `probe-group-b` from GitHub's web
      page. Its run is Q (§5.5: two heavy starts within a minute, one from the web page). Start nothing else on
      A or B until Step 5.
- [x] **Step 4:** Start a background poll (every 15 seconds, until both P and Q are `completed` or 120 minutes
      pass) that appends one JSON line `{"at": <epoch>, "runs": {<P>: …, <Q>: …}}` of
      `gh run view <id> --json attempt,status,conclusion,createdAt,jobs` to a raw log — a line is appended only
      when BOTH calls succeeded and printed JSON (a failed call skips that poll; written in, it would make the
      reader stop with CANNOT RUN and cost the probe: S1b-1 round 3, L-2). Keep the raw log. The
      LAST line of the log holds both runs' final views (one line naming both, the same shape as every other
      line — the reader takes the last line as final), then run
      `python3 scripts/ci-capacity.py --overlap-verdict <log>` from the S1b-1 branch.
- [x] **Step 5:** Close both pull requests and delete both branches.
- [x] **Step 6:** Write the result into this plan under *Probe result*: the date, P's and Q's ids, each branch's
      commit, the six timestamps the verdict printed, and the word. Before recording `HELD`, read the raw log
      for two shapes the reader does not weigh (S1b-1 round 3, both LOW): (L-1) a `NOJOB` sample whose LATE run
      status is already `in_progress` — GitHub started LATE but listed no job yet, so that `NOJOB` is not group
      evidence; record how many `NOJOB` samples had LATE `queued` vs `in_progress`, and a `HELD` resting only on
      `in_progress` ones is INCONCLUSIVE; (L-3) a LATE job cancelled while queued keeps its placeholder
      `startedAt` and reads `OVERLAPPED` — a false FAIL; check any `OVERLAPPED` against job conclusions first.

**PASS** only on `HELD`. **The probe FAILS** on `OVERLAPPED` — the observation a per-ref (broken) group
produces: P and Q each start at once. **INCONCLUSIVE** on `STARVED`, `CANCELLED` or `INCONCLUSIVE`, or if the
poll ended before both completed. An INCONCLUSIVE probe is repeated once; a second INCONCLUSIVE is treated as
a FAIL for Step 7 (S1b is not built) and the gap is written in backlog #811.

- [ ] **Step 7: On a FAIL, stop.** S1b is not built; the result is option A of §9 Q1 with its stated bound.
      Record the failing observation in backlog #811 and notify the owner in one line.

### Probe result

**PASS — `HELD`, 2026-12-06.** Run first, on the S1b-1 reader as merged (PR #709, squash 1a16a92e).

| | P (EARLY) | Q (LATE) |
|---|---|---|
| Pull request, branch, commit | PR #710, `probe-group-a`, 50490084 | PR #711, `probe-group-b`, 3f98430b |
| Opened by | `gh pr create` (override), 10:37:31 PST | the web page's Create button, clicked in the owner's Chrome ~17 s later |
| Run id, attempt | 47686420074, 1 | 47686448643, 1 |
| `createdAt` | 2026-12-06T18:37:33Z | 2026-12-06T18:37:51Z |
| first job start → last job end | E_start 18:37:36Z → E_end 19:30:41Z | L_start 19:30:44Z → L_end 20:18:53Z |
| conclusion | failure (`verify` + 9 sweep shards; this probe's own ci.yml edit, not judged) | failure (`verify`) |

- **Reader output:** `HELD`; shapes `NOJOB 171, QUEUED 0, RUNNING 0` (171 in-window samples of 316 lines);
  `RUNNING from the timestamps (L_start < E_end): no`. Q started 3 s after P's last job ended.
- **L-1:** all 171 `NOJOB` samples had Q's run status `pending` (P `queued` 125, P `in_progress` 46); **none**
  had Q `in_progress`. The `HELD` does not rest on a started-but-unlisted LATE run.
- **L-3:** no `OVERLAPPED`, so no cancelled-while-queued check was needed.
- **Bound:** one pair, one web start, one day; it shows the group holds a web-page start behind a `gh` start,
  not that GitHub always will. Both PRs were closed and both branches deleted (Step 5) on 2026-12-06.
- Step 7 does not apply. Task 11 proceeds.

## Task 11: Push first, cancel after (pull request S1b-1)

**Files:** Create `.claude/hooks/ci-capacity-post.sh`. Modify `scripts/ci-capacity.py`,
`.claude/settings.json`, `scripts/mutations/ci-capacity.json`.

**Consumes:** `Start.replaces` (Task 3), the lock (Task 4), Task 5 Step 1's seam result. **Produces:**
`--post-hook`, and the pending-cancel record `{"tool_use_id", "branch", "sha", "remote", "run_ids", "at"}` in
`<git common dir>/concurrency/ci-pending-cancels.json`.

**Precondition — correlation, or STOP** (round-1 X4). The record is keyed ONLY by `tool_use_id`. If Task 5
Step 1 (and this task's Step 1, which repeats it for PostToolUse) did not measure one equal, non-empty
`tool_use_id` on the PreToolUse and the PostToolUse/PostToolUseFailure inputs of one `Bash` call, S1b STOPS
here: no command-text fallback is allowed (two identical commands would share a key). The only exception is a
different per-invocation key that a measurement shows is collision-free for two concurrent identical
commands; that measurement is then written into this task before any case is.

**Rules** (§5.5, C3-M2). When `--hook` ADMITS a push whose `replaces` is not empty, it writes one
pending-cancel record under the lock, keyed by the hook input's `tool_use_id`. `--post-hook` reads the
PostToolUse JSON; for a record with the same `tool_use_id` it runs `git ls-remote <remote> refs/heads/<branch>`
and, ONLY when the answer equals the recorded sha, runs `gh run cancel <id>` for each recorded id. Then it
deletes the record. Any other answer cancels nothing. A record older than 600 seconds is deleted unread.
While GitHub's per-pull-request group still exists (between S1b-1 and S1b-2), the cancel finds the run
already cancelled, and that `gh` failure is ignored.
⟳ r1 fold (R1-B1): **a run whose `headSha` equals the pushed sha is never a replacement.** "`ls-remote` answers
the recorded sha" is not "this push moved the branch": an up-to-date or rejected push leaves the remote at a sha it
already had, starts nothing, and cancelling that sha's own run leaves the pull request with no run. So the
pending-cancel record leaves such a run out (Task 3's `replaces` is unchanged: the decision may still count it), and
a dry run (`-n`, `--dry-run`) starts nothing and replaces nothing.
⟳ r1 fold (R1-H1 .. R1-L4): **the post hook runs on EVERY `Bash` call, with no `if`** (a push spelled without
the word push, such as `git pu''sh`, is read as a push by the pre hook, and an `if` would hide its record from the
post hook). Its fast path reads the pending file WITHOUT the lock (writes are atomic replaces) and returns when no
record is this call's, stale or malformed. MEASURED 2026-12-06 on the build machine: the fast path inside the
process ~80-100 ms (four `git` calls: home's worktrees, common dir, origin, the common dir again); the whole hook
~0.5-0.8 s wall, most of it interpreter start and compiling this script as `__main__` (~0.4 s). Not milliseconds:
the cost per `Bash` call is the price of not filtering. **stdin** is read with `bounded_read.read_stream` (bytes
and time); an unreadable stdin, a non-object input or a cwd that does not exist prints a NOT RUN line.
**The worst case fits the 75 s timeout** (⟳ Phase 6, `docs/reviews/architecture-review-2026-12-06-ci-capacity-post-hook.md`
item 6): `bounded_read.STDIN_WAIT` (2 s) + `Home.of`'s three `git` calls (3 x `POST_HOME_GIT_S` = 9 s) +
`POST_DEADLINE_S` (15 s, one deadline for every other `git` and `gh` call) + two lock waits (2 x
`POST_LOCK_DEADLINE_S` = 20 s) + the launcher's `git_clean` alarm (5 s, read from `run-hook.sh`) at each of its three
call sites (15 s) = 61 s, 14 s of margin. **The record
is removed only after its cancel's outcome is known** (peek under the lock, cancel, then drop under the lock); a
cancel that raises or fails prints a line naming the run and `gh run cancel <id>` to run by hand. **On PostToolUse
(the call succeeded) a remote without the sha is an UNKNOWN outcome** (a backgrounded push may not have finished):
one line saying so, naming the run as NOT cancelled; the record is dropped, so a backgrounded push is never cancelled
after (the stated bound). On PostToolUseFailure the line is still "did not land". **A malformed record** (not
exactly the six keys with their types) or a file that is not a JSON list **is dropped with a line**, never a wedge.
**A stale record** (600 s), this call's or another's, is dropped with a line naming its runs. **A head commit whose
message carries a skip-CI marker** (`[skip ci]`, `[ci skip]`, `[no ci]`, `[skip actions]`, `[actions skip]`) starts
no run, so no record is written and a line says so; a message `git` cannot read writes no record either.
⟳ Phase 6 ("R3-M2"): **the cancel set has ONE rule, `Start.replaces` minus the runs of the pushed sha** (a run of an
older head of the branch is superseded too), and **the launcher supplies the wrapper's path**: `run-hook.sh` hands a
`ci-capacity*` hook the common directory its own git named, and the wrapper runs no `git`; it exits at once when that
absolute directory holds no pending file. The wrapper's three mutants (the test inverted, the test removed, the
argument ignored in favour of a git call) are in-self-test mutants of row 31, each killed in its own leg, since no
manifest row can target a shell file (backlog #856).

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | An admitted push to a pull request with its own run in flight records the run | `--hook` on that push | one record with that run's id and the pushed sha |
| 2 | The push landed | `--post-hook`; the fixture remote's branch head equals the sha | `gh run cancel <id>` was run once; the record is gone |
| 3 | The push FAILED as non-fast-forward | a real rejected push in the fixture; then `--post-hook` | no cancel argv; the record is gone |
| 4 | `ls-remote` cannot answer | the remote removed | no cancel; a line saying the cancel was NOT RUN and the run id it left |
| 5 | A different `Bash` call's post hook | another `tool_use_id` | the record is untouched; nothing is cancelled |
| 6 | The cancel finds the run already finished | `gh run cancel` returns non-zero | exit 0; one line naming the run; the record is gone |
| 7 | A push with nothing to replace | `replaces` empty | no record is written |
| 8 | A stale record | `now = at + 600` | deleted, nothing cancelled |
| 9 | Only the recorded ids are cancelled | another pull request's run is also in flight | its id is in no cancel argv |
| 10 | The hook is registered | read `.claude/settings.json` | one PostToolUse `Bash` entry runs `run-hook.sh ci-capacity-post.sh`, with NO `if` (r1 fold R1-H1) |
| 11 | A failed push fires the post step too | read `.claude/settings.json` | the same wrapper is also registered under PostToolUseFailure, with NO `if` |
| 12 | Two identical commands, two records | two records with the SAME command text, cwd, branch and remote, `tool_use_id` `t1` and `t2`; `--post-hook` for `t1` | only `t1`'s record is read and deleted; `t2`'s is byte-identical (round-1 X4) |
| 13 | An up-to-date push, its own sha's run in flight (r1 fold R1-B1) | origin already has the pushed sha; run R's `headSha` is that sha; a real push answers "up-to-date" | no record; no cancel argv. Control: a run of the PREVIOUS head is recorded |
| 14 | A dry run writes no record (r1 fold R1-B1) | `--dry-run` and `-n`, the run in flight | no record |
| 15 | A push spelled without the word push (R1-H1) | `git pu''sh origin feat`, the run in flight, landed | recorded; no post registration's `if` filters it; its post hook cancels the run and consumes the record |
| 16 | A backgrounded push on PostToolUse (R1-M3) | origin lacks the sha | ONE line: outcome unknown, run NOT cancelled, named; never "did not land"; no cancel; record gone |
| 17 | `gh run cancel` raises (R1-M2) | the deadline passes in the cancel | a line naming the run and `gh run cancel <id>`; record gone |
| 18 | The record outlives the cancel (R1-M2) | read the file during `gh run cancel` | the record is there; after the hook it is gone |
| 19 | The worst case fits (R1-M2) | the constants and each post entry's timeout | stdin wait + Home.of's git timeouts + post deadline + two lock waits + the launcher's alarms + 10 s <= the timeout |
| 20 | A malformed record (R1-L1) | a bad row beside a good one; then an unparseable file | the bad row dropped with a line, the good one kept; the next push still writes its record |
| 21 | An unreadable input (R1-L2) | a cwd that does not exist; an empty stdin through `main` | a NOT RUN line; a NOT RUN `systemMessage`, exit 0 |
| 22 | This call's record is stale (R1-L3) | `now = at + 700` | a line naming the run as dropped unread; no cancel; gone |
| 23 | A skip-CI head commit (R1-L4) | `[skip ci]`, then `[ci skip]` | no record; a line saying so |
| 24 | stdin held open (R1-M1) | `--post-hook` as a process, the pipe never closed | exits within 8 s with a NOT RUN `systemMessage` |

- [ ] **Step 1: [COORDINATOR] Measure the seam for PostToolUse**, by Task 5 Step 1's method: the PreToolUse and
      the PostToolUse inputs of one successful `Bash` call, and the PostToolUseFailure input of a `git push` to
      a local bare repository that exits non-zero, each logged. **FAILS IF** the ids differ, are absent, or
      neither Post event fires for the failed push — then S1b STOPS (the precondition above), the result is
      written into backlog #811, and the owner is notified in one line.
- [ ] **Step 2: Write rows 1–12 as failing cases.** Row 3 pushes for real to the fixture's bare `origin`.
- [ ] **Step 3: Run the self-test.** Expected: rc 1 on the new cases only.
- [ ] **Step 4: Implement** `--post-hook`, the wrapper and the two settings entries.
- [ ] **Step 5: Run the self-test.** Expected: rc 0.
- [ ] **Step 6: Manifest.**

| Edit | Case |
|---|---|
| the `ls-remote` comparison is removed (always cancel) | row 3 |
| the comparison is inverted | row 2 |
| the cancel loop covers every heavy run in flight | row 9 |
| a failed `ls-remote` cancels | row 4 |
| the record is matched without its `tool_use_id` | row 5 |
| the record is matched by branch and remote instead of `tool_use_id` (R3-L1) | row 12 |
| the record's `headSha != sha` filter is removed | row 13 |
| a dry run is not marked dry | row 14 |
| the lockless fast path never sees a record | row 2 |
| the post hook's stdin is read unbounded | row 24 |
| a raising `gh run cancel` is not caught per run | row 17 |
| the record is removed before the cancel | row 18 |
| the post deadline is the pre hook's (40 s) | row 19 |
| a PostToolUse mismatch says "did not land" | row 16 |
| every record is well-formed | row 20 |
| a missing cwd is not checked | row 21 |
| a stale record is dropped silently | row 22 |
| a skip-CI head commit is recorded | row 23 |

- [ ] The standard per-task footer.
- [ ] **Step 7: [COORDINATOR] Merge S1b-1, activate, verify live.** Merge pull request S1b-1, fast-forward the
      main checkout, and confirm the post hook is live in the running session (as Task 9 Step 7). Then push a
      clean commit to a pull request whose run is in flight. **FAILS IF** the post hook's line (the cancel, or
      "already cancelled" while the per-pull-request group still exists) is absent from that call's
      output, or a pending-cancel record for that call is still in `ci-pending-cancels.json` afterwards.
      ⟳ r1 fold (R1-M4): then push to the fixture branch so it is REJECTED (non-fast-forward) while a run is in
      flight. **FAILS IF** that call's PostToolUseFailure `additionalContext` (the "did not land" line naming the
      run) does not reach the session, or the run was cancelled. Only after a PASS does S1b-2 (Task 12's `ci.yml`
      change) merge.

## Task 12: The group, and layer 4's cancelled-run line

**Files:** **[COORDINATOR]** `.github/workflows/ci.yml`. Modify `scripts/ci-capacity.py`,
`scripts/check-stalled-work.py`, both manifests.

The block that replaces today's `concurrency:` block (P9). Its comment keeps the existing warnings about the
master push and the schedule, and adds that the gate, not GitHub, now cancels a replaced pull-request run; that
`cancel-in-progress: false` spares only the RUNNING member (the group's one PENDING run is still replaced by the
next one queued); and that a fork's pull request is kept out of the group (⟳ round 1 F1: in it, an outside
contributor's runs would replace the owner's pending ones), while the gate still counts it as heavy:

```yaml
concurrency:
  group: ${{ ((github.event_name == 'pull_request' && github.event.pull_request.head.repo.full_name == github.repository) || startsWith(github.ref, 'refs/heads/batch/')) && 'ci-heavy' || format('ci-{0}-{1}-{2}', github.workflow, github.event_name, github.ref) }}
  cancel-in-progress: false
```

**Enumerated Behaviors**

| # | Behavior | Trigger | Expected |
|---|---|---|---|
| 1 | The gate knows which group is installed | a line scan of `ci.yml`'s `concurrency:` block | `shared` only for the COMPLETE modeled expression: every condition one the scan models (a same-repository `pull_request`, a `push` or `schedule` event, a `refs/heads/` prefix), the else-branch today's key, `cancel-in-progress` `false`, and no drift (row 2); `per-pr` for today's text; anything else — a bare `'ci-heavy'`, an unmodeled event, a constant else-branch, a job-level `concurrency:` — is `CannotRun` (⟳ round 1 F2) |
| 2 | The heavy definition and the group agree | every run of a modeled grid (each event × branches including the `batch`/`batchx/` boundaries, a pull request from this repository and from a fork) | each run is in the group exactly when `is_heavy` says heavy, with ONE declared difference: a fork's pull request is heavy and NOT in the group (⟳ round 1 F1/F5); the case fails when either side changes alone |
| 3 | The schedule, the master push and a fork's pull request keep today's keys | the expression's else-branch | it is the `format` of workflow, event and ref (a fork's pull request maps to `ci-CI-pull_request-refs/pull/N/merge`) |
| 4 | A cancelled run on an open pull request's head produces a line | `check-stalled-work.py` with a `CI` pull-request run, conclusion `cancelled`, whose sha and branch are an open pull request's head, and no later `CI` pull-request run for that pull request (⟳ round 1 F3: a later push run on the sha does not count, and two pull requests on one sha get a line each) | one `OVER-CAPACITY` line: the run was cancelled, nothing reports for this head, re-run it |
| 5 | A cancelled run on an old commit is silent | the run's sha is not the pull request's head | no line |
| 6 | A cancelled run followed by a newer run for the same pull request is silent | a later `CI` pull-request run on that sha and branch exists | no line |
| 7 | The gate's own cancel is not reported | Task 11 cancelled the run and the push moved the head | no line (the sha is no longer the head) |

- [ ] **Step 1: Write rows 1–7 as failing cases** (rows 1–3 in `ci-capacity.py`, rows 4–7 in
      `check-stalled-work.py`). Rows 1–3 fail today because the block is the per-pull-request one: row 1 is
      written to expect `shared`.
- [ ] **Step 2: Run both self-tests.** Expected: rc 1 on the new cases only.
- [ ] **Step 3: Implement** the scan and the line.
- [ ] **Step 4: [COORDINATOR]** Replace the `concurrency:` block in `ci.yml` with the block above, in pull
      request S1b-2, only when Task 10's result says PASS and Task 11 Step 7 says PASS.
- [ ] **Step 5: Run both self-tests.** Expected: rc 0 each.
- [ ] **Step 6: Manifest.**

| Edit | Case |
|---|---|
| the scan accepts `cancel-in-progress: true` as `shared` | row 1 |
| the cancelled-run test drops "is the open pull request's head" | row 5 |
| the cancelled-run test drops "no later run on that sha" | row 6 |
| the cancelled-run line is not emitted | row 4 |

- [ ] The standard per-task footer, then Task 9's Steps 2, 3 and 5 again for this slice's changes, and
      **[COORDINATOR]** the pins and the growth line.

## Task 13: Verification on GitHub, after the merge

**[COORDINATOR]**. Each observation is recorded with the commit of master it was made against.

- [x] **Step 1:** With pull request A's run in flight, push a clean commit to A through the gate.
      **FAILS IF** A's earlier run is still `in_progress` two minutes after the push landed.
- [x] **Step 2:** Push to A a commit the remote rejects as non-fast-forward.
      **FAILS IF** A's run in flight is cancelled.
- [x] **Step 3:** *(Observed from GitHub's own job times, read afterwards on 2026-12-25; the two runs were NOT polled and `--overlap-verdict` was not run, since its input is a poll log. Scheduled run 51618289718 and pull-request run 51665778699, 2026-12-24: 1207 pairs of their sweep jobs ran at the same time, and the later run's first sweep job started 3 h before the earlier run's last one ended. Neither waited for the other. Since backlog #1070 the full sweep starts by `workflow_dispatch`, not by a schedule, still outside the `ci-heavy` group.)* The nightly-schedule clause of §5.5, which Task 10 does not measure (round-1 H5): at the
      first nightly schedule after S1b-2 merges that is requested while a heavy run is in flight (or a heavy
      run requested while the schedule is), poll both runs as Task 10 Step 4 does, from the later one's
      creation until both complete, and run `--overlap-verdict` on the log (round-2 F6: the same tested code,
      the opposite polarity). **PASS** only on `OVERLAPPED` — positive evidence that neither waited for the
      other. **FAILS IF** the word is `HELD` (one waited on the heavy group), or `CANCELLED` without a manual
      cancel. `STARVED` (waiting for a runner, not the group) and `INCONCLUSIVE` are neither: watch the next
      such night. If no night yields `OVERLAPPED`, `HELD` or `CANCELLED` within 14 nights, the clause is
      recorded NOT OBSERVED in backlog #811 — never as a pass.
- [x] **Step 3b (not probed in Task 10):** *(NOT OBSERVED as of 2026-12-25: all 79 push-triggered CI runs since 2026-12-08 were on master, none on a `batch/` branch. Not a pass.)* the first `batch/` push after S1b-2 merges while a pull request's
      heavy run is in flight. **FAILS IF** jobs of both are `in_progress` in one sample. Recorded NOT OBSERVED,
      never a pass, if it does not occur before Step 5.
- [x] **Step 4:** Start a second heavy run from the web page while one runs. *(Observed 2026-12-19 by re-running a cancelled run from the command line, which also bypasses the local gate; see backlog #811 and the defect it found, backlog #1010.)* **FAILS IF** jobs of both are in
      progress in one sample, or `check-stalled-work.py --hook` prints no `OVER-CAPACITY` line while both are
      in flight.
- [x] **Step 5:** Tick S1b in the roadmap and in backlog #811 with those observations.

---

## Gates for each slice's pull request

Local, before the push: every self-test this plan touches; `check-plan-code.py --mutate . --only <script>` for
each of the three scripts; Task 9 Step 3's registries; Task 9 Step 5's document gates.
In CI: the pull request's selected sweep. `python3 scripts/check-merge-ready.py --pr <N>` from the pull
request's worktree decides the merge. Both slices change a hook and `.claude/settings.json`, and S1b loosens
nothing but changes `ci.yml`: expect the script to answer for itself, and treat a HOLD as the owner's.

## Bounds this plan does not close

- The command reader is a second reader of `git push` beside `block-default-branch-push.sh`. They answer
  different questions; doubt counts in this one. A shape neither has met is Review Focus 1.
- **The reader sees what the text SPELLS** (P18; P20, Task 3 step 3). A spliced, quoted or case-changed
  spelling (`g\h`, `'g'it`, `g''h`, `GIT`, an ANSI-C quoted `$'\x67h'`) triggers and counts. Both readings
  are pairing-free after one shared continuation pre-step (P21), and are taken again at each backtick unescape level (round 13), so no comment, heredoc, substitution, backtick body or line continuation can mislead them; the soundness is ARGUED and
  checked against bash by a seeded fuzz (row 44) and by a differential of every escape form, NUL truncation included (row 45), not proven, and measured under bash 3.2 only. Not seen: a command word BUILT at run
  time, by an expansion, a brace, a glob or an alias (`G=gi; ${G}t push`, `g{h,} pr create`, Task 3 row
  41's last case; an expansion's default `${x:-gh} pr create` and an empty positional before a literal `$1gh`, round 13 F3), git resolving a subcommand at RUN time (coordinator decision 2026-12-04, P20's alias class, spec §4.2/§5.1 "an alias is not seen": `help.autocorrect`, a git alias, a `git-*` program on git's exec-path; MEASURED, round 13 F2, git 2.49.0 against a local bare origin: `git -c help.autocorrect=immediate psh origin feat` pushed while `has_trigger` is false; a GLOBALLY configured `help.autocorrect` turns any near-miss of the word into a push the trigger cannot see, durable state like a global alias), a start whose `push` precedes `git` in the TEXT (`echo push origin feat ⏐ xargs git`: another command word runs git, the wrapper class P20 puts out of scope; round 11 F2, FILED, its price on the corpus NOT measured; row 44 counts it apart), text fed to a shell, `eval` or `source` that the line does not spell, a start made
  inside a script or an interpreter (`bash deploy.sh`, `python3 -c`, `awk` `system()`), durable state made
  by an EARLIER command (a profile alias or function, a `git config` alias, a symlink, `hash -p`), another
  client (`hub`, `curl` to the API), a git hook. The lagging check for all of them is Task 8's "more heavy
  runs than the limit" line (layer 4, spec §6.1). These are §5.4's bound, restated; S1b is what covers them. In the other
  direction, text that spells a start and has no proof is counted though it starts nothing (Task 3 row 40).
  The proofs of Task 3 step 5 are TWO since round 7 (a read-only `gh` with closed options, `batch-ci.py`
  without `--push`), held only when no segment of the whole command can execute text; a wrong entry there
  admits, which is why each has rows and the list is as short as the spec allows. The round-7 audit asked
  each entry about options, environment, hooks and configured programs, and durable state, from the local
  help pages; it is an audit, not a proof that nothing is left (a `gh` pager configured BEFORE the command
  runs only on a terminal, RECORDED from gh's documentation, not measured). Durable state is the bound that
  stays: a commit message or a file written by one `Bash` call and executed by a LATER call is two
  commands, each read on its own; the later one holds the executor and no proof. Beyond the text: a program ALREADY running, or a later command in another `Bash` call,
  that executes a file the admitted command wrote; this command's own file writes make it unproven (row 42).
- The gate reads GitHub at one moment; a base that moves between the fetch and the push can make the local
  merge answer differ from GitHub's. Task 8's line is the lagging check.
- The reservation covers one clone. Another clone, another machine and the web page are covered only by S1b.
- The mutation entries show each named case is load-bearing. They do not show the cases are complete.
- A reservation whose command was denied by another hook, by the permission prompt, or failed as a compound
  command lives to 600 seconds (P15); the refusal it causes names `--release <id>`. A `land` reservation
  (branch null) ends only by `--bind`, `--release` or 600 seconds.
- An `unread` start below the limit writes no reservation (P19). A real start hidden behind a wrapper is
  therefore unreserved until its run appears, and a second start in the same clone in that window can be
  admitted. Task 8's line is the lagging check.
- `is_own_run`'s branch-and-time rule (Task 4) trusts the local clock to within `CLOCK_SKEW_S`; a larger skew
  can let a reservation end early or late, by at most the skew. ESTIMATE, not measured.
- The pull request query reads at most `PR_LIMIT` rows and fails CLOSED at exactly that many; it does not
  page.
- Every figure about GitHub's group behaviour is RECORDED from documentation until Task 10 measures it,
  including `overlap_verdict`'s premise that a run waiting on its group has no jobs; two waiting shapes in
  one log, or no sample, is INCONCLUSIVE, never a pass. The lookup cannot tell a group-held run from a
  runner-starved one whose jobs were not CREATED for the whole window: both are `{NOJOB}`. Sampling cannot
  close that; only the premise's measurement can.
- A re-run of a heavy run older than the runs query's 100 rows is kept from ending a reservation only by the
  `created` clause, which assumes a re-run keeps its `createdAt` (RECORDED, not measured; Task 4).
- P17's launcher routing lives in `run-hook.sh`, which is read from the project directory: it protects a
  linked worktree only once the main checkout holds the merged change (Task 9 Step 7 checks it).
- **Only the running script refuses** (Phase 6). A main checkout without the hook file, a `python3` or a
  script that cannot start, and a hook killed at its timeout are NOT gated: stderr says NOT RUN, nothing
  blocks, and whether the model sees that line is NOT MEASURED. A parser bug (Task 5 step 3 raising) is the
  opposite failure: it denies every trigger-word command, `gh pr merge` among them, until the override is
  typed (Task 5 row 27).
- The heavy count is complete for the five in-flight status words `gh` lists (`IN_FLIGHT_STATUSES`), each
  answer certifying itself, whatever the run's age. A run in an in-flight status that is NOT one of the five
  is counted only while it is among the newest 100 `CI` runs. That the status filter matches a re-run's
  CURRENT status is RECORDED, not measured; Task 9 Step 7's live check is where it shows. `pr-reopen` holds
  a null-branch reservation to 600 seconds (round-3 C4).

## Post-Plan Gate

Dual adversarial review of this plan to convergence or the round cap, both halves in round 1. Ask each
reviewer to REFUTE, not confirm:

1. that every FAILS IF clause of the spec's §5.4, §5.5 and §6.2 (fourth symptom) has a behaviour row here;
2. that `decide`'s push exception (Task 3 rows 17–18, Task 4 row 9) cannot admit two heavy runs;
3. that the reservation's end rule (Task 4: own run by id, by sha and branch unseen and after `at`, or by branch unseen and after `at`; release;
   `--bind`; 600 s) cannot drop a reservation early — in particular for a second admission on the SAME
   branch while the first is unresolved (Task 4 row 9), or for a `land` whose branch is null until `--bind`;
4. that Task 11's ordering (cancel shipped before the group) leaves no window where a stale run blocks its
   own replacement for longer than the push;
5. that P2 (deny on CANNOT RUN) cannot lock the coordinator out when the override is typed;
6. that the probe (Task 10) can actually fail, and cannot pass without positive evidence: name an outcome
   GitHub could produce for FAIL, and show every missing observation lands in INCONCLUSIVE;
7. that the running script cannot ADMIT a start on a crash, a deadline or a malformed input (Task 5 rows 12,
   15, 17, 27), that NO path denies a command the parser read as starting nothing or ignores the override
   (rows 9, 21, 26, 28), and that no shell file can deny at all (rows 16, 23, 25) — the three not-gated
   states of *Bounds* are the accepted price, not a finding;
8. that S1b cannot proceed with a post-hook correlated by anything but a measured `tool_use_id` (Task 11's
   precondition, row 12);
9. that no command whose TEXT spells a start (`has_trigger` true for the segment) is admitted at the limit
   unless a proof of Task 3 step 5 holds and that proof is sound, i.e. the command really executes nothing
   it is given (rows 36–40, 42 and 43), and that no LITERAL spelling of a start (quoted, ANSI-C quoted, escaped, any letter case, after any comment or heredoc, inside backticks) leaves `has_trigger` false (P20; P21's pairing-free readings, NUL truncation and unescape levels, rows 44 and 45 against bash). A command word built at run time is the stated bound (P20, row 41), not a finding; a refusal
   of a command that starts nothing is P18's stated price, not a finding;
10. that the heavy count has ONE completeness source: no rule tests the size of the recent-100 answer, and
    no path returns a count when one of the five status answers failed or was full (Task 2 rows 5, 15, 17).
