<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — Major — [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1131/scripts/goal-tree.py:6979) — Claim B.** Two projects can both pass the ownership check before either writes. The later write silently replaces the earlier page.

In scratch, I initialized two project repositories and ran two builds through `main`, using the self-test’s fake Git responses. The probe synchronized them immediately after `other_project()` read the absent page and delayed project A’s write:

```text
$ HOME=…/home TMPDIR=… python3 …/race2.py
project-b rc= 0 CANNOT RUN= False
project rc= 0 CANNOT RUN= False
final marker= <!--goal-tree: built for /private/tmp/review1131.8jZKqK/race2/project-->
```

Both reported success; project A wrote last and project B’s page was lost without a warning. The smallest fix is to serialize the ownership check and both page writes under a shared lock, then recheck ownership while holding it.

**CX1-2 — Major — [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1131/scripts/goal-tree.py:6809) — Claims B and D.** Recomposition drops the ownership marker, so the next project regards the page as unowned and replaces it. The marker is appended to the page but absent from its saved fragment.

I recomposed project A’s scratch page from its saved fragment, using the shipped composer and seed:

```text
$ python3 scripts/brief-compose.py --content …/goal-tree.fragment.html \
    --slug goal-tree --title 'Goal tree' --source .agents/skills/explain-topic/seed-page.html \
    --out …/goal-tree.html
✅  …/goal-tree.html  (tray lifted from seed-page.html)
$ tail -2 …/goal-tree.html
</body>
</html>
$ HOME=…/home TMPDIR=… python3 …/recompose-check2.py
owner before: ''
rc: 0 refused: False
changed: ['home/explainers/goal-tree.fragment.html', 'home/explainers/goal-tree.html', 'project-c/.claude/goal-tree-log.jsonl']
last line: <!--goal-tree: built for /private/tmp/review1131.8jZKqK/race2/project-c-->
```

The check used a newly initialized project C and the existing `main` test seam. Preserve ownership through recomposition, or store it in durable metadata that the composer does not discard.

**CX1-3 — Major — [compaction-state.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1131/scripts/compaction-state.py:410) — Claim A.** A person’s lone hand-typed command-name element still loses its tags. The parser accepts a name even when the other wrapper elements are absent.

```text
$ HOME=…/home python3 …/probe.py
hand single old= '/x' new= '/x'
```

The input was `<command-name>/x</command-name>`; the expected literal text includes both tags. Require the complete harness wrapper before converting it, while retaining the measured harness shapes.

**CX1-4 — Minor — [goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/small-defects-1131/scripts/goal-tree.py:6809) — Claim E.** The page now exposes the absolute main-checkout path in its HTML source. It is hidden in normal rendering, but visible in View Source, saved or shared HTML, and the server’s response body. A scratch call through the server’s `served_page` and `page_body` returned:

```text
['<!--goal-tree: built for /private/tmp/review1131.8jZKqK/race2/project-c-->']
```

That path can disclose a username or project name when a page is shared. Use an opaque project identifier in the page, with the path-to-identifier mapping kept locally.

## Held

- **A:** The scratch old/new table covered tagged and multiline arguments, colon and namespace names, an empty message, two commands, and a paste in each element. All three paste positions retained a notice in the new code. The hand-typed counterexample is CX1-3.
- **B:** The self-test’s sequential ownership and worktree cases passed. A moved checkout was identified as another project; the refusal provides a removal remedy. Concurrent builds and recomposition have the failures above.
- **F:** Injecting `RuntimeError('first build')` at the first time-limit build returned from the case group with only `explain wave 4 cut 2: the second run has what is left of the one time limit` failing. Narrowing the composer guard to `SyntaxError` failed its named case.
- **G:** The unmutated scratch suites reported `247/247` and `1219/1219`. All ten new mutations failed their named cases in targeted trials; all anchors in both manifests occurred exactly once.
- **H:** The flagged changes were read in context; the answers are below.

## Not checked

- **A:** The table does not establish the shape of every command the harness can actually emit.
- **B–C:** I did not paste both printed remedies across every odd path, symlink, subfolder, and moved-project combination.
- **D:** I did not run the complete old/new matrix through `regen-pages.py`, `--out`, `--print`, the question tray, and every explain-wave target. CX1-2 demonstrates one relevant reader that loses the marker.
- **E:** The response-body trial used the server’s page-serving functions, not a live HTTP listener.
- **F–G:** The mutations were exercised in scratch through their named cases; I did not run the prohibited mutation sweep.
- **H:** The answers concern the flagged paths, not an independent audit of every repository gate.

The scratch directory was deleted and the worktree remained unchanged.

## Loosening answers
LOOSENING-CHECK 0d64286ecb18: not a loosening
LOOSENING-CHECK 0b4ac06911d5: not a loosening
LOOSENING-CHECK 62abfec5391e: not a loosening
LOOSENING-CHECK 0189b5001933: not a loosening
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
LOOSENING-CHECK 4b835e8c8f66: not a loosening
LOOSENING-CHECK 48387cfa9c25: not a loosening
LOOSENING-CHECK c6bb1a601ce8: not a loosening
LOOSENING-CHECK b104a1ab0c82: not a loosening
LOOSENING-CHECK b49c0478aa76: not a loosening
LOOSENING-CHECK ecb79877c548: not a loosening
LOOSENING-CHECK bd2c380cea17: not a loosening
LOOSENING-CHECK 2892ece2f5f8: not a loosening
LOOSENING-CHECK 12c47a19a0d1: not a loosening
LOOSENING-CHECK 58bf24e8d2ed: not a loosening
LOOSENING-CHECK d2957d97a5bb: not a loosening
LOOSENING-CHECK 696cc284fb9f: not a loosening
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
LOOSENING-CHECK 47f485dda1f2: not a loosening
LOOSENING-CHECK 9cca5742e1eb: not a loosening
LOOSENING-CHECK 16ecf4461e7a: not a loosening
LOOSENING-CHECK 0ff40191ae0c: not a loosening
LOOSENING-CHECK e08d974c27d1: not a loosening
VERDICT: NOT CONVERGED
