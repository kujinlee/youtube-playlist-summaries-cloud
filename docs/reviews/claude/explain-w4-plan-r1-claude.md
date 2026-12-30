Reviewed head: bf8301f475c40e270966162a568624915532cd32

First adversarial review (Claude half) of `docs/superpowers/plans/2026-12-29-explain-plugin-wave-4.md`.

**Rows run.** *Measured for this plan* has 19 rows. I ran 17, in a `git archive HEAD` copy with a scratch home and a
stand-in `gh`. 11 reproduced whole. 5 reproduced in the part I ran (listed under *Not checked*). 1 reproduced its
number but not its file (CL-12). 2 were not run: the answers file, and the caller-only form of cut 3.

## Findings

### CL-1 — BLOCKER — Tasks 7 and 13: `w4-clone-runner` cannot be MET

- **Claim.** `w4-clone-runner` (P8 (b)) is NOT MET when "our archive link or refresh line" is absent. Task 7 keeps the
  archive link only when `work-lines-archive.html` is in the page root. Task 13 builds the clone with a scratch `HOME`
  and no `EXPLAINER_SERVE_ROOT`.
- **What is true.** In that clone `served_root` returns `<scratch home>/explainers`, a new folder. It holds no
  `work-lines-archive.html`, so cut 4 drops the link and the target is NOT MET. The spec demands the link (P8 (b)). On
  the owner's machine the file is in the root only because `~/explainers` is a symlink to the main checkout's
  `docs/explainers`, where that page is tracked. The plan does not mention the symlink.
- **Evidence.** Read: `served_root` in `scripts/brief-compose.py`; `WORK_LINES_ARCHIVE` in `scripts/goal-tree.py`;
  `ls -ld ~/explainers`. Not run end to end, because cut 4 does not exist yet.
- **Fix.** `wave4_clone` makes `<scratch home>/explainers` a link to the clone's own `docs/explainers`, as here, and
  Task 13 says so. Add a case: without the link, the target is NOT MET.

### CL-2 — BLOCKER — Task 8: our own page breaks when the main checkout is on another branch

- **Claim.** `default_branch` asks `git symbolic-ref -q refs/remotes/origin/HEAD` first. The column "Here" says `master`.
- **What is true.** Our page is built in the runner's private clone. `clone_tree` in `scripts/regen-pages.py` makes it
  with `git clone --shared` of the main checkout, then sets `refs/remotes/origin/master` and origin's URL. It never
  sets `refs/remotes/origin/HEAD`, which `git clone` took from whatever branch the main checkout was on.
- **Evidence (run).** With the source on branch `feature`, the clone's `origin/HEAD` was `refs/remotes/origin/feature`.
  Fetching that branch from the real origin exited 128, `couldn't find remote ref refs/heads/feature`. If the branch
  had been pushed, the page would silently read that branch's log as if it were master's. Today the literal `master` is
  right in both cases. With the source on `master`, or detached, the answer is right.
- **Fix.** `clone_tree` also runs `git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/master`, and
  `regen-pages.py`, its mutation list and its suite join Task 8 (files, price, slice map). Add a case with the main
  checkout on another branch.

### CL-3 — MAJOR — Task 13: `wave4_clone` clones the wrong source

- **Claim.** "`git clone` of the tree under test into the run's folder".
- **What is true.** The runner builds from `origin/master`, not from the files of the clone. [F28] of the spec used a
  local bare repository whose `master` was the commit under test, and the plan drops that. In CI's checkout of a pull
  request there is no local `refs/heads/master`, so the runner's fetch fails. From a worktree here, the runner would
  fetch the local `master` and test old code while reporting on the new.
- **Evidence (run).** A source with only remote-tracking branches and a detached HEAD: `git clone` exits 0, then
  `git fetch origin +refs/heads/master:refs/remotes/origin/master` exits 128, `couldn't find remote ref`.
- **Fix.** Build a bare clone, set its `refs/heads/master` and its HEAD to the commit under test, and clone that. Say
  how uncommitted files are treated. Add a case that the runner's page came from the commit under test.

### CL-4 — MAJOR — Task 8: "the suite's existing fixtures | unchanged" is false

- **Claim.** The case `on master every message is byte for byte` takes the existing fixtures unchanged. No step says
  that fixtures must be edited.
- **What is true.** The fixtures of `goal-tree.py` replace `run` with fakes that answer fixed commands, or build
  repositories that set `refs/remotes/origin/master` and nothing else. Neither answers the two new questions.
- **Evidence (run).** I put the plan's two lookups in front of the fetch in `collect`, in a scratch copy. The suite went
  from 1127 of 1127 to 403 of 407. The failures include the cases of backlog #1096 and backlog #999, then
  `suite body ended early: AttributeError`. I changed only `collect`; `MERGED_LOG_ARGS`, `BEHIND_COUNT`,
  `BEHIND_ANCESTOR`, `ASK_SKIP_REFS` and the two copies of the asks ref need the branch too, and suite fixtures compare
  `MERGED_LOG_ARGS` directly.
- **Fix.** Add a step that lists the fakes and fixtures that must answer the new question, and state what may change
  (the fixture's git answers) and what may not (every expected message). Name the constants that become functions.
  Re-argue the task's hours, or state that the change fits them.

### CL-5 — MAJOR — Task 8 against row R5: the refusal removes the words R5 requires

- **Claim.** When neither lookup answers, the case expects "exit 2; the message holds `git remote set-head origin -a`".
- **What is true.** With no remote `origin`, both lookups fail. Row R5 of the spec then requires the words
  `git fetch origin exited 128`, plus a page from the earlier snapshot. `w4-missing-input-R5` is required from Task 4, so
  Task 8 turns it red. The advice also cannot work there: `git remote set-head origin -a` exits 128 without a remote.
- **Evidence (run).** In the world, with the prototype of CL-4 and the remote removed, the text was `git fetch origin
  exited 2: default branch not known`. The required words were gone.
- **Fix.** State how the failure travels: `collect` never raises, so it becomes `errors["merged"]`, and the page from
  the earlier snapshot is still written. Where `origin` is absent, keep today's words. Name `set-head` only where the
  remote exists. Add an R5 case to Task 8.

### CL-6 — MAJOR — Tasks 3 and 13: `WAVE4_BASE` is taken after cut 1 has merged

- **Claim.** Task 3: "`WAVE4_BASE` is the commit `master` is at when this task branches". Task 13:
  `w4-mutations-grew` compares each list with `WAVE4_BASE`.
- **What is true.** Task 3 is built after Task 2 merges, so cut 1's entries are already in the base. The pattern Task 13
  names, `fetch_w3_mutations`, counts an entry as new only if it is absent at the base. `explainer-serve.py` and
  `regen-pages.py` are edited by cut 1 alone, so neither has a new entry, and P8 (d) is NOT MET for both.
- **Evidence.** Read: `fetch_w3_mutations` (`obs["new"]`) in `scripts/check-explain-waves.py`; spec P8 (d), "at least
  one entry more than at the base commit".
- **Fix.** `WAVE4_BASE` is the commit before Task 2 merges. Write it as a literal in Task 1 or Task 2. If the backlog
  page's comparison needs a later base, give it its own name.

### CL-7 — MAJOR — Task 2: two of cut 1's three scripts have no case that P8 (d) can read

- **Claim.** *Global Constraints* says a cut's case begins `explain wave 4 cut <n>:` and `w4-mutations-grew` reads that
  prefix per script. Task 2 estimates entries 4, 1 and 1.
- **What is true.** The table's only case for `regen-pages.py` has no such prefix. No case is written for
  `explainer-serve.py`, though it gets an entry. An entry that names an existing case leaves `w4-mutations-grew` NOT MET
  in Task 13, eleven tasks later.
- **Also.** The existing entry `explain wave 3 cut J: the server looks for the features page in the home folder again`
  in `scripts/mutations/explainer-serve.json` is anchored on the `SERVED_ROOT_PAGES` line that Task 2 edits. The general
  rule about re-binding covers it, but the step does not name it.
- **Fix.** Write a prefixed case for each of the two scripts, and name the entry to re-bind.

### CL-8 — MAJOR — Slice map: Task 12 does not wait for Task 10

- **Claim.** Task 12, "Merged first: Tasks 4, 8, 9 and 11"; its **Register** step makes `w4-subset-holds` required.
- **What is true.** That target needs the owners of all three new shipped files, and P1 (a) counts the command file,
  which Task 10 adds. The plan's own coverage row for P1 (a) says "1, then 9, 10, 12". If Task 12 merges before Task 10,
  the target is required while NOT MET, and CI is red.
- **Fix.** Add Task 10 to Task 12's "Merged first".

### CL-9 — MINOR — Task 6: the case about our own record file is false as most readers would write it

- **Claim.** "the file exists and names at least one row"; column "Here": holds.
- **What is true.** `scripts/backlog-status-migration.json` has 0 rows under `pending` and 92 under `decided`. A case on
  `PENDING`, the value cut 3 is about, fails today. With `pending` empty, our page would also be the same after cut 3
  if the file were removed, so the stated reason ("would silently change our page") does not hold now.
- **Fix.** Say which map is read (`decided`), or assert only that the file is present, and correct the reason.

### CL-10 — MINOR — Task 6: an existing mutation is exactly the new behaviour

- **What is true.** `scripts/mutations/backlog_vocab.json` holds `backlog #471: with no record PENDING is {} instead of
  EVERY_ROW`. Its edit is the edit of cut 3. After the task it must be retired or inverted, which moves the net count
  that P8 (d) and the count of 8 depend on. The module's docstring, and the comment above `RECORD_PATH` ("with no record
  on disk it is `EVERY_ROW`"), also become false.
- **Fix.** Name the entry and say it is inverted. Add the two texts to the edit.

### CL-11 — MINOR — Task 2: three behaviours of the plain command are not settled

- `register_pages` raises `BadRegistration` when `explainer-pages.json` is present and malformed (run: an empty file).
  The plan states only the result None, so `runner_registered()` would end in a traceback.
- The refusal today exempts the runner through `REGEN_MAIN_CHECKOUT`. The plan's condition, "where one is registered,
  exit 2", does not say this is kept. If it were dropped, the runner itself would be refused.
- `served_root` raises `SystemExit` for a page root that is not a directory. `DEFAULT_OUT` is the default of `--out`, so
  replacing it directly makes `--print` and `--agenda` fail too in that state. The path should be asked only by a mode
  that writes a page or prints it.
- **Fix.** One sentence and one case for each.

### CL-12 — MINOR — *Measured for this plan*: where the 18 workflow lines are

- **Claim.** "18 lines, in `ci.yml` and `nightly-sweep.yml`".
- **What is true (run).** All 18 are in `ci.yml` (`full-sweep-green` 7, `sweep-red` 11). `nightly-sweep.yml` holds
  neither name. The signal of cut 8 still works, because `ci.yml` holds the marker.
- **Fix.** Correct the row.

### CL-13 — MINOR — Prices: the tasks add up to 40 entries, not 44

- **What is true.** The estimates per task are 1, 6, 5, 4, 2, 2, 5, 9, 2, 0, 2, 0, 2 and 0, which is 40. By script:
  `goal-tree.py` 19, the instrument 12, `session-state.py` 5, `backlog_vocab.py` 2, `explainer-serve.py` 1,
  `regen-pages.py` 1. The seconds fit 40 entries.
- **Fix.** Write 40, or name the four that are missing.

### CL-14 — MINOR — Status line: "Four points are reported"

- The section *Points that would change the spec, and points reported* lists five. Correct the number.

## Held

- **A. Coverage.** Every lettered observation of P1 to P10, every cut, and every row R1 to R13 has a task and a target.
  The exceptions in substance are CL-1, CL-5 and CL-6: the target exists but cannot be MET as planned.
- **B. Facts.**
  - Reproduced whole: closure of the 24 components (`0 gaps`, exit 0); the same command today (exit 2); `--print-out`
    (exit 2); `--page` with no snapshot; the tray after the features page; `needs-you` not listed; the world on `main`;
    the four links and four ids; `check-ask-store.py` plain (exit 1); the sweep's fit (11,339 in 132 shards, 1,955 s,
    4,075 of 4,080 s); the worst shard over edited counts.
  - The page's words match as well: 4 `/goals` links and 4 ids by occurrence (2 lines each by `grep -c`).
  - The seven pinned mutation counts, the six prices, the 467 growth lines, and the counts 89 and 37, 18 and 6 of lines
    that hold `master` are right.
  - `_initial_pending` has one caller. `register_pages` returns None only when the file is absent.
- **C. Existing behaviour.** The rule "no runner is registered" is the server's own. The file exists here, so the plain
  command still refuses here. Cut 3 at its root lists `backlog #3` in the world, and changes 1 case of `backlog_vocab.py`
  and 2 of `backlog_status.py`. The suites of `goal-tree.py`, `gen-backlog-page.py`, `session-state.py`,
  `check-features.py`, `check-docs.py` and `gen-features-page.py` are unchanged. An empty or unreadable record file is
  refused at import, before and after. A page built on `master` holds the word once, in `(master <sha>)`, so a page
  without it on `main` is possible.
- **D. Order.** `check-plan-task-order.py` reports no forward reference. The pairs called buildable side by side share
  no script. The merge rules cover the shared places. CL-8 is the one missing prerequisite.
- **E. Buildable.** Apart from CL-4, CL-7, CL-10 and CL-11, each step names its files, cases and registrations.
- **F. Price.** The hours add up to 15.0, and no task is unpriced. I ran the repository's own `sweep_partition` over
  edited counts: the plan's mix leaves the worst shard at 1,955 s, also with the 15 entries of `agenda-lows-1229` added.
  `goal-tree.py` +60 leaves it there, and +400 gives 1,981 s.
- **G. The five points.** Points 2, 4 and 5 are stated truly. Point 3 is true except for the count (CL-13). Point 1 is
  true, and I found nothing in the wave 2 spec that names the `undecided` chip as a demand. It is the one point a person
  may want to choose, and the plan names the fallback, so it does not block. Points settled silently: the source of the
  clone (CL-3) and the base commit (CL-6).

## Not checked

- **A.** Whether each target's rule can be fooled: the targets are not written yet.
- **B.** Two rows not run: the answers file, and cut 3 in its caller only. Five rows run in part: the plain command
  without a threads file; the default branch after `set-head -d`; the state report, where my stand-in's `gh` answers
  differed and its log was not kept; cut 3's ninth suite, `check-explain-waves.py`; and the page words, whose threads
  file was my own.
- **C.** CI's real checkout: a plain `git init` and fetch with git 2.49 records `origin/HEAD`, but I did not verify the
  runner's version. The owner's running server was not contacted, so what it does between the merge of Task 2 and its
  next restart was not observed.
- **D.** The CI durations and caps of pin W4-2: nothing exists to measure.
- **E.** How `check-docs.py` and `check-reference-namespace.py` treat the two new `.md` files, and whether closure reads
  a command file: the plan marks both as not read, and I did not settle them.
- **F.** The hours of each task beyond their sum. Only CL-4 bears on one of them.
- **G.** The text of wave 2's acceptance record was searched only for `undecided`, not read whole.
- While I listed the worktree's status I saw the names of another reviewer's output files. I did not open them.

VERDICT: NOT CONVERGED
