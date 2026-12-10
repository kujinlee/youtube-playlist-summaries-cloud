<!-- codex-review: model=gpt-6.1-terra -->

**X4-L1 — LOW. BLOCKER: no. Caused by this branch: yes.** [scripts/check-page-types.py:772](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/comp-suite-s4-gate/scripts/check-page-types.py:772)

The self-test does not check the new recovery advice. In the scratch clone, I changed `in a value write = as &#61;` to `in a value write = as WRONG;`; `--self-test` still reported **64/64 passed**. The test checks the exit status, file and line, and “treat this as NOT RUN,” but not the advice. This matters because an incorrect escape could strand an author or change page behavior even while CI remains green. Fix: assert the two remedies in the emitted message and exercise them through committed-page fixtures. The specific message and test gap cannot occur at `f80fc68e`: that commit has no `scripts/check-page-types.py`.

No ordinary marked-section false green was found in the inputs I ran. The scope sentence is an architectural decision rather than an input-dependent code claim. I did not independently reproduce the charset examples, the Python 3.12 quote-only alternative, or browser rendering; those docstring claims remain unverified in this review.

**Commands run**

- `git status --short`, the requested diffs, and reads of both review documents and the gate: confirmed the two text edits and a clean working tree. The gate does not exist at `f80fc68e`.
- `python3.14 scripts/check-page-types.py --self-test`: **64/64 passed** on Python 3.14.4.
- `python3.12 scripts/check-page-types.py --self-test`: **64/64 passed** on Python 3.12.9.
- In one scratch clone, committed typed-page fixtures and ran the whole gate on Python 3.14.4. `<section title="a==b">` and an unterminated tag exited **2**, printing the specified message. Replacing one `=` with `&#61;` exited **0**; adding `class="needs"` exited **1**. A script string containing `<section ... a==b ...>` exited **2**; replacing `<` with `\x3c` exited **0**, and adding an actual `<section class="agenda">` exited **1**. An ordinary `<section class="needs ">` also exited **1**. The first fixture run used an incorrect meta name; these are the corrected results.
- Called `literal_sections` on both Python versions with quoted `==`, script-string `==`, an unterminated tag, and `&#61;` with `class="needs"`: the first three raised `CannotRun`; the last preserved the `needs` class and decoded value `a==b`.
- Timed 500, 1,000, and 2,000 `<section` prefixes sharing one `>` on Python 3.14: approximately **0.324 s, 0.805 s, and 2.906 s**, consistent with the documented growth at these sizes.
- Mutated the recovery advice in the scratch copy and ran its Python 3.14 self-test: **64/64 passed**, as described in X4-L1.
- Removed the scratch clone and checked `git status --short`: clean.

VERDICT: CONVERGED
