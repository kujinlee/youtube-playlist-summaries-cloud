<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX2-1 — Major — `scripts/gen-goals-page.py:363` — claims A and B.** A successful Git lookup that takes more than 20 seconds now becomes `unknown`. Before this change, the two lookups in `main` had no timeout, so the same lookup could finish and supply its value. A healthy but slow repository can therefore show `unknown`, and the separately timed card lookup can disagree with the top line.

I ran `commit_words` with an injected runner that executes a successful command taking 21 seconds, then ran the same command without the newly imposed timeout:

```text
result: unknown
seconds: 20.0

unbounded result: 0 2027-01-01
seconds: 21.0
```

The comparison against the preceding code was:

```text
$ git show bfff1dd85:scripts/gen-goals-page.py | rg -n -A 5 'sha = subprocess.run'
2643:    sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
2644-                         capture_output=True, text=True).stdout.strip() or NO_COMMIT
2645-    stamp = subprocess.run(["git", "log", "-1", "--format=%as"], cwd=ROOT,
2646-                           capture_output=True, text=True).stdout.strip() or NO_COMMIT
```

Smallest fix: preserve the unbounded behavior for these lookups, or otherwise make the timeout an explicitly accepted change to the stated behavior. Obtain the displayed commit values from one consistent observation.

**CX2-2 — Major — `scripts/gen-goals-page.py:356` — claims B and G.** A damaged commit object can leave the top-line commit and card commits populated while the top-line day says `unknown`. The new case only damages HEAD or config, where all lookups fail; it does not cover an object that `rev-parse` can name but `log` cannot read.

In a scratch repository, I committed once, removed that commit’s loose object, and ran the actual Git commands and `commit_words`:

```text
git rev-parse --short HEAD => 0 '3c34241' ''
git log -1 --format=%as => 128 '' 'fatal: bad object HEAD'
git rev-parse HEAD => 0 '3c34241744e16497b92bf6aee4dd19e4b997d4ed' ''
git rev-parse -q --verify HEAD => 0 '3c34241744e16497b92bf6aee4dd19e4b997d4ed' ''
page values: 3c34241 unknown 3c34241744e16497b92bf6aee4dd19e4b997d4ed
```

Smallest fix: resolve and validate the commit and its day together, then share the resulting state with the top line and cards. Add a damaged-object case.

**CX2-3 — Minor — `scripts/check-explain-waves.py:6651` — claim D.** The document-count pattern is not confined to the footer. A page without the footer’s sentence can be MET when a pull-request line supplies the matching words. I called `w5_words_rule` with a valid run observation whose visible words ended in `PR #7 on 1 documents, 0 with a milestone spine` and contained no footer sentence:

```text
(True, '1 pages: 1 nodes, 0 a name only, 1 documents, 0 with a spine, 0 with no anchor, as counted in the world; no file count, no record without a file, no promise of a check')
```

Smallest fix: read the count from the footer element or anchor the pattern to enough of the footer’s actual sentence, and add a case where the footer is absent but a PR line supplies the count-shaped text.

## Held

- **A:** The tested damaged HEAD and config paths have cases for `unknown`; the time limit and damaged-object qualification are findings above.
- **B:** The two consistency failures above are reproduced. I found no consumer of the generator’s card `head` in the named hook, server, goal tree or wave checker.
- **C:** The changed W7 wording is in the renderer, plan and spec. A search for the old exact sentence outside review documents found no remaining occurrence.
- **D:** The real generated fragment matched the documents pattern with `90`. The requested single-target runs reported `MET: w5-page-words` and `MET: w5-plain-builds`; each command exited 1 because the output says to add the target to `--require`. CX2-3 limits the rule’s coverage.
- **E:** The documented `unread_headers` and `w5_words_rule` bounds describe the reviewed cases. The `commit_words` behavior needs the qualifications in CX2-1 and CX2-2.
- **F:** The newly added document-count case detects the old broad pattern for the examples it supplies, but does not establish the stronger footer-only claim; see CX2-3.
- **G:** W7’s changed wording agrees across the renderer, plan and spec. W2’s agreement across the three places fails in CX2-2. W3 is assigned to the unbuilt Task 4.

## Not checked

- **A:** I did not execute every listed Git state, including packed refs, worktrees, submodules and unsafe ownership.
- **B:** I did not exercise every possible transition between the separate Git calls.
- **C:** I did not exhaust every history shape or every document and mutation for semantic references to the old wording.
- **D:** I did not run all instrument worlds beyond the two requested targets.
- **E:** I did not independently verify the backlog #1158 bound in every merge history.
- **F:** I did not run the mutation sweep or independently reconcile every pin, growth figure and spend-log row.
- **G:** I did not independently exercise every plan and spec case row.

## Loosening answers
LOOSENING-CHECK cc2f536c2e1b: not a loosening
LOOSENING-CHECK 55a1cfe379cc: not a loosening
LOOSENING-CHECK 09db86327bce: not a loosening
LOOSENING-CHECK d58524756171: not a loosening
LOOSENING-CHECK c94eb0939a14: finding: a missing roots data file is accepted as empty instead of refused
LOOSENING-CHECK f045345806f2: finding: a missing roots data file is accepted as empty instead of refused
LOOSENING-CHECK 82209d723c47: finding: a missing roots data file is accepted as empty instead of refused
LOOSENING-CHECK 542a2295dbc1: finding: a missing roots data file is accepted as empty instead of refused
LOOSENING-CHECK f0103dfb1e98: not a loosening
LOOSENING-CHECK a7565e097abe: not a loosening
LOOSENING-CHECK aac660b36e3c: not a loosening
LOOSENING-CHECK 7d103dba5d97: finding: a run without docs/backlog-page.json can proceed instead of being refused
LOOSENING-CHECK c86a45e45421: finding: a run without docs/backlog-page.json can proceed instead of being refused
LOOSENING-CHECK a76a93ecb2ba: finding: a run without docs/backlog-page.json can proceed instead of being refused
LOOSENING-CHECK d0885cad9ca6: finding: a Git process that cannot start is caught and the generator can proceed where master raised
LOOSENING-CHECK 4ede46ff2105: finding: a Git process that cannot start is caught and the generator can proceed where master raised
LOOSENING-CHECK 1f270ac6418a: finding: a Git process that cannot start is caught and the generator can proceed where master raised
LOOSENING-CHECK 2f2fbf4162bc: finding: a Git process that cannot start is caught and the generator can proceed where master raised
LOOSENING-CHECK 435e20dbdb2f: not a loosening
LOOSENING-CHECK 9b43bf229e1a: not a loosening
LOOSENING-CHECK 188be4ed416a: not a loosening
LOOSENING-CHECK ea729382383d: not a loosening
LOOSENING-CHECK f17cd6676b21: not a loosening
LOOSENING-CHECK 7d3b95f32a6e: not a loosening
LOOSENING-CHECK e01a13b5a98b: not a loosening
LOOSENING-CHECK 9a78ba5e0502: not a loosening
LOOSENING-CHECK bc3bcec00a40: not a loosening
LOOSENING-CHECK b0749ca77488: not a loosening
LOOSENING-CHECK c5aa830f22ef: not a loosening
LOOSENING-CHECK 32992bd0bd77: finding: the goals runner may create a missing project docs/explainers directory where master expected none
VERDICT: NOT CONVERGED
