<!-- codex-review: model=gpt-6.1-terra -->

## Findings

### CX-1 — MAJOR — C2’s acceptance checks can pass while a tree rule is disabled

**Place:** [Checkers spec, C2](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/spec-explain-wave-3/docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-checkers-design.md:57). **Kind:** (c), something else. **Fix-induced:** no.

**Input:** A project has neither goal-tree file and its feature tree contains two nodes named `alpha-node`. An implementation of option A runs the existing validations except that it omits duplicate-slug validation when both files are absent.

**What happens:** None of C2’s 26 situations supplies a duplicate slug, so its stated observations can pass even though this invalid tree is accepted. C1’s sound trees do not expose it either. The existing duplicate-slug self-test calls `slug_problems` directly, so retaining that test does not by itself establish that the no-goal-tree command path calls the rule.

**What should happen:** The done check should be able to fail when option A disables this existing tree validation in the no-goal-tree path, as C2’s “loosened nothing else” promise requires.

**Evidence:** In the scratch world, I appended a second `alpha-node` and supplied both goal-tree files. The current checker exited 1 and reported that the slug duplicates the node on line 7. I also inspected C2’s situations and the checker’s duplicate-slug self-test. I did not build the hypothetical defective implementation.

### CX-2 — MAJOR — C2’s failure rule contradicts its negative output requirement

**Place:** [Checkers spec, C2 introduction and situation 10](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/spec-explain-wave-3/docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-checkers-design.md:57). **Kind:** (c), something else. **Fix-induced:** no.

**Input:** Both goal-tree files exist, the tree is sound, and the checker exits 0 with the F25 output: a `feature map:` line that does **not** contain `no goal tree`.

**What happens:** Situation 10 explicitly requires that output, but C2’s failure rule says the item fails if the output “lacks the words column A gives.” The words `no goal tree` occur in column A, under a negative requirement. Applied literally, the rule marks the required output as a failure.

**What should happen:** C2’s failure rule needs to distinguish required words from words required to be absent, so the situation has one testable result.

**Evidence:** Ran F25; it exited 0 with the pasted `feature map:` line and no `no goal tree` words. Compared that output with C2’s failure rule and situation 10.

## Held

**Suite:** 39 of 39 subject fact rows ran at `9809e80ec`; **39 reproduced**. None was unrun. macOS resolved `/tmp` through `/private/tmp`; normalizing that path to the documented `<world>` placeholder made the path-bearing outputs match. I also ran the companion’s new F69, F82 and F85 as boundary checks; F82 and F85 matched, while F69 produced a different page checksum in my scratch world, with the before and after checksums equal and the remaining stated observations holding. F69 belongs to the companion, so I do not report it as a subject finding.

The seven accepted round-2 findings are answered in the fold: C4(c) tests both files removed; L and N name the required-case list and instrument repetition; L names the growth file; N requires printed case names; C3’s before line now has F83 and marks (d) NOT RUN; C4(d) is a person’s observation; and C4 fixes its baseline while preserving P7’s separate baseline.

For the remaining done-item observations, the stated falsifiers are observable from the items: C1 fails on the specified exit, line, or count; C2 on its specified situation outcomes, subject to CX-1 and CX-2; C3 on its listed names, counts, exits, file list or CI sweep; and C4 on its repository checks, file-removal guard, recorded acceptance run or required CI cases. C3(f) and C4(d) are explicitly observations outside the instrument.

The stated hour totals and option prices add up, including the approximately priced options. The specified staging puts the page build before the checker cases and cuts. I found no further boundary defect in that order.

## Not checked

- I searched repository references to the changed scripts and goal-tree files, but did not individually trace all 506 matching files. The review therefore does not establish that every indirect caller has been accounted for.
- I did not run a mutation sweep or `check-explain-waves.py --wave N --run`, as instructed. I did not prototype all 26 option-A situations.
- I did not run the companion’s full facts suite or review the companion as a separate subject.

VERDICT: NOT CONVERGED
