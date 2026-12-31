Reviewed head: baac5cabe0e70527884c1a98a81e56747a9e6400

## Findings

### CL5-1 (MINOR): a branch name with a leading dash is an option in the printed command

- **Place:** `scripts/goal-tree.py:3546-3549` (`collect`, the message for a branch that origin does not have).
- **Claim:** the round 4 fold quotes the name for the shell "because a remote can choose that name"; the command sends that branch up.
- **What is true instead:** `shlex.quote` returns `--mirror` and `-d` unchanged, and git reads them as options. Run in a scratch folder with a bare remote whose HEAD was `refs/heads/--mirror` when cloned and which then lost that branch: the message printed `git push origin --mirror`. Obeyed, it exited 0, DELETED the remote's other branch (`- [deleted] keep`) and sent every local ref, remote-tracking refs included. With `-d` it exits 128. `git check-ref-format` accepts both full names. The other hostile names (`$(touch$IFS'x')`, `a'b`, a backtick pair, `a<b>&c`) sent exactly their own branch and ran nothing.
- **Why MINOR:** the state needs a remote that names such a default branch and then loses it, and the odd name stands in the sentence.
- **Smallest fix:** print the full name: `git push origin {shlex.quote("refs/heads/" + branch)}`; add a case with the name `--mirror` whose remote holds a second branch.

### CL5-2 (MAJOR): one mutation added by the round 4 fold does not die through its named case, so CI's sweep will reject it

- **Place:** `scripts/mutations/goal-tree.json`, entry `explain wave 4 cut 5: a branch name goes into a printed command unquoted`; its case `explain wave 4 cut 5: the advice for a branch origin lacks, obeyed, ends the message` in `scripts/goal-tree.py` (`_cases_1115_c5`, the line `told = [shlex.split(...)]`).
- **Claim:** the entry goes red through the case it names.
- **What is true instead:** the hostile record is `it's`. With the quoting removed, the message holds `git push origin it's`, and the case's own `shlex.split` raises `ValueError` before the case is recorded. I applied the entry's edit by hand in a scratch clone and ran the suite with the harness's own stop argument: exit 1, and the only failure line is `[FAIL] suite body ended early: ValueError`. The named case is never printed. `check-plan-code.py` accepts exit 5 with the named case red, or exit 1 with every `expect` name red exactly once; here it takes the `unnamed` branch ("matched 0 red case(s) ... it was caught by something else") and the shard is red.
- **Smallest fix:** a name that still splits when it is not quoted, `it''s` (two quotes), in the case's third row and in its expected list. Run in scratch: the clean suite passes 1210 of 1210, and the mutant exits 5 with the named case red.

## Held

- **A (the fold of round 4).** The four odd names I tried other than a leading dash (`$(touch$IFS'x')`, `a'b`, a backtick pair, `a<b>&c`) each sent exactly their own branch and ran nothing. On the page, `<img/src=x/onerror=alert(1)>'q` and `a<b>&c` are escaped, with no tag of their own, and the command reads whole, there and in `--print`. The fold's other new mutation (`a branch origin lacks is never sent up`) and the two re-bound session-state ones (`the branch is guessed where the rule raises`, `the repair asks the remote for its HEAD`) die through their named case. The clean suites: goal-tree 1210 of 1210, session-state exit 0.
- **B (line by line).** Read whole, production code and cases: the diffs of `session-state.py`, `backlog_vocab.py`, `backlog_status.py`, `gen-features-page.py`, `gen-backlog-page.py`, `regen-pages.py`, `brief-compose.py` and `goal-tree.py` (2841 diff lines). No wrong result, escaping exception or failed read shown as empty was found beyond the two findings.
- **B and A, mutations applied by hand in scratch clones.** Dead through the named case: session-state 20 of 20 changed or new, backlog_vocab 4 of 4, backlog_status 1 of 1, gen-features-page 4 of 4, regen-pages 1 of 1, goal-tree 41 of 48. One is CL5-2. No verdict for six: `a hand-off keeps its ledger note in the ref` (120 s passed), the two of backlog #406, `backlog #847 R1-L3` and the two of backlog #862 Phase 6 (not run).
- **C (this repository).** In two scratch clones, one with master's scripts and one with the head's, these gave the same output and exit code: the refusal of the plain `goal-tree.py`, `--snapshot --print`, `--print`, `--agenda`, `--landed <plan>`, `--owed-idle`; `session-state.py` alone, `--add`, `--done` with a known and an unknown id; the features and backlog generators. The three pages are equal but for the build stamp and the path. The one difference is the planned one: on an empty page root the head takes the question box from the seed page, where master warned and built without it. `regen-pages.py` builds the same pages.
- **D (the three documents).** Run in a new scratch project: the first lines and exit codes that the command file states; the copy command for a missing threads file, obeyed; a folder in the file's place (exit 2); a malformed line named by its number (exit 1); an unknown goal heading named; the list of links left out; the message for an answered decision row; the refusal that names the page runner where one is registered; the template's own commands. All are as stated.
- **E (loosenings).** Not a loosening, for each of the 58 lines that `check-merge-ready.py --flagged-block` lists; I read each in its hunk. By place:
  - `agent-watchdog.py:237-238`, `check-idle-stop.py:473, 1298, 1427`: a heartbeat folder that cannot be listed, and a deadline that passes first, are now CANNOT RUN; both still block. The ledger pass ends 0.5 s earlier, so it can only refuse more.
  - `backlog_status.py:3190-3191`, `backlog_vocab.py:274-277`: the declared counts rise (106 to 107, 7 to 13); the new exit code still gives 1 for a failed case, and gives 4 where cases did not run.
  - `backlog_vocab.py:95`: with no record no row is pending, so every row is held to the strict rule; a folder, or a link that leads nowhere, in the record's place is refused. This repository's own record is held by a case.
  - `check-explain-waves.py`, all lines: helpers split or given a parameter whose default is the old value; every `NotRun` is still raised; the case about step keys now covers a fifth command.
  - `compaction-state.py:117, 130, 1547, 3666`: comments, a self-test guard that also catches `SystemExit`, and an exit that keeps the code.
  - `gen-backlog-page.py:1376-1377`, `gen-features-page.py:1950, 3353`: the same refusals with other words; the copy command is now `cp -n`, which cannot overwrite.
  - `goal-tree.py:294-296, 488-492, 1083-1085, 3547-3548, 4017, 6563, 6685-6686, 6813-6819, 6868-6875`: the same refusals and exit codes; the branch and the runner are passed in. The plain command building a page where no runner is registered is the approved change.
  - `session-state.py:16`: a comment.
  - `ci.yml` only gains a step; no hook and no setting changed.

## Not checked

- **A:** the printed placeholder `<default-branch>` typed literally; a remote over ssh or https; another version of git.
- **B:** the time bounds against a really slow page build or remote (read, not run). The goal-tree mutations without a verdict above, and the two of `gen-backlog-page.json` (each passed 150 s here with other suites running: no verdict). The branch's other changed scripts (`compaction-state.py`, `check-idle-stop.py`, `agent-watchdog.py`, `check-explain-waves.py`) were read only at their flagged lines, for E.
- **C:** the "what changed since" request in its real form (JSON on standard input) was not compared with master; the page server was not run.
- **D:** the needs-you skill's sentences on a page rebuilt when an ask changes, and on the check on every pull request, need this repository's runner and workflow; they are older than this branch.
- **E:** nothing open. The targets of `check-explain-waves.py` were not run, and CI has not run on this head.

## Loosening answers
LOOSENING-CHECK 0d64286ecb18: not a loosening
LOOSENING-CHECK 0b4ac06911d5: not a loosening
LOOSENING-CHECK 891bfebe92bb: not a loosening
LOOSENING-CHECK ae301f0f8ae3: not a loosening
LOOSENING-CHECK 8a4c408f8dab: not a loosening
LOOSENING-CHECK b0d470a586a9: not a loosening
LOOSENING-CHECK bd7167c6099c: not a loosening
LOOSENING-CHECK 32f293323ffb: not a loosening
LOOSENING-CHECK 0555abcd03f0: not a loosening
LOOSENING-CHECK 8e8341dc64b2: not a loosening
LOOSENING-CHECK cf73899a6e33: not a loosening
LOOSENING-CHECK b0c03c175500: not a loosening
LOOSENING-CHECK d747dc7c1b47: not a loosening
LOOSENING-CHECK ddb5bdef08c1: not a loosening
LOOSENING-CHECK 42beb9bcb97c: not a loosening
LOOSENING-CHECK f97d37d4ed9c: not a loosening
LOOSENING-CHECK a75c4d23ed82: not a loosening
LOOSENING-CHECK fbf83759ad7e: not a loosening
LOOSENING-CHECK 34618ab169c1: not a loosening
LOOSENING-CHECK 8be5b0ef258a: not a loosening
LOOSENING-CHECK f06a69b6dd0c: not a loosening
LOOSENING-CHECK 184c4765f15f: not a loosening
LOOSENING-CHECK d64149c7f733: not a loosening
LOOSENING-CHECK aca89ba668aa: not a loosening
LOOSENING-CHECK fd9ace6d06ac: not a loosening
LOOSENING-CHECK c31cebe3d0a6: not a loosening
LOOSENING-CHECK ec7a3ce54b17: not a loosening
LOOSENING-CHECK 95854d3e9c5e: not a loosening
LOOSENING-CHECK 038f1d0549a3: not a loosening
LOOSENING-CHECK efd402e621ef: not a loosening
LOOSENING-CHECK 3f8bc8969376: not a loosening
LOOSENING-CHECK 12c47a19a0d1: not a loosening
LOOSENING-CHECK 9e0e8b2207ac: not a loosening
LOOSENING-CHECK 08521a3c1a94: not a loosening
LOOSENING-CHECK bbeb6943b6a3: not a loosening
LOOSENING-CHECK 51b4297a145c: not a loosening
LOOSENING-CHECK 7b1954458791: not a loosening
LOOSENING-CHECK 7ab1abd3f468: not a loosening
LOOSENING-CHECK d5cbdfaadbe6: not a loosening
LOOSENING-CHECK 669177e3d501: not a loosening
LOOSENING-CHECK 708e41ab0dc2: not a loosening
LOOSENING-CHECK 0312ef9241e1: not a loosening
LOOSENING-CHECK 5797d67e1062: not a loosening
LOOSENING-CHECK b8e6da8a39a2: not a loosening
LOOSENING-CHECK d9400964149e: not a loosening
LOOSENING-CHECK 0effd2b36bdf: not a loosening
LOOSENING-CHECK 390f06b65a80: not a loosening
LOOSENING-CHECK 1950b49f2e44: not a loosening
LOOSENING-CHECK 0245acf53598: not a loosening
LOOSENING-CHECK b1955b070ac7: not a loosening
LOOSENING-CHECK 7d0aa9d71823: not a loosening
LOOSENING-CHECK 8725555b392c: not a loosening
LOOSENING-CHECK 899c06a9709a: not a loosening
LOOSENING-CHECK d913f7aca02e: not a loosening
LOOSENING-CHECK 48881d62a577: not a loosening
LOOSENING-CHECK 5ff26a8e5e1c: not a loosening
LOOSENING-CHECK a7641441291c: not a loosening
LOOSENING-CHECK 16ecf4461e7a: not a loosening

VERDICT: NOT CONVERGED
