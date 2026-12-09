<!-- codex-review: model=gpt-6.1-terra -->

**Findings**

- **HIGH — An empty or incomplete `node_modules` still makes a healthy suite red.** [scripts/check-selftest-counts.py:635](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-869-selftest-counts/scripts/check-selftest-counts.py:635) treats any directory as sufficient. In an archived checkout with an empty directory, `--only build-shipped-corpus.py` exited **1** and printed `its own cases are red ... Fix the suite first`. With the directory absent, the same command exited **2** and named the suite `NOT RUN` / `NOT CHECKED`. A directory missing a required package has the same unchecked precondition; I did not separately run that fixture.

- **MEDIUM — The node-suite list can drift without detection.** [scripts/check-selftest-counts.py:623](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-869-selftest-counts/scripts/check-selftest-counts.py:623) is hand-maintained. Its test only checks that listed names are pinned; it does not detect a newly node-dependent pinned suite. A `node_half` fixture with `n.py` listed and `new.py` unlisted, with dependencies absent, returned `new.py` in the run list and only `n.py` as `NOT RUN`. Thus the stated “loud” behavior depends on the new suite’s own failure behavior; this fixture does not establish that it can never falsely pass or falsely report red.

The directory check follows a valid symlink, treats a broken symlink as absent, and ignores a `node_modules` in the parent directory. It uses the supplied repository root, not the caller’s current directory. A parent-only fixture returned the listed suite as `NOT RUN`; an empty-directory and a valid-symlink fixture both returned it for execution.

A synthetic red-plus-not-run report returned **2**, printed both the red and not-run entries, and did **not** print the new “every suite that ran agrees” line. With no red entry, it printed that line and returned **2**.

Requested checks and controls:

- `--self-test`: **68/68**, exit 0.
- `--only scripts/check-selftest-counts.py`: **1 of 102** pinned suites verified, exit 0.
- In scratch outside the repository, inserting the new test block into the master script failed at its first new case with `TypeError: audit() got an unexpected keyword argument 'node_suites'`. The remaining new cases therefore did not execute against master.
- Hand-applied mutations 1, 2 and 3 in scratch: respectively **65/68**, **67/68**, and **65/68**, all exit 1.

I inspected direct node references in the five listed suites, including `node`/`markdown-it` in `build-shipped-corpus.py`, `node`/TypeScript in `check-paid-caller-arrival.py`, and `node`/jsdom in `transcript_browser.py`; `check-shipping-sets.py` also links dependencies into its fixtures. I did **not** complete a transitive census of all pinned suites’ node use, independently run a missing-package fixture, or execute all remaining new cases against master after adapting the incompatible test interface. No repository files were edited or committed, and no remote was contacted.

## Loosening answers
LOOSENING-CHECK 37c10fd441c2: not a loosening
LOOSENING-CHECK 1b0ee63dc27e: not a loosening
VERDICT: NOT CONVERGED
