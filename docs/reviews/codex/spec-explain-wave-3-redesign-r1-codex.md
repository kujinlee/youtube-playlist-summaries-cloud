<!-- codex-review: model=gpt-6.1-terra -->

The review found contradictions in the done items and owner outcomes, plus present-behaviour claims whose cited facts do not establish them. **The suite was only partially run, so this review did NOT run in full.**

I ran 37 of the 49 runnable fact rows; all 37 reproduced in the material output checked. I read F50 in the named code. I did not run F6, F18, F24, F31–F38 or F48: they invoke self-tests I did not establish as safe under the requested execution restrictions, or contain a real `rm` command. F25 and F26 were run after recreating the state that F24 would have left, using scratch-only setup.

The checkout is at `83b9bafe7`; the relevant scripts, component map, shipping sets, CI file and hooks have no diff from the spec’s `1a0e793c5`.

### CX-1 — MAJOR — (c) Something else

**File and symbol:** [wave-3 design, done item 7(f) and Q2-A](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/spec-explain-wave-3/docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-design.md:143).

**Input:** A new project has neither goal-tree file, but a feature node has a `done:` line.

**What happens:** Q2-A says a project with neither file gets exit 0 and a “no goal tree” summary. Item 7(f) requires exit 2 naming `docs/goal-threads.md` for that same situation.

**What should happen:** The owner table must include the exception required by the done item, so the recommended outcome and acceptance test can both be followed.

**Evidence:** I ran F22, which gives exit 2 for the `done:` case, and compared item 7(f) with Q2-A. This is a contradiction in the proposed outcomes, independent of whether the current behaviour changes.

### CX-2 — MAJOR — (a) Present-behaviour claim unsupported by its cited row

**File and symbol:** [wave-3 design, Q2 “a new project that keeps both files”](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/spec-explain-wave-3/docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-design.md:457).

**Input:** Both goal-tree files exist, but the answers file names an absent node, or is invalid JSON.

**What happens:** The table states exit 0 under all three options and cites F25. F25 covers one valid pair of files; F27 exits 1 for the unknown node and F28 exits 2 for invalid JSON.

**What should happen:** The cell should constrain the successful case and state the other outcomes needed to make the choice accurate.

**Evidence:** I ran F25, F27 and F28 in the scratch world. Item 7(e), (h) and (i) also requires refusals or failures for these inputs.

### CX-3 — MAJOR — (a) Present-behaviour claims with insufficient citations

**File and symbols:** [wave-3 design, “One concern, one mechanism” and Q3](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/spec-explain-wave-3/docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-design.md:392).

**Inputs and results:**

- “No caller tells it which pages exist” cites F13. F13 prints links from one generated page; it does not inspect every caller or establish their arguments.
- “One retry with the seed page” cites F46 and F11. F46 locates definitions and F11 observes a successful first build with a tray; neither shows how many attempts occurred.
- Q3 says `regen-pages.py` marks a page “for any exit but 0” and that the page reader sees a banner, citing F39. F39 invokes `mark_pages` with exit codes 1 and 0 and lists marker files; it neither tests other nonzero codes nor observes a served banner.
- Item 10 says six suites’ **case-count condition** holds, citing F6 and F48. Those rows report exits or a current tally; they do not compare each tally with the merge base.

**What should happen:** Each claim needs a fact row that demonstrates its full scope, or must be narrowed to the observation the cited row actually makes.

**Evidence:** I ran F11, F13, F39 and F46 and inspected the cited text. F6 and F48 were not run for the safety reason above; their printed commands themselves do not perform a merge-base tally comparison.

### CX-4 — MINOR — (c) Something else

**File and symbol:** [wave-3 design, Q4-A and done item 5](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/spec-explain-wave-3/docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-design.md:499).

**Input:** `goals.html` and `goal-tree.html` exist but do not contain the node IDs in the generated links.

**What happens:** Q4-A promises that every link leads to its page when all three pages are present. Item 5 explicitly does not check that goal-page fragment IDs exist, and uses stand-ins. A server can return 200 while the link fails to reach the intended node.

**What should happen:** The owner outcome should state the same bound as item 5, or the promised result must be made observable by the acceptance item.

**Evidence:** I compared Q4-A with item 5(c)–(d) and its explicit stand-in bound. No live server was contacted.

## Held

- F2’s repository closure check reported `0 gaps` for wave 2’s eleven components plus the three proposed components. F3 reported no other components outside wave 2. The closure tool also reported unresolved reads as **listed, not checked**, so this establishes the result of that check, not closure beyond its stated limits.
- The stated totals add up: 17.5 hours recommended; 12.5 without L and N; 16.0 without L; and 15.0 without M.
- F50’s claim is supported by the `suites_fresh_rule` docstring and implementation: it accepts exit 0 or 4, and checks that exit 4 names its NOT RUN cases.
- No material output mismatch was found among the 37 fact rows run. F25 and F26 reproduced after their required preceding world state was reconstructed.

## Not checked

- The 12 fact rows listed above were not run. Consequently, their outputs and dependent claims remain unverified in this review.
- I did not complete an exhaustive sentence-by-sentence citation audit, prove every done item independently falsifiable, or finish tracing every affected caller and manifest. The findings above are not a claim that those remaining checks pass.
- No live server, browser driver, network operation, mutation run or acceptance suite was run. Section 9 was not reviewed.

VERDICT: NOT CONVERGED
