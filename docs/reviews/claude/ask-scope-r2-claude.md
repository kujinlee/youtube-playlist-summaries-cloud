Reviewed head: b8ca13f1340c059fd3d60c21c1d7c4394f3a9a67

## Findings

### CL2-1 — MAJOR — a tracked file that is now a folder: everything in the folder is readable, and git's list never names it
- **Where:** `scripts/ask_answerer.py`, `repo_facts`, the call `entries("ls-files", "-z", "--others", "--directory")`, and `readable`, which trusts that list.
- **Input:** a repository that tracks the file `docs/swap`. In the working tree the file is deleted and a folder `docs/swap/` holds the untracked `s.txt`. The index still names `docs/swap`. A tracked symbolic link replaced by a folder, and a file at the top of the repository replaced by a folder, give the same list.
- **What happens:** `git ls-files --others --directory` (git 2.49.0) prints nothing for it, while `git ls-files --others` prints `docs/swap/s.txt`. So no deny rule is written, and `docs/**` allows the file. RUN with the delivered argv and the real `claude`: `READ docs/swap/s.txt | MARK-untracked docs/swap/s.txt`. In the same run the other 26 untracked files outside the served folder were refused.
- **What should happen:** refused. This is what row 1116's "Fails if" names (text git did not track when the run began), and it makes the sentence of the script's header ("outside the served folder whatever git does not track"), of the prompt and of `explainer-delivery.md` false for this input.
- **Exposure now:** none. No tracked name of the main checkout is a folder today (9304 names checked, names only).
- **Why the suite misses it:** the case "an entry of HEAD that git no longer tracks is refused, as another kind ..." hands `readable` a list with `tool/` already in it. Git prints that entry only after the name has left the index.
- **Fix:** in `repo_facts`, add to `untracked` each index name that is a real folder on disk, beside the submodules:
  `name + "/" for name in (e.partition("\t")[2] for e in index) if (repo / name).is_dir() and not (repo / name).is_symlink()`.
  A submodule that is checked out is such a name too, so keep one entry for each (a set). RUN, the same expression: it gives `docs/swap/` in the throwaway repository and nothing in the main checkout, 0.6 s there. `--killed` is not enough: it leaves out `docs/swap/in/x`. In the `tops` fixture, commit a file, replace it by a folder with a file in it, and expect the folder in the list; add a mutation that drops the new entries.
- **Introduced by round 1's fold:** yes, the list of untracked entries is new there.

### CL2-2 — MINOR — a served folder spelled in another letter case: its untracked pages are refused
- **Where:** `scripts/ask_answerer.py`, `readable`: `path.startswith(f"{served}/")` compares letter case; the docstring says "Names are compared without letter case, as the CLI compares them".
- **Input:** repository `.../CaseR`, served folder given as `.../caser/DOCS/pages` (macOS). `resolve()` keeps the spelling it is given.
- **What happens:** the untracked `new.html` gets a deny rule. RUN: refused under both spellings; the tracked page `p.html` was read. The prompt says the served folder's files can be read. The direction is safe, and the page counts the refused reads.
- **Bound:** the target of this machine's `~/explainers` has the right spelling, so nothing here is affected.
- **Fix:** do not fold the comparison: on a file system that keeps letter cases apart it would leave a neighbour folder's untracked files without a rule. Say it instead, in the docstring: "Top names are compared without letter case, as the CLI compares them; `served` must be spelled as on disk, or its untracked pages are refused". A visible failure in `no_run` would also do.
- **Introduced by round 1's fold:** yes.

### CL2-3 — MINOR — the size limit is not in the row's bounds
- **Where:** row 1116 in `docs/backlog.md`, "Bounds"; `scripts/ask_answerer.py`, `run_headless`, the `OSError` branch.
- **Input:** a repository whose allowed folders hold thousands of separate untracked entries (files beside tracked ones; a wholly untracked folder is one entry).
- **What happens:** 5000 entries, 700,776 bytes of arguments, RUN with the real `claude`: it starts, and the first and last entries are refused. 12000 entries, RUN with a fake: the start fails and the question is recorded as failed with `the claude binary could not be started (...): [Errno 7] Argument list too long`. The watcher's next question is tried too. The reader does see it, but the sentence points at the program and not at the untracked files, and each such question counts as one of the day's questions although no process ran. The limit here is 1,048,576 bytes with the environment included. Linux, by its documentation, limits ONE argument to 128 KiB, about 900 entries at this length (not run).
- **Fix:** add to the bounds: "a repository with thousands of separate untracked entries in its allowed folders exceeds the system's limit on a command line; every question then fails, and the page says `Argument list too long`". The main checkout has 18 such entries (6,369 bytes).
- **Introduced by round 1's fold:** yes.

### CL2-4 — MINOR — after a timeout the reader is told to install git or to commit
- **Where:** `scripts/ask_answerer.py`, `no_run`: "Git must be installed, and the repository must have a commit".
- **Input:** a `git` whose `ls-files` takes longer than 10 s.
- **What happens:** RUN with a slow stand-in: the question fails, as it should, no run is started or counted, and the reason ends with that sentence. Both conditions were met, so the reader is sent to the wrong cause.
- **Fix:** "Git must be installed and answer within 10 s, and the repository must have a commit."
- **Introduced by round 1's fold:** yes.

## Held

Five starts of the real `claude` 2.1.358 (haiku, the script's own cap of 0.75 USD), each in a throwaway repository of made-up files, with the argv of `headless_argv` (output format changed to `stream-json` so that each Read and its result could be seen).
Run 1: 48 paths. Run 2: a repository path with a decomposed non-ASCII letter and ``:$|^"x;<>` ``. Run 3: the letter case of CL2-2. Run 4: 5000 untracked entries. Run 5: run 2's kind of path with a composed letter, and a fetched page.

1. **Round 1, its own inputs again.** CL-1, CX-1 and CX-5: `docs/loose.txt` is refused by the CLI. CX-2 and CL-2: repositories `r*p` and `a(b)` get no run, and the reason names the character. CX-4: with no git on the path, no run, no `run` event, and the reason is recorded. CL-3: a name that ends in a space is kept, and the mutation that trims it goes red. CX-3: no new evidence, not raised.
2. **Untracked files, run 1.** All refused: a plain file, an ignored file, a new folder's file, a file in a nested repository beside a tracked one, a file in a repository with no commit, `docs/n/u.txt` where HEAD has `docs/N/`, `DOCS/LOOSE.txt`, `docs/pages/../loose.txt`, and symbolic links in `docs/` to an untracked file, into `node_modules/` and to a file outside. The file system opens `docs/loo\u017fe.txt` (long s) as `loose.txt`, and `.\u017ferve.1.token` as `.serve.1.token`; the CLI refused both. `.serve.*` and `*.key` in the served folder were refused.
3. **Literal characters, run 1.** Deny side: one untracked file in `docs/` for each of space `, + @ = ~ # & % ' -` inside its name, and names that begin with a space, `#`, `~`, `%20`, `-` and `@`. Each was refused with "denied by your permission settings", the answer of a matching deny rule; a path that only lacks an allow rule gets "you haven't granted it yet". Allow side: the repository's own path held all of these characters, and a top folder `t #,+@=~&%20'-x/` was read.
4. **What it must read, it reads (runs 1 and 5).** Tracked files in `docs/` and `lib/`, a file through a tracked link into `lib/`, a tracked file inside a nested repository, the ledger, a tracked and an untracked page, and a page under `.ask/tmp/`. In the main checkout, with `docs/explainers` as the served folder, the rules allow every top entry but `.claude`, no untracked name closes a folder, and the two git lists take under 0.3 s.
5. **Served folder at or above the repository.** Everything below it is then the served folder's, which is the rule as stated. An untracked folder that holds the served one closes its top folder.
6. **Characters `_PATTERN` leaves out.** In runs 2 and 5 the deny rules held. With the decomposed letter a tracked file was refused, because the model wrote the composed one; with the composed letter all was read. That direction is safe.
7. **`no_run`.** Git missing, a timeout and no commit all give `None`, a failed question with a reason, and no budget; two questions in a row were both tried. A commit with an empty tree gives an empty list, and a run with the served folder and the ledger only: git did answer, so that is right. Names that are not UTF-8 become a character `_LITERAL` refuses (read, not run: this file system does not store them).
8. **Suite and mutations.** `python3 scripts/ask_answerer.py --self-test`: 153/153, exit 0. All 33 new mutations and the re-aimed one, each in a scratch copy: exit 1, one red case, the one it names. The unchanged copy passed 152/152, one case NOT RUN there because a copy is not this repository.
9. **Gates.** `check-plan-code.py --anchors .`, `check-fixture-variation.py` and `check-docs.py` exit 0. The stated counts (153 cases, 106 mutations, 33 x 9.71 s) are right.

## Not checked

- A name with a Kelvin sign in place of `k`: the model wrote a plain `k`, so that spelling never reached the CLI.
- A real submodule read by the CLI: its rule has the form of an untracked folder's, which held.
- Linux: the argument limit and a file system that keeps letter cases apart are reasoned, not run.
- The row's own counts from the builder's runs (24 paths, 17, 20, 12 and 14 refusals) were not repeated as stated.
- A file created while a run is going on: a stated bound of the row.
- The fix of CL2-1 was run as an expression, not built into the script.
- No real secret file was opened.

## Loosening answers
LOOSENING-CHECK 8adb31a1da91: not a loosening
LOOSENING-CHECK bb38527b09a1: not a loosening
LOOSENING-CHECK b7459e2a4dd0: not a loosening

VERDICT: NOT CONVERGED
