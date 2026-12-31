<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX1-1 — MAJOR — [scripts/check-explain-waves.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t12/scripts/check-explain-waves.py:5867) — claim D.** The required `w4-conventions` gate accepts a fenced example that fails when pasted. I appended `false` after the valid `--add` command inside the bash fence. The gate extracts and runs the first matching command, so the appended command is never tested.

Command: `PYTHONDONTWRITEBYTECODE=1 python3 "$scratch/gate.py"`, using the modified page text and the gate’s real observation.

```text
w4-conventions with failing fenced example: (True, 'a line for each of 13 inputs, and both examples run')
paste rc: 1 output: 'ledger: added setup-note\n'
```

Smallest fix: run the entire fenced bash example in the scratch shell and require its exit code to be zero.

**CX1-2 — MAJOR — [scripts/goal-tree-conventions.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t12/scripts/goal-tree-conventions.md:47) — claims A and B.** The page says each answer has four text fields and that another shape produces a warning. An answer without `asked` is accepted and displayed without a warning.

Command: `PYTHONDONTWRITEBYTECODE=1 python3 "$scratch/extra.py"`, with `{"answers":[{"key":"welcome-screen","q":"Which?","a":"Yes"}]}`.

```text
answer missing asked: rc 0 warning False answer in page True
```

Smallest fix: describe `asked` as optional and distinguish the shapes the reader actually rejects.

**CX1-3 — MAJOR — [scripts/goal-tree-conventions.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w4-t12/scripts/goal-tree-conventions.md:24) — claims A and B.** The page says that without `.gitkeep` the asks folder is missing in every new clone. A different tracked file also preserves the folder.

Command: `PYTHONDONTWRITEBYTECODE=1 python3 "$scratch/extra.py"`, replacing `.gitkeep` with a tracked `docs/asks/README.md`, committing, and cloning the scratch project.

```text
git add -A : 0 '' ''
git commit -qm Keep asks with README : 0 '' ''
git clone -q … : 0 '' ''
cloned asks: ['README.md']
```

Smallest fix: recommend `.gitkeep` for an otherwise empty folder and state that any tracked file preserves it.

## Held

- **A.** I ran all 13 named states, each with and without an earlier complete build. R1–R2 returned 2 and built no page; R3–R6 and R12 returned 2, with no page on the first run and a rebuilt page after an earlier run; R7–R9 returned 0 and built a page; R10–R11 returned 1 and left the page untouched; R13 returned 0, warned, and built a page. The messages named the expected failures. The exceptions found are CX1-2 and CX1-3.
- **B.** The fenced ledger command, pasted in bash and zsh, returned 0 and appeared as declared in the ledger. `--done setup-note` returned 0 in both; the next printed tree omitted that ledger-only thread. Adding the fenced Markdown line to the threads file showed it under the goal. Pasting that Markdown line directly into either shell returned 127; it is a file line, not a shell command. The three suggested ignore patterns matched under `git check-ignore`. In an ordinary scratch clone, fetching after renaming the remote default branch and running `git remote set-head origin -a` succeeded, and the page built.
- **C.** Starting with the shipped wave-4 files, I copied the three templates, created and tracked the asks folder, initialized `main`, and configured a scratch origin and the wave-4 `gh` fixture. The plain build returned 0 and created the page.
- **D.** Both target names are in the CI command, `WAVE4_REQUIRED`, and the corresponding pin expectations. CX1-1 is a wrong page the gate accepts.
- **E.** The map diff adds the conventions page to the component and installed files, and changes the component’s expected count from 3 to 4. No other map entries changed.
- **F.** **Not a loosening in this commit:** the CI command and required-target list add two requirements; the existing required targets remain.

## Not checked

- **A.** The row trials recorded exit codes, messages, and whether page bytes changed or a page was created. They did not independently inspect every rebuilt page’s warning and contents.
- **B.** I did not test the `--done` exception where the same thread also exists in the threads file.
- **C.** The scratch world used the instrument’s `gh` fixture; I did not authenticate to a real GitHub repository.
- **D.** I demonstrated the failing-fence bypass. I did not separately mutate every other kind of wrong page.
- **E.** No further limitation.
- **F.** The answers below address the flagged paths against `master`; the broader branch is otherwise outside this commit review. The scratch folder was deleted.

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
