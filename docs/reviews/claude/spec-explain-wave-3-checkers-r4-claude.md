Reviewed head: b90666b8e1b2955190062dcb71a67c07a84ebfc9

# Round 4, Claude half: explain wave 3, the checkers spec

Subject: `docs/superpowers/specs/2026-12-24-explain-plugin-wave-3-checkers-design.md`.

**Facts rows: 42 of 42 run, 42 reproduced, 0 not runnable.** Each row was run in §3's own worlds, built by the page
spec's `mkworld.py` and tree, with a scratch `HOME`. The comparison set aside white space, the checkout and world
paths, and the order of stdout against stderr; for a row with `[…]` it checked that the pasted lines are present.

## Findings

### CL-1 — C2's heading promises more than its list holds
- **Severity:** MINOR. **FIX-INDUCED:** yes (the heading and F86 are this fold's text). **Kind:** (c).
- **Place:** §1, C2, "each place the checker reports from still reports", and "ten functions and has six refusals".
- **Input 1:** the world, both goal-tree files, the `⟦kind: …⟧` marks removed from `docs/backlog.md`.
  **Happens:** exit 0, the `feature map:` line, and five lines such as
  `⚠ row 1 declares no kind — add ⟦kind: story|task|defect⟧ at the end of its Item cell`. This is a report; it is
  not a fault or a refusal, and none of the 44 situations looks for it. A build that lost these warnings with neither
  file there would pass C2.
- **Input 2:** the world, one byte `\377` added to `docs/features.md`. **Happens:** a `UnicodeDecodeError` traceback,
  exit 1, with neither file and with both. It is one more way the checker ends that the list does not mention.
- **Should:** the heading says "each fault and each refusal", or one pair of situations is added for the warning.
  The traceback needs no situation: it is the same with and without the goal-tree files, so cut L does not touch it.
- **Why MINOR:** the counts of ten and six are true as F86 states them, and the warning is printed by one of the ten
  functions, which situations 29 and 30 already run. The plan can settle it without the owner.

### CL-2 — nothing says who makes the shipped template tree sound under `check-features`
- **Severity:** MINOR. **FIX-INDUCED:** no. **Kind:** (c).
- **Place:** §1, C1 (a) and C2 situations 1, 10 and 19; the page spec's `scripts/features-template.md`.
- **Input:** a template tree whose prose has a word the checker refuses. Tried on the stand-in tree with
  `for: Welcomes` changed to `for: Still welcomes`, both goal-tree files present.
- **Happens:** `✗ features.md:7: alpha-node prose contains the status token 'Still'`, exit 1. The page spec ships
  that template and none of its items runs `check-features` on it, so it can merge with such a template. C1 (a) would
  then stay red after cuts L and N, and neither cut names the template file.
- **Should:** the page plan runs `check-features` with both goal-tree files on its template before it merges, or this
  spec says that a template fault found by C1 is corrected in the template.
- **Why MINOR:** it cannot pass unseen, since C1 catches it, and the plan can settle it with no owner decision.

### CL-3 — one sentence about today has no facts row
- **Severity:** MINOR. **FIX-INDUCED:** no. **Kind:** (c); the sentence is true.
- **Place:** §1, C4 (c): "It is not today's step that runs `check-features.py`".
- **Happens:** the sentence relies on CI having such a step. It has: `.github/workflows/ci.yml:659`. No row shows it;
  F70 shows only that CI has no step for wave 3.
- **Should:** cite a row that prints that line of `ci.yml`.

## Round 3's accepted findings
- **CX-1 (two nodes with one name had no situation): answered.** F86 lists the ten collectors and six refusals, and I
  matched the list against `main` in `scripts/check-features.py`. Each has a neither-file and a both-files situation,
  except the reports about the two files themselves, which the text excludes. The duplicate name is 31 and 32.
- **CX-2 (the failure rule contradicted the "must not hold" words): answered.** The rule now names three ways to fail,
  and the MUST NOT words stand apart in situations 10 and 19, the only two that have any.

## Held
- **Code unchanged since the rows were run:** `git diff --stat ab5a8ba71 HEAD -- scripts .claude .github
  docs/marketplace` prints nothing.
- **The Today column** of situations 1 to 44 agrees with the rows it cites, and the red list (1 to 6, 27, 29, 31, 33)
  is exactly the situations whose exit code today differs from column A's.
- **Q2 option A loosens only the neither-file case.** With one file missing the refusal stays (8, 9, 16, 18).
  A link that points nowhere at both paths is refused today like a missing file; the plan should choose its reading.
- **Callers of the exit code:** only `ci.yml:659` and `fetch_epic` in `scripts/check-explain-waves.py`, which stages
  both files. Other scripts load functions from the checker. No hook in `.claude/hooks` or `.githooks` runs it. C4 (c)
  covers what this repository would lose if both files were deleted.
- **The checker's own suite** has two cases that remove one goal-tree file at a time; both stay valid under option A.
- **C3 can compare names.** `check-features`: 132 names, all different, none with a line break. `gen-features-page`:
  no repeated name among its `ok` lines.
- **Hours add up:** 1.5 + 6.5 + 1.0 = 9.0; with the page's 14.5, 23.5; 18.5 + 5.0 = 23.5; the 2.5 h itemised as
  1.0 + 0.5 + 0.5 + 0.5. The page spec gives the same totals.
- **Fit between the two specs:** what this build waits for is what the page spec delivers. I found no item claimed by
  both and no order that cannot be followed.

## Not checked
- Whether the hours are right. They are argued; I checked only the sums.
- The mutation sweep (C3 (f)) and the instrument's own `--run`: the brief forbids both.
- C1 to C4 against a build: there is none yet.
- Repeated case names in `check-anchors`: my tracer did not match how that suite records a case.
- The page spec's own facts rows and items, beyond where the two specs meet: another reviewer has them.

VERDICT: CONVERGED
