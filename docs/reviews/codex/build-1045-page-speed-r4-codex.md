<!-- codex-review: model=gpt-6.1-terra -->

### CX-1 — MINOR: an oversized size field aborts the history read

**File and symbol:** [scripts/gen-backlog-page.py](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-1045-page-speed/scripts/gen-backlog-page.py:1405), `_batch_blob`

**Exact input:** An answer naming the requested object, followed by ` blob `, 5,000 ASCII `9` digits, and a newline.

**What happens:** `int(head[2])` raises `ValueError` because the size exceeds Python’s integer-string conversion limit. The exception escapes instead of allowing `committed_versions` to fall back to `git show`.

**What should happen:** Treat an unrepresentable size as an invalid answer, stop reading the batch, and ask `git show` for that version and subsequent versions.

**Evidence:** Calling `_batch_blob` with an in-memory stream containing that header reproduced the `ValueError`. This is a malformed-git-output robustness defect; I did not show a normal Git producing the header.

## Held

- Both required suites ran with a temporary HOME: backlog **351/351** and page chrome **243/243**.
- Direct reader probes rejected an answer for another name, a prefix of the requested name, and bodies whose stated sizes were too large or too small. A matching `missing` answer allowed the next answer to be read, and a 64-hex-character object name was accepted.
- Four additional isolated reader mutants were compared with the shipped reader on targeted inputs. Three changed the observed result; changing the byte regex from `\d` to `[0-9]` stayed green on its probe.

## Not checked

- I did not build and compare the old and new pages, or independently verify cleanup for early termination, caller exceptions, absent Git, and killed Git.
- I did not exercise a repeated commit through `committed_versions`, nor complete the requested end-to-end sequence tests for every answer ordering.
- I did not run each added manifest mutation against its named suite case, or run my four mutants against the suite. The isolated mutant probes do not establish which mutants survive the suite.
- I did not verify every changed comment, docstring, backlog-row claim, or sweep-growth sentence.

VERDICT: NOT CONVERGED
