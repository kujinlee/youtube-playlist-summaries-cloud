Reviewed head: 2f6c16352293ce02de294a62ccaa5550af6cd9c8

# Explain wave 3, Task 4 (cut M), round 4, Claude half: the tree joined with Task 3's final tree

One finding, a blocker. The join itself is sound; the defect came in with Task 4's own round 1 fold.

## Findings

### CL-1 (BLOCKER): the required target `w3-home-page-unchanged` reads NOT MET, so CI's wave 3 step must fail

**File and symbol:** `scripts/gen-features-page.py`, `render`, the first legend paragraph (line 1372); compared by
`scripts/check-explain-waves.py`, `w3_home_rule` with `W3_SET_ASIDE`; required in `.github/workflows/ci.yml` line 1046.

**The claim (E):** every target the CI step requires still reads MET.

**What is true:** this one does not. Run twice, same answer:

```
$ python3 scripts/check-explain-waves.py --wave 3 --run --require w3-home-page-unchanged --only w3-home-page-unchanged
NOT MET: w3-home-page-unchanged — the page differs from line 2416:
  was `  <p class="legend"><strong>Two of the six sources are keyword matches, and are lower bounds.</strong>`,
  is  `  <p class="legend"><strong>Two of the six sources are keyword matches: each can miss one, or attach one that`
0 met, 1 not met        (exit code 1)
```

- The target's own two pages, compared after `set_aside`, differ in that ONE paragraph and nowhere else.
- P7 (c) of the approved spec lists what may differ: the bar's date, commit and uncommitted mark; the `Built` time and
  the PR-subject count; the self-test sentence; the "Tree:" legend line. This paragraph is not among them. The plan
  (about line 579) says the same: no task changes this repository's features page beyond P7's exclusions.
- The words came in with `02e538686` (Task 4 round 1's fold of CX-3 and CL-5) and were edited again in rounds 2 and 3.
  `9a2dd8af8` already has them; the base `1a9dbced6`, `origin/master` and `bc7311933` have the old ones. So the join did
  not cause this. I did not run the target at `9a2dd8af8`; that it fails there too is inferred from the words.
- The instrument's self-test cannot see it: 358/358 pass. The round 1 to 3 rulings do not list this target as run.

**Fix, one of two:**
1. Put the base's paragraph back in `render`, and its pieces back in `WAVE3_HELD_WORDS`, and file the better wording as
   backlog. This keeps the approved spec. It undoes the wording part of r1 CX-3/CL-5, r2 CX-2 and r3 CX-2/CX-3.
2. Keep the new words and set this paragraph aside in `W3_SET_ASIDE`, with a case and a mutation. This changes P7 (c) of
   the approved spec and the plan's line, so it must be written there and said to the owner, not folded silently.

After either, run `w3-home-page-unchanged` and `w3-held-words`, each with `--only`.

## Held

**A. The conflicts lost and doubled nothing.** Compared as line multisets over every changed file, `9a2dd8af8` and
`bc7311933` against `51e273c85` (confirmed as their merge base). `sweep-growth.jsonl`: no difference; 440 lines, none
twice. The decision log: only this round's new bet row is added; 712 lines, none twice. In both, each parent's order
is kept. `check-explain-waves.py`: only the case count line (now 358) and the `expect_names` replacement differ.

**B. `expect_names` reads every form.** String, list, missing, empty string, empty list and null give
`['a','b','c']` from `a`, `[b, c]` and four entries that name nothing. The manifests hold 6,710 lists and 4,233
strings, no other form. Behaviour removed, in memory:

| Removed | Task 4's P7 case | Task 3's r4 CL-2 case |
|---|---|---|
| a list is read as one name | red | red |
| a string is read as its characters | red | red |
| an entry with no `expect` is not skipped | red (`TypeError`) | green: it holds no such entry |

The green cell is not a hole, since the other case covers it.

**C. The files both tasks touched are right.** By the merge base above, only `expected_mutations.py`, of the four named
here, changed on both sides; the other three equal the side that changed them.
- All 126 pins equal the length of their manifests. gen-features-page has 129, page_markup 173, check-explain-waves 274.
- `check-plan-code.py --anchors .` exits 0: 10,943 entries, each anchor found exactly once.
- Task 4's six cut M mutations (five of the generator, one of `page_markup`), applied by hand in a copy, each turn the
  suite red through the case they name. The unmutated copy passes 126/126.
- `check-sweep-growth.py` is OK against `origin/master` (1,646.8 s of 1,650), `bc7311933` (60.3 of 62) and `d579771eb`
  (1,175.3 of 1,178).

**D. Cut M holds in Task 3's build.** Run in fresh boxes, reading each page written:

| Build | Other pages there | Links on the page |
|---|---|---|
| root set, retried with the seed | goals | goals only |
| root set, no Ask tray | goals | goals only |
| root unset, no Ask tray | goal-tree | goal-tree only |
| root unset, retried with the seed | backlog-table | backlog-table only |
| relative root | goals | goals only |
| `--out` elsewhere, `--out` into the root, `--fragment-only` | none | all three, as designed |

Each limited build names the pages it did not link. No page was lost: a composer that exits 3, or is missing or broken,
gives exit code 1 and leaves the page already there unchanged.

**E. Seventeen of the eighteen required targets read MET**, each run alone with `--only`: w3-closure,
w3-closure-generator, w3-print-out, w3-checkers-here, w3-template-shipped, w3-root-settings, w3-page-under-project-root,
w3-out-flags, w3-no-tree-refusal, w3-tray-on-first-page, w3-no-runner-refresh, w3-own-words, w3-keeps-tray-page,
w3-links-present-only, w3-held-words, w3-mutations-grew, w3-suites-fresh (1,918 cases). CL-1 is the eighteenth.
In a copy where the unchanged code reads MET, these go NOT MET when the behaviour is removed:
- `w3-links-present-only`: links to every page; links limited under `--out` too; the word dropped with its link; the
  "not linked" line not printed; an empty link target.
- `w3-held-words`: a sentence added; a held sentence changed.
- `w3-mutations-grew`: cut M's entries taken from either manifest. For this one the suites' output was supplied, not run.

**F. No false comment or count found.** 358, 126, 340 and the pins match runs. The pin comments (124 to 126, 128, 129)
match the manifest. `ci.yml`'s "holds every target of wave 3" is true: 18 targets, 18 required. The comments were read
in the diffs, not in whole files.

Suites run: check-explain-waves 358/358, gen-features-page 126/126, page_markup 340/340. Also exit code 0: check-docs,
check-decision-scheme, check-ask-store, check-guard-coverage, check-review-rounds, check-fixture-variation,
check-producer-enumeration, check-ratchet-contract.

## Not checked

- **A:** nothing left out.
- **B:** a non-string, non-list `expect` (a number, say); no manifest holds one.
- **C:** the full mutation sweep (not allowed here). Of the mutations, only Task 4's six cut M ones were applied; the
  re-anchored `page_markup` one ("a non-numeric backlog key becomes a link") was only checked to anchor.
- **D:** two builds at the same moment with a page appearing between them; a real browser or the owner's server.
- **E:** `w3-home-page-unchanged` at `9a2dd8af8`; the whole CI step as one command (not allowed here).
- **F:** comments outside the diffs. `check-test-counts.py` could not run (no jest results here): treat it as NOT RUN.

VERDICT: NOT CONVERGED
