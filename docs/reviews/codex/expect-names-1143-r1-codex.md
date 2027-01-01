<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — Major — [script_texts](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/expect-names-1143/scripts/check-plan-code.py:2977) — claim A.** A valid case name assembled with `.join` is refused, blocking the anchor gate.

In a scratch copy, I changed the existing case at line 5238 from its literal to the equivalent:

```python
''.join(['...and one whose FIND text spells a m',
         'ember (`suite_stop.run`) is routed too'])
```

The existing manifest still expects the resulting whole name. Running the full check gave:

```text
$ python3 scripts/check-plan-code.py --anchors /tmp/cx1-review.mafBQv/tree
check-plan-code.json: mutation 'backlog #481: stop_routing drops its by-name test': no text of scripts/check-plan-code.py spells its case '...and one whose FIND text spells a member (`suite_stop.run`) is routed too', and no name built there fits it (backlog #1143). The nearest text is 'ember (`suite_stop.run`) is routed too'
anchors: 1 problem(s) over 127 manifests — REFUSED (backlog #790)
exit=1
```

The smallest fix is to recognize statically resolvable literal `.join` expressions; names whose construction cannot be resolved must remain NOT CHECKED rather than being refused.

**CX1-2 — Major — [known_length and expect_problems](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/expect-names-1143/scripts/check-plan-code.py:2991) — claims B and C.** A real expectation with its last word removed passes silently and is counted as checked, although no case has that whole name.

I changed only this scratch manifest expectation:

```text
refused by name, rc=2: --event pull_request
→ refused by name, rc=2: --event
```

The case is generated from the actual argument list `["--event", "pull_request"]`. The scratch anchor run produced no line naming the shortened expectation:

```text
$ python3 scripts/check-plan-code.py --anchors /tmp/cx1-review.mafBQv/tree
anchors: every mutation anchor resolves exactly once, no home path is hardcoded, and every manifest's count equals its pin — 127 manifests, 11864 entries read under /tmp/cx1-review.mafBQv/tree. Every case name fits its script, 81 of them NOT CHECKED whole
exit=0
```

The unchanged tree reported 82 NOT CHECKED. The shortened name therefore moved out of that count into the silently accepted names. In a separate trial cutting the last word from 300 real `check-plan-code.py` expectations, the helper reported:

```text
damage last word: 300 silent 3 not checked 17 refused 280
```

The smallest fix is to avoid treating unrelated script texts as proof of the runtime value of an open expression. If the value cannot be established for the case, list that name as NOT CHECKED.

## Held

- **A:** The unchanged tree passed `--anchors .`: 127 manifests, 11,864 entries, 82 NOT CHECKED. It does not hold for all valid names; see CX1-1.
- **B:** The 300-name last-word trial is reported above. It confirms both refusals and silent misses.
- **D:** On this Mac, one run of the new command took **18.33 s**, with **304,021,504 bytes** maximum resident set size. A scratch copy of the base took **9.33 s**, with **213,610,496 bytes**. A synthetic helper trial took 0.056 s, 0.246 s, and 1.088 s for 200, 400, and 800 built texts respectively; that demonstrates increasing cost but does not establish a practical worst-case limit.
- **E:** The two uses of `expect_names` replace the prior expression with the same expression in a helper. The three in-scope flagged lines do not loosen their prior paths.
- **F:** The unchanged tree’s anchor check passed under both Python 3.12.9 and Python 3.14.4 on this Mac. The scratch anchor trials ran in a folder initially without `.git`.

## Not checked

- **A:** I did not exhaust all repository naming forms, including cross-module constants, nested functions, newline and star cases, or names affected by `: got`.
- **B:** I did not run the requested 200-name trials for first-word removal, letter changes, and number changes.
- **C:** I did not independently recount every NOT CHECKED name or validate the final count for every failure path. CX1-2 shows one name wrongly excluded from it.
- **D:** I did not establish a maximum runtime or memory use for adversarial inputs. The timings are single runs, not medians.
- **E:** I did not exercise every pre-existing refusal, unreadable-file condition, and exit code.
- **F:** Linux, root, every new or rebound case, and every named mutation death remain unchecked. The scratch self-test could not complete because the scratch copy lacked `.github/workflows/ci.yml`; it exited 1 before completing the suite.
- **G:** I did not independently reproduce all docstring counts, pins, growth-row seconds, or backlog figures.
- **H:** The additional flagged IDs in the second list concern files unchanged by `e1109e38f..HEAD`; their master-to-base changes were outside the stated review subject and were not assessed here.

The scratch folder was deleted, and `git status --short` showed no worktree changes.

## Loosening answers
LOOSENING-CHECK 9fa50bc4c0f4: not a loosening
LOOSENING-CHECK 5a626b4f26a2: not a loosening
LOOSENING-CHECK d319fb1371c8: not a loosening
VERDICT: NOT CONVERGED
