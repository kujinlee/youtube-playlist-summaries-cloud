<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX2-1 — Major — [goal-tree-conventions.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t12/scripts/goal-tree-conventions.md:121): the answer instructions point to a file that is not shipped.** The page tells a new project’s reader to consult `.agents/skills/needs-you/SKILL.md` to answer a question. The wave-4 scratch project did not contain that file:

```text
$ HOME=<scratch> TMPDIR=<scratch> /usr/local/bin/python3.12 <scratch>/extra.py
SKILL EXISTS False
```

The example question appeared on the page, and adding the skill’s `## Answer` form removed it, but the new reader cannot learn that form from the shipped files or the page. **Smallest fix:** include the answer form on the page or ship the named skill with the subset.

**CX2-2 — Major — [goal-tree-conventions.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t12/scripts/goal-tree-conventions.md:67): the malformed-question row states the wrong exit and page behavior.** With a correctly named ask containing `# question` followed by `no choices`, the page says exit 2 and an old page or none. The builder instead exited 0 and built a new page, both with and without an earlier complete build:

```text
$ HOME=<scratch> TMPDIR=<scratch> /usr/local/bin/python3.12 <scratch>/finalcheck.py
BAD ASK NO EARLIER 0 True 'goal tree: snapshot logged ...'

$ HOME=<scratch> TMPDIR=<scratch> /usr/local/bin/python3.12 <scratch>/extra.py
ASK malformed rc 0 ... 'goal tree: snapshot logged ...'
```

**Smallest fix:** distinguish the ask-store errors that stop a build from an invalid decision block that does not; describe what the page shows for the latter.

**CX2-3 — Major — [check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t12/scripts/check-explain-waves.py:5867): `w4-conventions` accepts an example that fails when pasted.** Replace the first example’s quoted `what` argument with an unquoted `*`. The checker passes the literal asterisk as an argument, while both shells expand it to the scratch project’s filenames:

```text
$ HOME=<scratch> TMPDIR=<scratch> /usr/local/bin/python3.12 <scratch>/falsify.py
WRONG PAGE CHECK (True, 'a line for each of 13 inputs, and both examples run')
WRONG PASTE /bin/bash 2 ... session-state.py: error: unrecognized arguments: show it to a new reader
WRONG PASTE /bin/zsh 2 ... session-state.py: error: unrecognized arguments: show it to a new reader
```

The plan says an example that does not run as written must fail this target. **Smallest fix:** execute the fenced shell block in the isolated project, or reject shell expansions that the checker does not execute.

**CX2-4 — Minor — [goal-tree-conventions.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t12/scripts/goal-tree-conventions.md:40): `.gitkeep` is not required once a tracked ask keeps the directory.** The page says `docs/asks/` must hold an empty `.gitkeep`. In a scratch repository, I removed it, committed a valid ask, and cloned the repository:

```text
$ HOME=<scratch> python3 <scratch>/gitkeep.py
clone asks: ['2027-01-15-search-box.md'] gitkeep: False
```

The generated page also built successfully with the valid ask and no `.gitkeep`. **Smallest fix:** say that an empty ask directory needs `.gitkeep` to survive cloning; a tracked ask also keeps the directory.

## Held

**A.** I ran the thirteen spec rows R1–R13 with no earlier page and after a complete build. R1–R6 and R8–R13 matched the instrument’s expected exit, message and page-state checks. R7 built successfully in both states on `main`; its instrument check reported that its input had not changed because this trial already started on `main`. The additional malformed-question-body row is CX2-2. The valid example question appeared on the page and disappeared after an `## Answer`.

**B.** Pasting the ledger example followed by `--done` in bash and zsh exited 0 in each and printed the documented missing-thread warning. The instrument accepted the thread example and showed it under its goal. Python 3.10 produced the documented `page_chrome.py` syntax error; Python 3.12 built the page. The named `docs/explainers` export worked when that directory did not yet exist. The fold’s example parser accepted a line continuation, blank line and comment, rejected a prompt-sign prefix, and rejected a distinct `false` line. It did accept two identical command lines; both happened to succeed in the scratch project.

**D.** The two targets appear in `ci.yml` and `WAVE4_REQUIRED`; the diff also updates the corresponding expected lists. CX2-3 gives a wrong page the target accepts.

**E.** `git diff 7ba0249e8^ 1c7cec522 -- docs/marketplace/components.json docs/marketplace/shipping-sets.json` shows the page added to the goal-tree component and shipping set, with the associated expected count changed from 3 to 4.

**F.** For the two Task 12 commits, **not a loosening**: the CI change adds required targets, and the fold adds an example-block refusal. The flagged answers below also address changes elsewhere on the branch relative to master.

The scratch directory was deleted; `git status --short` produced no output.

## Not checked

**A.** The malformed-question trial covered a bad decision body with a valid filename; it did not exercise every invalid filename and text shape. I did not independently inspect every sentence on every generated page.

**B.** I did not test the answers-file variants, `.gitignore` behavior, or the changed-default-branch command end to end. I did not paste the Markdown thread example into a shell; it was applied as a thread line by the instrument.

**C.** I did not complete an independent walkthrough from an empty folder by following only the prose. The wave-4 fixture supplies the copied templates, git setup, remote and stand-in `gh`; CX2-1 identifies an absent source the page explicitly directs the reader to use.

**D.** I did not run a full CI mutation sweep or every possible missing-input, missing-example and missing-`.gitkeep` mutation. CX2-3 is the exercised failing-example counterexample.

**E.** I inspected the map diff; I did not independently run the full shipping closure check.

**F.** The flagged paths include work reviewed elsewhere on the branch. The answers use those earlier review results where the Task 12 commits did not change the path; this was not a fresh exhaustive execution of every flagged failure path.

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
LOOSENING-CHECK efd402e621ef: finding: queued human messages are accepted as owner prompts where master omitted them
LOOSENING-CHECK 3f8bc8969376: finding: a human turn containing an empty command-name wrapper can now be shown as a prompt where master reported NOT EXTRACTED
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
