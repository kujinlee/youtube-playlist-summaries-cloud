<!-- codex-review: model=gpt-6.1-terra -->

- **BLOCKER — [scripts/check-shipping-sets.py:303](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-868-shipping-sets/scripts/check-shipping-sets.py:303): checkout executes configured smudge filters against the real repository.** Fixture: a committed `.gitattributes` assigns `*.py` to a filter configured to create a file in the source worktree. `python3 /tmp/review868.py` printed `filter result [('a.py', 'b.py')] repository touched True`. The temporary index and worktree do not isolate filter side effects. A filter can therefore modify repository files, config, refs, or hooks; this introduces side effects that the master version did not have.

  The kill fixture, `python3 /tmp/review868-kill.py`, printed `SIGKILL exit -9 child continued and touched repo True real index.lock False`. The checkout’s filter survived the killed caller and wrote afterward. This fixture found no real index lock, but demonstrates a surviving process and a real worktree write.

- **MEDIUM — [scripts/check-shipping-sets.py:292](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-868-shipping-sets/scripts/check-shipping-sets.py:292): inherited Git environment can select a different repository.** Fixture: the supplied root contains `a.py -> b.py`, while `GIT_DIR` and `GIT_WORK_TREE` name a second repository containing `x.py -> y.py`. `python3 /tmp/review868-env.py` printed `result [('x.py', 'y.py')]` for the first root. Separately, `python3 /tmp/review868.py` printed `core.worktree [('a.py', 'b.py')]` and `environment [('a.py', 'b.py')]` when both settings pointed at the intended fixture.

- **LOW — [scripts/check-shipping-sets.py:304](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-868-shipping-sets/scripts/check-shipping-sets.py:304): a checkout failure loses outside-link notes.** Fixture: a committed relative symlink leaves the tree and another tracked file’s blob is missing. `python3 /tmp/review868-note.py` returned `NOT RUN: git ... checkout-index -a exited 1: error: unable to read sha1 file of b.py` with no `NOTE`. Checkout fails before the code enumerates symlinks, so the NOT RUN handler has no note to preserve.

Verification of the requested cases:

1. The real-repository and SIGKILL results are above. The tests do not establish that every possible lock or repository record is untouched.
2. `python3 /tmp/review868.py` returned `NOT RUN` for a missing blob; `python3 /tmp/review868-timeout.py` returned `NOT RUN` for an injected checkout timeout. The `..` and `.git` refusal fixtures passed in the unmodified self-test. These cases did not produce an empty or partial edge set; the missing-note fixture above shows the qualification.
3. `python3 scripts/check-shipping-sets.py --self-test` printed `234/234 self-test cases passed`, including the R2-CX-M1, R3-CL-M1, R3-CL-L1, gitlink and relative-link fixtures. Thus those fixtures agree with the live reader, subject to the missing-note failure above; this is not proof for every possible link layout.
4. Two manifest mutations were hand-applied in scratch copies outside the repository. Running their `--self-test` commands killed both: suppressing the `read-tree` failure made the `..` and `.git` fixtures fail; dropping the relative-link note made both relative-link fixtures fail. Those scratch runs lacked Git metadata and the renderer, so their overall suite results were unavailable.

VERDICT: NOT CONVERGED
