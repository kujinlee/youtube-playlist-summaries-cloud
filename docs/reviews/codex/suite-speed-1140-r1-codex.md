<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — Major — [scripts/goal-tree.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-speed-1140/scripts/goal-tree.py:7320) — Claim E.** The new composer case does not compare the in-process composer with a real child. It compares synthetic functions with fixed expected values. A divergence in the actual composer can therefore leave the case green.

In a scratch copy, I added this line at the start of `brief-compose.main`:

```python
if __name__ != "__main__": print("IN-PROCESS-ONLY")
```

Then I ran the new case and invoked the same scratch composer both ways:

```python
seen = []
g._self_test_composed_here(lambda name, got, want: seen.append(got == want))
own = g._sibling("brief-compose")
cmd = [sys.executable, str(composer_path), "--content", "x"]
opts = dict(capture_output=True, text=True, timeout=9)
a = g._composed_here(own, subprocess.run)(cmd, **opts)
b = subprocess.run(cmd, **opts)
print("new equivalence case:", seen[0])
print("in-process:", a.returncode, repr(a.stdout))
print("real child:", b.returncode, repr(b.stdout))
```

Command output:

```text
new equivalence case: True
in-process: 2 'IN-PROCESS-ONLY\n'
real child: 2 ''
```

The case does not compare the actual child’s exit code, stdout, stderr, or escaping exceptions with the in-process result. Its traceback assertion checks only the last stderr line. The smallest fix is to run a controlled composer fixture both as a child and through `_composed_here`, and compare their observed status and output, including exception cases.

## Held

- **A, B:** I planted one manifest mutation for each of the three requested goal-tree blocks and one session-state mutation, separately, in scratch copies of both revisions. Both revisions failed the named cases:

  | Plant | `ac0c460d5` | HEAD |
  |---|---|---|
  | `#996 T4`: remove page legend lines | rc 5, named row 5 failed | rc 5, same row failed |
  | `#392 r1`: answer snapshots out of time order | rc 5, named CX-H1 case failed | rc 5, same case failed |
  | `#1000 T8`: read a failed count as zero | rc 5, named row 3 failed | rc 5, same row failed |
  | `#507`: omit tracked thread refs | rc 1, named tracked-line case failed | rc 1, same case failed |

  The goal-tree command used `--self-test --suite-stop` with each manifest entry’s expected case names; session-state used `--self-test`. Both session runs reported `213/221 self-test cases passed`. These are samples, not a sweep of the manifests.

- **C:** In a clean scratch copy, running the changed blocks in the order `1000_t8`, `996_t4`, `392_r1` through the suite’s shared contexts produced:

  ```text
  1000_t8 cases 17 failed 0
  996_t4 cases 9 failed 0
  392_r1 cases 13 failed 0
  ```

- **F:** The subject diff changes only `goal-tree.py` and `session-state.py`; its executable edits are in self-test helpers and their calls. This is a diff inspection, not a proof of every possible call path.

## Not checked

- **A:** I did not plant defects for every affected case or independently exercise each cached git answer, parsed syntax tree, shared world, loaded module, and composer boundary.
- **B:** I did not run every mutation in the two manifests that expects these blocks.
- **C:** I did not run every changed block alone and in every alternative order, or prove that no shared state is left behind.
- **D:** I did not test on Linux or establish independence from the clock, load, checkout state, home directory, and all supported Python versions. During the concurrent baseline mutation runs, an unrelated pre-existing timing case failed under load.
- **E:** CX1-1 refutes the requested equivalence check; I did not separately plant every possible exit-code and escaping-exception divergence.
- **F:** I did not dynamically prove that every added seam is unreachable outside self-test.
- **G:** I did not complete an independent count, rename, and semantic-anchor audit of both manifests.
- **H:** The answers below carry forward the existing review in [small-defects-1131-r2-codex.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-speed-1140/docs/reviews/codex/small-defects-1131-r2-codex.md) for the previously flagged paths. I compared its revision with HEAD, but did not independently re-read every flagged path in context. The `_same_page` rewrite for `a78785b06da8` preserves the resolved-path refusal and also recognizes existing aliases.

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
LOOSENING-CHECK a78785b06da8: not a loosening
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
