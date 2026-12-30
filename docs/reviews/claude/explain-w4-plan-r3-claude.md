Reviewed head: 68d93101d496cc12bac75106bc6c8740bc4304bf

Round 3, the Claude half, alone. Subject: `docs/superpowers/plans/2026-12-29-explain-plugin-wave-4.md`.

No Blocker and no Major. Five Minors: each is met by a builder as a loud failure, or as a gap the task's own steps or targets show. CL3-1 is the one most worth fixing before its task starts.

## Findings

### CL3-1 (MINOR) Tasks 3, 14a, 14b: no step says how `accept_wave4` is called, and no check reads the record

**Claim.** Task 14a: "Consumes: `accept_wave3` as the pattern"; `accept_wave4` "reads the record". Task 14b: "The record is read by `accept_wave4` in this pull request's own checks and by a person", and "Run `accept_wave4` over the record".

**What is true.**
- `accept_wave3` reads no record. It is a live run: `(world_dir, port, judged) -> Accepted`, the contract in the docstring of `Wave` in `scripts/check-explain-waves.py`. Its one command is `--wave N --acceptance --world <dir>`, and `accept_main` hands it a world folder. A record reader has another input and another signature.
- `Wave.accept` is a required field with no default. Task 3 creates `WAVES[4]` and does not say what goes there; the function comes ten tasks later.
- No step of `ci.yml` runs `--acceptance`. Task 14a adds only cases over hand-built records, and Task 14b may change no script. So nothing in Task 14b's checks opens `wave-4-acceptance.md`; a person's run is the only reader.
- The form of the record that the rule parses is not given.

**Fix.** In Task 3, say what `WAVES[4].accept` is. In Task 14a, name the signature (the record's text), the record's line form and the command a person types, and add a suite case that reads `docs/marketplace/wave-4-acceptance.md` when it is there. That case makes Task 14b's sentence true with no script change in 14b. Otherwise delete "in this pull request's own checks".

**Caused by the round 2 fold:** in part. The sentence about "own checks" is the fold's; the pattern is older.

### CL3-2 (MINOR) Task 8: the table of readers is not complete

**Claim.** `NOT_ON_MASTER` is "a word shown to a person", read by "the page". There are "three entry points that read the branch".

**What is true, in `scripts/goal-tree.py`.**
- `NOT_ON_MASTER` is also compared in code: `_blocker` tests `detail.endswith(NOT_ON_MASTER)` to set `off_master`, which makes a done-when read NOT met. Its writers are `_pr_state` and `eval_done_when`. If the writers take the branch's name and this reader does not, a merged pull request that is not on the branch reads as met in a `main` project.
- `render_page` writes `(master <head>)` in the page's first paragraph from the logged snapshot. The plan says nothing of it. `--page` alone calls no `collect`, and the snapshot holds no branch, so neither the table nor the three entry points give this line a name. `w4-main-page` goes red on it, so it cannot pass unseen, but the builder must invent where the name comes from.
- `_since_merge` answers "master moved ..." to the page's own "since" request, also from the log. No target sees that one.
- "declared on master: " is written by one function and parsed by another with a fixed `c[20:]`. A change of the word breaks the reader.

**Fix.** Add these four to the table. Say that the snapshot carries the branch, that a logged snapshot without it means `master` (ours today), and that `_blocker` reads the same function of the branch as the writers. Add one `main` case for `off_master` and one for the "since" answer.

**Caused by the round 2 fold:** the claim that the readers were listed is; the gap is older.

### CL3-3 (MINOR) Task 8: a failed lookup beside a fetch that works is not finished

**Claim.** "If that fetch works, `errors["merged"]` is the lookup's sentence with the repair."

**What is true.** After the merged section, `collect` still calls `behind_master(root, run, fetch_why, deadline)`, `behind_ff` and `ask_copies`. All three need the branch. `fetch_why` is `None` here because the fetch worked, so `behind_master` goes on to count against a branch nobody has. The plan does not say what the three are given.

**Fix.** One sentence: with no branch, `behind_master` gets the lookup's sentence as its reason, `behind_ff` gives `None`, and `ask_copies` reports the branch's asks NOT READ with the same sentence. Extend the case `a failed lookup is an error of the build, not a traceback` to hold all three.

**Caused by the round 2 fold:** no.

### CL3-4 (MINOR) Task 13: what `passed` is handed cannot give what `goal-tree.py`'s reading asks, and four unrelated suites run

**Claim.** `passed(script, output)`; for `goal-tree.py`, "the suite exits 0, its last line counts every case as passed, and the name is in the script at this tree". Also the list of "the other places where the two name wave 3".

**What is true.**
- `fetch_w3_mutations` keeps only `w3_suite_run(...)[1]`, the output. The exit code is dropped, so `passed(script, output)` cannot check "exits 0".
- `w3_suite_run` names wave 3 too and is not in the plan's list. For any script in `WAVE3_BASE_COUNTS` it returns `wave3_suites`, which runs all six wave 3 suites. `explainer-serve.py` and `regen-pages.py` are among them. So with `scripts=()` the other four still run, their time is inside `T`, and one that cannot finish makes `w4-mutations-grew` NOT RUN.

**Fix.** Make it `passed(script, rc, output)`. Add `w3_suite_run` to the list, and either accept the six suites in words or give it the fixed set as a parameter.

**Caused by the round 2 fold:** yes.

### CL3-5 (MINOR) Task 6: the anchor written for the `backlog_status.json` entry matches twice

**Claim.** "in `classify_rows`, `with bound_pending(EVERY_ROW):` becomes `with bound_pending(_V.PENDING):`".

**What is true.** That text is in `scripts/backlog_status.py` twice: in `classify_rows` and in the suite. `scripts/check-plan-code.py` refuses an anchor whose count is not 1 ("anchor matches 2 times").

**Fix.** Give the anchor with its next line, `rows = _parsed(text, unread)`. Counted: that form matches once, and it is the form run below.

**Caused by the round 2 fold:** yes.

## Held

**The suite (the plan's measured rows). Run and reproduced, in a scratch copy of the head:**

| Row | Result |
|---|---|
| baselines | `backlog_vocab.py` 7 of 7, `backlog_status.py` 106 of 106, `session-state.py` 197 of 197 |
| cut 3 at its root, both cases re-pinned | no other case of the two suites changed; beside no record `PENDING` is empty |
| the new entry of `backlog_status.json` | 31 of 107 red, the named case among them (`ValueError`: the status cell starts with `BUILT`) |
| the sweep's fit | 11,339 mutations, 132 shards, worst 1,955 s, 4,075 of 4,080 s |
| passed lines of `session-state.py` | 197 lines `  [ok] <name>: got ... want ...` |
| branch lookup, real git 2.49.0 | the record answers in a clone and in a worktree; a fetch into another ref leaves no record; a whole fetch writes it; `ls-remote --symref` answers with no record; offline 128; a gone branch gives `couldn't find remote ref`, 128; no remote gives 128 |
| `clone_tree` with the new `symbolic-ref` call | `regen-pages.py` 171 of 171 before and after |

- **A.** All nine of round 2 are answered, and the tables, steps, FAILS IF, traceability, prices and self-review agree about them, but for the points above.
- **B.** The four parameters fit the two functions: `cuts`, `bases`, `present` and `run` exist already, and `items=()` works in the rule. `wave3_base_present` is `git cat-file -e` and answers for any commit. `backlog_vocab.py`, `backlog_status.py`, `regen-pages.py` and `explainer-serve.py` print `  ok     <name>`; `goal-tree.py` prints failures only. Point 7 is true: a case written and never called would pass that reading, and the plan says so.
- **C.** `--landed` returns before `collect`; `landed_report` is the one caller there and exits 2 for NOT READ, as its docstring says. Its caller `check-plan-progress.py --status` turns exit 2 into NOT READ. `behind_line(None)` is reached by a bare `--print`. `thread_handoff` is the one reader from `--done`.
- **D.** The re-pinned cases and the order of the steps are right.
- **E.** An earlier page fails on its time against the follower's own start, and a skipped refresh fails on the order of the commands. I found no honest run that is refused: the refusal of the plain command here holds one command between backticks.
- **F.** 14a and 14b can each be built and merged alone. Each run the record names has ended before the record is written, and 14b owes no line of its own.
- **G.** 1.05 and 3.15 hours add to 4.20; 19.20 in all; 51 entries; 959 s is the sum of the rows. The starting lengths 119 and 8 are the lists' own.
- **H.** Nothing else found false.

## Not checked

- Rows not run: the suites of `goal-tree.py`, `explainer-serve.py`, `gen-backlog-page.py`, `check-features.py`, `check-docs.py`, `gen-features-page.py` and `check-explain-waves.py`, with or without cut 3; the 403 of 407. Reason: time. They are taken from the plan. No instrument run was made (`--run` is forbidden here).
- "Byte for byte the same here" for cut 5 was judged by reading, since the edit does not exist.
- The rows `--done` and `--landed` offline were not run through the scripts; the git answers under them were.
- The classifier case's second line: my prototype printed another field than the plan's `(7, False)`, and the plan does not name the field it prints. That the row is read, and is refused under the entry, was run.
- The follower and the clone (tasks 4 and 13) were judged by reading, and the runner was not run in a clone. File times were not tested on another file system.
- The git version of CI's runner. Nothing that reaches the network was run.

VERDICT: CONVERGED
