<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX-1 — MAJOR** — [scripts/mutations/check-plan-code.json](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/record-paths-1087/scripts/mutations/check-plan-code.json:5459), directory and TREE pin mutations. Claims D and H say the mutations make the changes their names state.

The rebound directory mutation is named as though reading the directory key as a file name makes its pin “never match” and “always stale.” It leaves the top-folder holder calculation intact. In a temporary copy, a target containing `ROOT / 'docs'` remained a holder, and the mutant’s live `docs/explainers/` pin still equaled the real 124-target pin. The named case detects the loss of a target quoting only `'explainers'`; it does not establish the named always-stale failure.

The new TREE mutation has the same discrepancy: it says the pin “holds nothing it should,” but a `docs` quoter remains a holder, and its real-tree pin also remains at 124. A later reader could rely on these mutations as evidence for failures they do not introduce.

**Fix:** rename the mutations to describe the narrower changes they actually make, or change their edits and named cases to exercise the stated failures. Preserve explicit coverage for directory-only quoters.

## Held

- **A:** Code inspection found that quoted `docs` and detected walks seed every key’s holders, including through import closures. I did not find an in-bound silent omission.
- **B:** On the live sources, all nine pins matched their computed holders: 124 each. The old backlog pin’s 66 targets are a subset. The selection code retains declared readers and adds new holders when stale.
- **C:** The revised fixture pin includes the reader and `docs` quoters; `_DXD` still declares a missing reader. The `backlog.mdx` fixture no longer accidentally quotes `docs`.
- **D:** The “any mention” and R2-CL-M1 probes changed the holder results in the named directions. The file-name mutation does **not** make the full failure its name states; see CX-1.
- **E:** The real-tree case explicitly checks both a stale log and selection of the new holder, accepting a full selection as including it. Its fresh baseline also makes a folder-only rule fail for file keys.
- **F:** The expected-count walk now follows links and applies the same `__pycache__` exclusion as `sampled_root`. Inspection found no cycle that can reach this later walk after `sampled_root` itself has survived.
- **G:** The corrected wording distinguishes text dependence from file-kind dependence and states the macOS bound.
- **H:** The remaining selection changes and the flagged paths were inspected; `check-explain-waves.py` is unchanged from the review base. The new TREE mutation’s name is inaccurate as described in CX-1.

## Not checked

- **A:** I did not exhaust all possible Python spellings or run a new target’s complete self-test.
- **B:** I did not enumerate every possible pull request diff and sample key.
- **C–E:** I ran focused holder probes, not the full self-test with each mutation applied.
- **F:** I did not run a linked-folder or cycle prototype.
- **G:** I did not reproduce the historical shard figures, 60-merge pricing, or the macOS reader audits.
- **H:** I did not run a mutation sweep or independently repeat every measurement in the full diff.

## Loosening answers
LOOSENING-CHECK 08b189886428: not a loosening
LOOSENING-CHECK 185a044528c4: not a loosening
LOOSENING-CHECK 315b11ea24c0: not a loosening
LOOSENING-CHECK f58123870c5f: not a loosening
LOOSENING-CHECK b0f5d92ebeeb: not a loosening
LOOSENING-CHECK 304fa38901ee: not a loosening
LOOSENING-CHECK 41554507c53e: not a loosening
LOOSENING-CHECK 0572680478a8: not a loosening
LOOSENING-CHECK 72a5a8bd08dc: not a loosening
LOOSENING-CHECK fda55157a069: not a loosening
LOOSENING-CHECK c37a9dc5ef4c: not a loosening
LOOSENING-CHECK 82ae5fee872c: not a loosening
LOOSENING-CHECK 140760ad7615: not a loosening
LOOSENING-CHECK 8c68f68a4799: not a loosening
LOOSENING-CHECK aed525a24598: not a loosening
LOOSENING-CHECK 47c5db3dad88: not a loosening
LOOSENING-CHECK d0e13cfce59c: not a loosening
LOOSENING-CHECK 6c1c3e063ae4: not a loosening
LOOSENING-CHECK 0080558c7e75: not a loosening
LOOSENING-CHECK 538ba4b696f9: not a loosening
LOOSENING-CHECK 93010aaad4bd: not a loosening
LOOSENING-CHECK 95690c6aa3c2: not a loosening
LOOSENING-CHECK 48705d6135d4: not a loosening
LOOSENING-CHECK d4d689fb8163: not a loosening
LOOSENING-CHECK 1ef15d876fa7: not a loosening
LOOSENING-CHECK 53ba64738ea5: not a loosening
LOOSENING-CHECK f0c89946aa74: not a loosening
LOOSENING-CHECK f4c06d219336: not a loosening
LOOSENING-CHECK 8bbb8461385c: not a loosening
LOOSENING-CHECK 0bfe361f1a83: not a loosening
LOOSENING-CHECK 8d4ef76948fe: not a loosening
LOOSENING-CHECK aa4a6b87d120: not a loosening
LOOSENING-CHECK 81e6f1c1c230: not a loosening
VERDICT: NOT CONVERGED
