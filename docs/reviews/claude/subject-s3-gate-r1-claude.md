Reviewed head: 03c8c567b9b868c1b991bdc88589cae125915a5e

# Review r1 of backlog #475 slice S3 (the gate): the Claude half (adversarial)

Subject: `git diff origin/master...HEAD` on branch `subject-s3-gate` (origin/master `7c93661e7`). Spec: plan
`docs/superpowers/plans/2026-12-12-explainer-subject-backlinks.md`, Tasks 5 and 6, with their FAILS IF and BOUND
lines.

Mandate: try to refute that the slice is correct. Result: I found no wrong verdict on any input I built, real or
fixture. All 11 manifested mutants die by the case each one names. The weak spot is the LINKED reader: two of its
clauses, and the reporting of a refused fragment subject, have no case that fails when they are removed (one
Medium, two Low). Two more Lows are docs that claim more than they show.

## What was run (all at head 03c8c567b, clean tree)

| Check | Result |
|---|---|
| `python3 scripts/check-page-types.py --self-test` | 78/78 |
| `python3 scripts/check-shipping-sets.py --self-test` | 241/241 (the pin 425 / `fef715c576a438b1` matches) |
| Task 5 Step 6 recipe: four generators `--out` into `mktemp -d`, then the gate `--base origin/master` and `--built "$T"` | rc 0 and rc 0 |
| `python3 scripts/check-fixture-variation.py scripts/check-page-types.py` | OK, 10 parameters |
| The 11 new manifest entries, applied by hand to a scratch clone, self-test each | 11/11 killed, each by its `expect` case |
| **End to end on real generators** (scratch clone): 3 committed topic pages (`backlog #475`, `node:ingest-a-playlist`, `node:cloud-publishing` — a nested node), pages built from that HEAD | rc 0 |
| The same, two of the pages moved out of `docs/explainers/` while building | rc 1: `node:cloud-publishing's card on /goals does not link …` and `backlog #475's card on /backlog-table does not link …` |
| Extra mutants (scratch clone), see findings | 4 survive |

`check-selftest-counts.py` was started and stopped past the 270 s call bound: NOT RUN by me.

## Findings

### R1-CL-M1: MEDIUM. LINKED's "inside an element of class `explained`" has no case that can fail
- **File:** `scripts/check-page-types.py`, `_drawn_links`: `inside = any(s[2] for s in stack)` and
  `stack.append((t.tag, card, page_markup.EXPLAINED_CLASS in classes))`.
- **Surviving mutants:** `inside = any(s[2] for s in stack)` → `inside = True`: 78/78 pass.
  `page_markup.EXPLAINED_CLASS in classes))` → `True))`: 78/78 pass.
- **Why it matters:** the docstring's LINKED rule says the link must sit inside an `explained` element. No case
  shows a page link that is NOT inside one. Every fixture card draws its links only through `explained_html`, and
  5.6's negative card has no link at all. If either clause were dropped, the gate would get looser in both
  directions. (a) A prose link to the page in row 7's card (for example in the Notes column) would count as the
  back-link even though the generator drew none. That is a false green on FAILS IF (b). (b) A prose page link
  anywhere on a home page, for example to a legacy page, would be judged and would fail as "a page whose subject
  is none". Today's built pages hold no `href="/….html"` outside `explained`, which I measured on both home pages.
  So this is latent, but nothing keeps it that way.
- **Failing input (for the missing case):** `run(on7, site=homes('<article id="i7"><p><a href="/' + NEW +
  '">x</a></p></article>'))` should report `backlog #7's card on /backlog-table does not link …`. Under either
  mutant it reports nothing.
- **Fix:** add a case (5.16) with that card, plus a second card where a page link sits outside any `explained`
  element and must not be judged. Then add two mutations, the two edits above, each expecting 5.16.

### R1-CL-L1: LOW. A fragment's refused subject is reported, but no case shows it
- **File:** `scripts/check-page-types.py`, `subject_problems`: `except ValueError as exc: out.append(f"{frag}:
  {exc}")`.
- **Surviving mutant:** drop the `out.append` and keep the `continue`: 78/78 pass. Under it, a page declaring
  `backlog #7` whose tracked fragment says `goal:x`, or holds two subjects, is silently green. The comparison never
  runs and nothing is reported.
- **Failing input:** `run({X + NEW: page("topic", subj="backlog #7"), FRAG: SUBJ("goal:x")})` should be ONE failure
  naming the fragment and `node:<slug>`.
- **Fix:** add that input to 5.5, plus a mutation that removes the `out.append`.

### R1-CL-L2: LOW. `_card_subject`'s round-trip test and the void-element branch are unwitnessed
- **File:** `scripts/check-page-types.py`, `_card_subject` (`_card_id((kind, key)) == ident`) and `_drawn_links`
  (`t.tag not in page_markup.VOID`).
- **Surviving mutants:** `return (kind, key) if key else None` gives 78/78. Pushing every start tag, void ones
  included, gives 78/78.
- **Observation:** the built `/goals` holds 6 `goal-*` ids that are no node (`dev-speed-first`,
  `token-usage-first`, `guard-harness-audit`, `harness-speed`, `dashboard-decisions`, `compaction-guards`, measured
  on the recipe's output). They pass the round trip, because `SLUG` matches, so they are read as node cards. A
  topic page linked inside one would be reported as on "node:dev-speed-first's card", a node that does not exist.
  The verdict is still a FAIL, but the message is wrong. The round trip only refuses malformed ids such as
  `i07` or `goal-` with no slug, and no case feeds one.
- **Fix:** either add one case with an `id="i07"` card and a `<br>` inside a card before its link, or delete the
  round-trip clause as defensive dead weight and say so. Optionally restrict node cards to the slugs
  `subject_keys` read.

### R1-CL-L3: LOW. "Checked locally on pages built from HEAD" is checked over ZERO pages today
- **Files:** `docs/backlog.md` row 475, *BOUND (S3 Task 5)*; `docs/process-checklists.md`, the check-page-types full
  row; plan case 5.14.
- **Evidence:** HEAD tracks 0 typed topic pages. Every `page-type` under `docs/explainers/` is one of 14
  `walkthrough` pages, and no file declares `subject`. So Step 6's rc 0 on the real repository is vacuous for
  SUBJECT and LINKED: no population. 5.11 drives `build()` with `SAMPLE`, not the generators' `main`, so the real
  `main` → `subject_pages(EXPLAINERS)` → built file → gate path was proven by no artifact of this slice. (It does
  work: see my end-to-end rows above.)
- **Fix:** state the population in the BOUND, for example: "at close, HEAD tracks no topic page, so the real-page
  run is green over zero pages; the first real check is the first topic page's PR". The lagging observation already
  named (a merged page whose card shows no link) then covers it.

### R1-CL-L4: LOW. Two output texts were not updated for the new rules
- **File:** `scripts/check-page-types.py`, `main`.
- (a) The comment `skipped = []  # ONE line, the last, whichever flags are absent` is no longer true. With `--built`,
  no `--base` and an untracked link, the `--built: N back-link(s)…` line prints AFTER the NOT CHECKED line. No
  caller parses the last line (grep over scripts, `.github`, hooks), so this is the comment only.
- (b) The summary line still reads `problem(s) in HEAD's pages, the registry, the sections and the open-row
  numbers`. It does not mention subjects or links back.
- **Fix:** reword the comment so the NOT CHECKED line is the last but one when a `said` line follows. Add "the
  subjects" (and "the links back" with `--built`) to the summary.

### Observation, no finding: a topic page in a subdirectory
CI (no `--built`) accepts a typed topic page at `docs/explainers/sub/x.html` with a row subject. With `--built` it
fails forever, because `key_link` builds no path link and `subject_pages` reads only the top level. The BOUNDS
paragraph says this, so the docs do not overclaim. If wanted, refusing it in `subject_problems`, which is pure and
runs in CI, would move the failure to where it is cheap.

## Checked and found correct
- `snapshot` is untouched, `fragment_texts` is called once on HEAD, and 5.15's mutant (fragments merged into
  pages) is killed by 43 cases.
- `fragment_texts` refuses non-UTF-8 as CannotRun. A non-blob mode is skipped. That is fail-closed for the page,
  whose fragment is then "not asked", the documented behaviour. The `startswith("100")` clause has no case (mutant
  survives), but a symlink fragment read as a blob would give a mismatch FAIL, not a pass.
- `subject_keys`: a missing or empty backlog, and a missing, malformed or empty tree, are each CannotRun (5.13). Any
  other raise is caught in `main` as CANNOT RUN, exit 2.
- A link on the wrong card, a nested node card (innermost wins: the outermost-card mutant is killed by 5.7), and
  `PR #N` and `concept` pages linked back each fail as specified.
- The pin: 423 → 425, the two gained edges are `check-page-types` → `gen-backlog-page` and → `gen-goals-page`
  (`_sibling` in `subject_keys`), and the self-test pins the hash.
- Docs: backlog #475's Touches cell drops `explainer-serve.py` and adds `brief-compose.py`. Spec §3 says built.
  `dev-process.md` and `process-checklists.md` match the code, apart from L3's population.

VERDICT: NOT CONVERGED
