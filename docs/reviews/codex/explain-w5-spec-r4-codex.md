<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

### CX4-1 — MAJOR — §3, worlds table and G3b

**Claim:** A correct card must show the shared pull request on both nodes, and must not hold a value of the other node.

**True instead:** Those conditions conflict. The worlds table requires a pull request touching both nodes’ documents; G3b requires it on both cards, then fails a card that “holds a value of the other node” ([spec, lines 94 and 123–127](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:123)). In the scratch build, one `shared work (#55)` commit touched four anchored documents across both nodes. The built fragment showed `PR #55 … on 4 documents` on both cards.

That is the overlap CL3-5 asked the fold to permit; the new parenthesis requires it, but the following prohibition still rejects it.

**Smallest fix:** Fail only for a value *not supported by that card’s own inputs*, explicitly allowing shared values, including the shared pull request and its global document count.

### CX4-2 — MAJOR — §3, page-root start states and G2

**Claim:** G2 is observed with each of the three page-root states, and from both the “no earlier goals page” and “marked earlier goals page” start states.

**True instead:** An absent page-root directory cannot already contain the marked earlier page. The table itself limits those two start states to a page root “that exists” ([spec, lines 97–99](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:97)); G2 nevertheless applies “both start states” to the bare world with *each* of the three roots ([lines 109–115](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:109)). A correct build cannot satisfy an observation whose required initial state cannot exist.

The same qualification is needed for G6 R13: its configured root is an absent directory, while G6 asks for every refusing row from both start states ([lines 168–172](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:168)).

**Smallest fix:** Test absent roots only with no earlier page in that root; test both prior-page states for roots that exist. For R13, specify separately any existing file outside the refused destination whose preservation is to be checked.

### CX4-3 — MAJOR — §1, worlds coverage, G3b and G8

**Claim:** The state words in §1 are the page’s own words, and every such word is on a card in the two used worlds.

**True instead:** The current page renders milestone states as CSS classes, not as the words in §1. The scratch fragment contained:

```html
<span class="rung done" title="work">M1</span>
<span class="rung next" title="work">M2</span>
<span class="rung deferred" title="work">M3</span>
<span class="rung todo" title="work">M4</span>
```

The visible content is `M1` through `M4`, with the milestone title in `title`; it does not say “done”, “next”, “deferred” or “to do”. I read the renderer in [gen-goals-page.py, lines 953–960](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/scripts/gen-goals-page.py:953). The pair state also renders `needs-you`, whereas §1 quotes “needs you”; the scratch second build printed `needs-you`.

This matters beyond wording: the coverage requirement at [spec line 94](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:94) is a G3b failure condition, while G8 does not generally permit changing this repository’s milestone rendering.

**Smallest fix:** Describe the existing representation accurately: test the four milestone states through their rendered classes and presentation, and use the actual `needs-you` spelling. If visible state words are intended as a new feature, instead make that change explicit and reconcile G8.

### CX4-4 — MAJOR — §1 pull-request row, G3a and G3b

**Claim:** A pair shows **each commit** whose subject ends in `(#N)` ([spec line 49](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:49)).

**True instead:** I read [gen-goals-page.py, `prs_from_log` and `thread_prs`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/scripts/gen-goals-page.py:321). Both deduplicate by PR number. Two distinct matching commit subjects ending in the same `(#N)` do not produce two entries for the pair. The line is load-bearing: G3a requires examples of the column, G3b compares cards with it, and §5 says this wave changes the pull-request words only.

**Smallest fix:** Say that the page derives PR entries from matching subjects and deduplicates them by PR number; specify the selected entry where matching commits share a number. Keep the conventions page and its expected cards consistent with that rule.

### CX4-5 — MINOR — G2 card equality

**Claim:** The cards with the smallest data file “must equal those built with none” ([spec lines 113–115](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:113)).

**True instead:** There are three preceding builds with no data file: absent, empty and full page roots. G5 requires links to missing pages to be omitted ([lines 137–146](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:137)). Thus their cards need not be identical to a full-root card. The likely intended comparison is full root against full root, but the text does not say so.

**Smallest fix:** Name the no-data-file, full-root build as the equality baseline.

### CX4-6 — MINOR — G4 and G5 fixture descriptions

**Claim:** Each done item names its world, and used 1 with an empty page root is “goals page only.”

**True instead:** G4 says only “the page built in the world” and does not select bare or either used world ([spec lines 129–135](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:129)). The choice matters for checking paths to records that do and do not exist. Separately, the worlds table says used 1’s “empty” root contains its topic page, while G5 calls that state “goals page only” ([lines 97–98 and 141](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:97)).

**Smallest fix:** Name G4’s observation world or worlds, and describe G5’s first root as containing the used world’s topic page before the goals build.

## Held

- **A — Round 3’s eight findings.** I read each finding and the coordinator ruling against the folded spec. CL3-1’s three causes reproduced in the trials below; CL3-2’s full root includes the backlog page; CL3-3’s rule and used-world `depends` data cover backlog links; CL3-4’s `done:` and `was:` row was added, subject to CX4-3’s state-word mismatch; CL3-5’s shared PR was added but remains contradictory under CX4-1; CL3-6’s footer promise is covered by G4 for answer B; CL3-7’s sleep adjustment and rough estimate are present; CL3-8’s backlog **item** 1147 and T7 were updated. The item is at physical line 1118 at HEAD, while physical line 1147 is unrelated. Accordingly, A does not hold as a whole.

- **B — G2 through G8.** I read [§3, lines 87–190](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:87) and the G6 rows individually. G2 has CX4-2 and CX4-5; G3a/b have CX4-1, CX4-3 and CX4-4; G4 and G5 have CX4-6; G7’s used world supplies its roots and documents; G8’s full root includes all three other pages. For G6, R4, R5, R7, R10 and R11 need the used world’s data or documents. R1–R3 and R6, R8, R9, R12 and R13 can start from bare, with each row’s mutation applied; R13 still needs CX4-2’s absent-root start-state qualification. R12 can retain pages built before replacing the scratch repository’s history with an unborn one. B does not hold as a whole.

- **C — Compatibility.** I compared G2’s card equality with G5’s link rule, G7’s no-NOT-RUN requirement with used 1’s nonempty roots and documents, and G3b’s shared PR with its other-node prohibition. G7’s requirements can be met together. G2 needs the comparison clarified in CX4-5; G3b has the direct conflict in CX4-1; and the literal coverage requirement has CX4-3. C does not hold as a whole.

- **D — Wrong builds.** I read the failure clauses at [G2–G3b](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:109), [G5](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:137), and [G7](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/superpowers/specs/2027-01-01-explain-plugin-wave-5-design.md:174):
  - G2: do nothing and leave a stale page; “not written by this run” catches it.
  - G3b: render the same canned card for both nodes; comparison with independently held expected rows catches differences, subject to CX4-1.
  - G5: always emit all cross-page links; the empty-root missing-link clause catches it.
  - G7: skip both data-dependent cases whenever roots are present; used 1’s “no case may be NOT RUN” catches it.

- **E — Today’s suite.** In the scratch project I ran `python3 scripts/gen-goals-page.py --self-test` three times. With no data file it exited 1 with `FileNotFoundError`. With the smallest file it exited 1 with the two named data-case failures and `ValueError: shown (1) exceeds total (0)`. With two nodes having documents and roots of their own it exited 1, `117/118 self-test cases passed`, with `band: the ROOTS relation still renders` failing. These reproduce the three stated causes.

- **F — Owner-facing account.** I read §1, §6, both questions in §7, appendix T7, T10–T12, T17 and T24, and the hours in [wave-4 acceptance](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/explain-w5-spec/docs/marketplace/wave-4-acceptance.md:80). The five claimed exclusive lines and question 1’s recommendation agree in scope, subject to CX4-3. The hours agree on approximately 14 hours, approximately 12 without sleep, and omitted work; question 2’s one or two extra tasks agree with the stated rate. The pull-request description is subject to CX4-4.

## Not checked

- **F0 — Complete pair of qualifying worlds.** I attempted the requested construction and built pages for two successive scratch fixtures. Fixture A had two documented nodes, accepted and proposed records, shipped/current/parked pairs, all four milestone classes, a shared docs-only PR, backlog dependencies and an alpha topic page. Fixture B had obsolete/needs-you/no-status pairs, a plan without a spec, all four milestone classes, a shared code-touching PR and a beta topic page. Both builds exited 0. The cell inspection found the values reported in CX4-3 and the shared-PR result in CX4-1. These fixtures were **not** a complete qualifying pair: I did not make every row differ between them, and I did not establish all required single-node PR histories. More fundamentally, under the literal “every state word … is on a card” requirement, the current renderer cannot supply the milestone words; CX4-3 gives the observed output. I therefore cannot claim F0 held or that I completed its requested cell-by-cell comparison.

- **A–F beyond the evidence above.** I did not implement a wave-5 generator or instrument, run its future acceptance targets, or run this repository’s page-building suites. Those targets and the conventions page do not yet exist. I did not test a real `gh`, another operating system, older git, or a `main` branch. The scratch project was deleted; `git status --short` produced no output.

VERDICT: NOT CONVERGED
