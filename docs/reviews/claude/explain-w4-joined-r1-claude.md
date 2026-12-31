Reviewed head: 8323b3632ecfe3bb69b8dceca924baeacc8b8208

## Findings

### CL1-1 — MAJOR — `.claude/commands/goal-tree.md:24`: the line it calls expected is not the line a `main` project prints (claims A, C, F)

- Claim: "Then the second command's first line, `⚠ distance from origin/master NOT READ (… add --snapshot)`, is expected and its advice does not apply." The file ships to new projects.
- Run (scratch projects, plain build, then `goal-tree.py --print`): on `main` the first line is `⚠ distance from origin/main NOT READ (this run read no source — add --snapshot)`; on `rel/1.0` it is `⚠ distance from origin/rel/1.0 NOT READ (…)`. The quoted line exists only on `master`. No target compares the two: `w4-command-text` and `w4-command-followed` (whose world is on `master`) do not read this sentence.
- The consequence is small (an agent does not recognise the line and may build again); the severity is by the definition "a stated behaviour that does not hold".
- Smallest fix: write `origin/<branch>` in that sentence.

### CL1-2 — MINOR — `scripts/goal-tree.py:6848`, `scripts/session-state.py:2837`: two help texts name `master` in every project (claims A, F)

- `--landed`: "which of its tasks master's merged subjects name"; `--thread`: "until master's docs/goal-threads.md declares it". False words in a project on `main`. `_KEPT_BRANCH_WORDS` keeps them because a help text is printed before any lookup; "the default branch's" needs no lookup.
- Smallest fix: write "the default branch's" in both, and drop their entries from the kept lists.

### CL1-3 — MINOR — `scripts/session-state.py`, `NoDefaultBranch`: with no remote `origin`, the advice is a command that cannot work (claims A, F)

- In a project with no remote, the build's asks sentence, `--agenda` and `--done` all say `run git remote set-head origin -a`. Run there it exits 128 (`'origin' does not appear to be a git repository`); the plan measured the same (line 72). The cause quoted beside it is true, so nothing false is stated about the project, but the repair is wrong.
- Smallest fix: where `origin` is not a remote, say "add a remote named origin" and leave the command out.

## Held

- **A.** Real scripts in scratch projects. `main`, `rel/1.0` and a project with no local record: exit 0, page built, neither `master` nor `origin` on the page, `--done` of an unlisted thread names `origin/main`. No remote and an unreachable one: exit 2 with the cause, no page; `--done` says `thread NOT CHECKED`. A record that names a branch now gone: exit 2 with the repair, and the repair works. A record that names an older branch the remote still has is believed without a word: the bound the docstring declares. On `main`, only CL1-1 and CL1-2 still say `master`.
- **B.** The joined tree against the seven task branches: no manifest line lost, no mutation name twice, no dict key twice. Against the merge base: one mutation name gone (`backlog_vocab.json`, no record gives `{}`; its replacement states the new rule) and four case names gone, each still there in other words. In the eight scripts read, `fine case` is the only literal case name used twice, and master has it too.
- **C.** `goal tree page -> <path>  (Ask tray lifted from …)` is read right by `w4_plain_rule`. The needs-you skill's `⚠ answered in <ask> — if so, change its status word` is what goal-tree.py prints. The freshness lines the command file quotes are goal-tree.py's, and `regen-pages.py --page goal-tree` passes them on (its `--all` does not: CX4-3 of Task 9, filed).
- **D.** All 31 required targets read MET here, in three groups by `--only`; `w4-subset-holds` and `w4-conventions`, the two not required, read NOT MET for the missing conventions page. Wrong products, in a scratch copy: `default_branch` always `master` turns `w4-main-state-report` red; the command file with a wrong first or second command, `w4-command-followed`; other words for "nothing waits", `w4-page-waiting`; a renamed sweep line, and `has_nightly_sweep` always true, `w4-no-sweep-lines`; no first-page retry, `w4-qbox-first-page`.
- **E.** `--anchors .` exit 0: 126 manifests, 11512 entries, each count equal to its pin. `sweep-growth.jsonl`: 485 rows, all parse with the same four keys, none twice. `check-shipping-sets.py --self-test` 241/241, the link pin included.
- **F.** The threads template and the command file name only files the project has, apart from CL1-1 to CL1-3.
- **G.** Not a loosening, in what I read: `ci.yml` gains one step and loses none; no pin count falls; `backlog_vocab.py` with no record now reads each row by its own status word, which is stricter, and this repository has the record; a record that is a dangling link or a folder still raises; `session-state.py` drops its two sweep lines only where both checkouts are known and hold no such workflow, and this repository still prints them. The plain build with no runner registered is the known, approved one.

## Not checked

- `--landed` with a plan that declares `lands-as`, by my own run on `main`: only the suite covers it.
- Wrong products for the other required targets (`w4-main-page`, `w4-page-words`, `w4-page-links`, `w4-served`, `w4-features-links`, `w4-page-nodes-threads`, `w4-backlog-page-unchanged`, `w4-closure`, `w4-plain-builds`, `w4-print-out`, `w4-here-refuses`, `w4-command-shipped`, `w4-command-text` and R1 to R13).
- The mutations themselves (CI's sweep), the full suites of goal-tree.py, session-state.py and check-explain-waves.py.
- The 1,276 changed lines of goal-tree.py were not read line by line for G; the runs above and the manifests are the evidence.
- The step's time in CI: 12 min is the cap; the longest group here took 134 s.

VERDICT: NOT CONVERGED
