Reviewed head: 3f877c7a205d373d62ec9799cdc09bd743e4ba46

## Findings

**CL1-1 · MINOR · `scripts/goal-tree.py`, `_self_test_composed_here` (claim E).** The added case never compares the in-process
composer with a real child: each expected value is a literal, and `run` is a stand-in that returns "a process". A real
difference exists that it does not show. The same refused command, run through `_composed_here` and through
`subprocess.run`, gave exit 2 both times, but different words: `real.py: error: --content and --slug are required` (the
name of the calling script) against `brief-compose.py: error: …`. For a missing content file, exit code, output and the
traceback's end agreed. No production effect; no suite case depends on the name today.
Smallest fix: state this bound in the docstring, or add one element that compares a refusal with a real child.

**CL1-2 · MINOR · `scripts/goal-tree.py`, `_composed_here.question` (claims A, E).** The rule that repeats git's answers has no
element in the added case. Three plants there left the case green: no answer is ever reused; "no repository" is never
recognised; and the test for a repository is removed, so every folder shares one worktree list. The last is the harmful one.
The full suite does catch it, 1232/1233, through "#389 r1 X3: a worktree's plans are read when the MAIN checkout has no
.claude/plans/", so nothing is lost today, but only by a case about something else.
Smallest fix: one element that asks for the worktree list in a real repository and in a plain folder.

## Held

- **A.** Plants, the same edit in the tree of ac0c460d5 ("base") and in HEAD:
  - `brief-compose.py` `served_root()` given an empty environment + `write_page` reading stdout as the error text (together, with a
    removed note in `gen-work-lines.py`): HEAD full run 6 red. Base full run hit my 160 s limit after 4 red, the same first 4; the
    other 2 are red at base too when their blocks run alone. The `gen-work-lines.py` part turned nothing red in either.
  - `write_page` without `--slug` + `_compose_reason` returning the whole traceback: HEAD full run 12 red. At base only block 1115_c2 was
    run: 5 red, as at HEAD.
  - `brief-compose.py` without its `__main__` block (only a real child can show it): HEAD red through 6 cases that use a real composer.
  - `brief-compose.py` dropping the return value of `main` at exit: 1233/1233 at HEAD and 1232/1232 at base. Not caught before either.
  - `session-state.py`, thread parsing broken in two places: the same 12 cases red, and the same early end, in both trees.
- **B.** 996_t4 (861 to 870), 392_r1 (769 to 782), 1000_t8 (957 to 962, 964 to 971), and 1187, 1188, 1214 of 1115_c2 (index in
  `goal-tree.json`): each red through the case it names, at HEAD, block run alone, one at a time. Run with a driver of
  mine that applies the edit in memory, not with `mutrun.py`.
- **C.** 18 blocks (310 cases) in reverse order: 0 red. The four mutated blocks and `_self_test_composed_here` alone: 0 red. 1115_c2 twice in one
  process: 0 red. `os.environ` and the working folder are the same after the added case.
- **D.** `/usr/local/bin/python3.12`, empty scratch HOME, detached clone: 1233/1233, 85 s. Python 3.14: 1233/1233, 87 s. An earlier run at load
  about 230 had 3 red, all time-limit cases of backlog #862, which this diff does not change; they passed in every later unplanted run.
  session-state: 221/221.
- **E.** 11 of 15 plants in `_composed_here` turn the case red (status mask, exit codes, refusal words, traceback, streams, arguments,
  idle composers, other commands). Three green ones are CL1-2. The fourth, a reversed time-out comparison, proves nothing: with the
  case's limit of -1 it gives the same answer. Not compared: the script name (CL1-1), working folder, stdin, output
  encoding, state from import, `KeyboardInterrupt`, a composer that never ends (the docstring says the last).
- **F.** By reading: only self-test functions, the case count in the docstring and a decorator on `_self_test_body` change. No production
  function calls `_composed_here` or `_quick_suite`; `session-state.py` is patched only inside `_self_test_run`.
- **G.** The docstring says 1233 and 1233 ran. Every edit anchor of both manifests occurs once at both commits, in the same top-level definition.
- **H.** Not a loosening. The lines removed from `scripts/` are the case count, three `write_page` calls and one list, put
  back unchanged under a real-composer block, and one `with` line that gained a patch. No case or refusal is removed. The brief lists no
  flagged ids. `check-merge-ready.py --flagged-block` lists many for the whole branch against its master; none of the ones it
  gives for these two scripts is a line of this diff. I did not answer those ids.

## Not checked

- A: base was not run in full for the `--slug` and `__main__` plants; no plant in the readers of the shared syntax trees or in
  `page_chrome.provenance`. That no case changes a shared tree rests on a text search only.
- C: `_cases_862*`, `_cases_996_t3_main`, `_cases_996_replay`, `_cases_1000_t6`, `_cases_1000_t7*` and the body of the suite were not
  reordered. Files left behind outside the clone and the scratch HOME were not looked for.
- D: Linux; a changed clock; a checkout with another branch or uncommitted files.
- G: that each case at base still exists by name at HEAD was not compared by a list; it rests on the count and the diff.

VERDICT: CONVERGED
