<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Major — [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t13/scripts/check-explain-waves.py:6139)**

Claim A says both clone targets reject a page missing a goal. The reader accepts an ID anywhere in the HTML as evidence of a goal. In a committed scratch copy, I replaced `render_tree_html` with a function that emitted only hidden spans containing the node IDs. The page had no visible goal tree.

Command in that scratch copy:

```text
python3 scripts/check-explain-waves.py --wave 4 --run --only w4-clone-runner,w4-clone-command --require w4-clone-runner,w4-clone-command
```

Output:

```text
MET: w4-clone-runner — the command the plain one names built the page, with 45 goals, what waits on the owner, the archive link and the refresh line ...
MET: w4-clone-command — 3 commands, the tree printed, the page built, one command file ...
2 met, 0 not met, 0 not run
```

Smallest fix: check that each expected ID belongs to a rendered goal section with its goal content, rather than accepting an arbitrary element carrying the ID.

**CX2-2 — Major — [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t13/scripts/check-explain-waves.py:5322)**

Claim A says both targets reject a page lacking the part on what waits on the owner. `_needs_part` accepts an empty section. In a separate committed scratch change, I made `needs_html` return only `<section class="needs none"></section>`.

Running the same command produced:

```text
MET: w4-clone-runner — the command the plain one names built the page, with 45 goals, what waits on the owner, the archive link and the refresh line ...
MET: w4-clone-command — 3 commands, the tree printed, the page built, one command file ...
2 met, 0 not met, 0 not run
```

Smallest fix: require the section to contain the owner-waiting content or the explicit “nothing” state, not just the section tags.

## Held

- **F:** In a depth-one scratch checkout, the same `--only` and `--require` command reported both targets `NOT RUN` and exited 2:

  ```text
  NOT RUN: w4-clone-runner — not every commit is in this tree's history (a shallow clone?): the page's runner refuses a clone of it
  NOT RUN: w4-clone-command — not every commit is in this tree's history (a shallow clone?): the page's runner refuses a clone of it
  0 met, 0 not met, 2 not run
  exit=2
  ```

## Not checked

- **A:** The other missing-goal, unusual-identifier, and command-credit cases were not exhaustively tested.
- **B:** The nine suites and wave 1’s full input equivalence were not tested.
- **C:** The cuts and base counts were not fully audited.
- **D:** The changed mutations and wave 3 suite names were not run or fully audited.
- **E:** The bounds and remaining promises were not fully audited.
- **G:** The flagged paths were not all compared against master. The unanswered IDs remain on hold; I cannot responsibly label them “not a loosening.”

The scratch directory was deleted, and `git status --short` reported no changes in the worktree.

## Loosening answers
LOOSENING-CHECK 56307464ce03: not a loosening
LOOSENING-CHECK 25db9dcba3da: not a loosening

VERDICT: NOT CONVERGED
