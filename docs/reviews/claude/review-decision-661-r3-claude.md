Reviewed head: 6dd83b2796f30b330e06a9f5b59092fe6ead3547

# Round 3 — `review-decision-661` — Claude half

Subject: the round-2 fold `a677d543..6dd83b27` (becb24e9 fold, 6dd83b27 landing), read against
`docs/reviews/coordinator/review-decision-661-r2-coordinator.md` and `docs/reviews/codex/review-decision-661-r2-codex.md`,
plus a skim of `origin/master...HEAD`. Codex skipped by alternation. Reviewed at HEAD `6dd83b27`.

## Findings

### H1 (High) — a round whose name is unambiguously this subject's is silently DROPPED when its header names another subject; this can read as STOP over an open Blocking

- **Where:** `scripts/check-review-decision.py:832-835` (`rounds_for`: `if declared is not None: if declared != subject: continue`).
- **fix_induced: yes** (component `rounds_for`; introduced by the r2 XH2/XM1 fold, becb24e9).
- **Evidence (fixture, run against both the HEAD and the r1-fold `a677d543` copies of the script, outside the repo):**
  `a-r1-coordinator.md` and `a-r2-coordinator.md` are clean with `subject: a`. `a-r3-coordinator.md` has `subject: a-prev`
  (a header copied from another subject's template) and an open `Blocking` with `disposition: filed`.

  | version | `rounds_for("a")` | `decide(..., "code", tree_reviewed=True)` |
  |---|---|---|
  | r1 fold (a677d543) | `[1, 2, 3]` | `ROUND_OWED — r3's Blocking is still open` |
  | HEAD (6dd83b27) | `[1, 2]` | **`STOP — converged`** |

  The dropped file is not counted anywhere else either. For `a-prev`, the candidate pattern is `a-prev-r\d.*-coordinator.md`,
  which `a-r3-coordinator.md` does not match. So the round disappears from every subject and nothing refuses. Two more
  inputs reach the same drop:
  - a trailing YAML comment: `subject: a   # slice a`. `declared_subject` returns `a   # slice a`, which is `!= "a"`.
  - a file with no header, where a later quoted ```yaml block names another subject. `header_body` takes the FIRST yaml
    block anywhere in the text. At r1 this file gave `CANNOT_RUN` (the round sequence had a gap); at HEAD it is dropped.
- **Why this is a defect and not the design working:** XH2 was about ambiguous names. `a-r4-findings-r1` really can be
  read two ways, and only the header can say which. `a-r3-coordinator.md` cannot be read two ways: `ROUND_FILE` has exactly
  one split for it. When an unambiguous name and its header disagree, that is a conflict, and resolving it by dropping the
  round is the fail-open the module docstring forbids ("an empty round reads as … convergence").
- **Real tree today:** 0 instances. My enumeration found 0 parseable files whose name-subject differs from their declared
  subject, and 0 declared subjects containing whitespace or `#`. This finding is prospective, the same footing XH2 was
  graded High on.
- **Fix (hypothesis):** in `rounds_for`, when `ROUND_FILE.match(f.name)` gives `m["subject"] == subject` and `declared`
  is not None and `declared != subject`, RAISE (naming both values) instead of `continue`. Keep the `continue` only where
  the name's greedy parse is a different, longer subject (the XH2 shape). Optionally strip a ` #…` comment in
  `declared_subject`. Add a case for the r1/r2 clean, r3 mis-headed fixture above; it must answer CANNOT RUN, never STOP.
- **Thrashing note:** this is a fix-induced High in `rounds_for` in round 3, following r2's fix-induced XH2/XM1 in the same
  component. Under `dev-process.md` → *the arming condition is thrashing*, this arms Phase 6. The coordinator should check
  that against the rule's text; I am reporting the fact, not ruling on it.

### L1 (Low) — the unslashed `<branch>-<slice>` auto-read keeps the name-only ownership that XH1 removed for slash branches

- **Where:** `scripts/check-review-decision.py` `resolve_subject`, the `len(slices) == 1` branch (with no own rounds, read
  the one subject under `<branch>-`). `_resolve_slashed` reaches it too, through `has(dashed)`'s `startswith(dashed + "-")`.
- **fix_induced: no** (from the branch's first commit 117336ef, the #656 design).
- **Evidence:** r2 XH1's own premise was "a name alone cannot show which branch a review belonged to". A new branch `x`
  with no rounds, next to an unrelated branch `x-y` that has rounds, reads `x-y`'s rounds as a slice. `feat/x` does the
  same through the dashed prefix. A printed note says so (`main` prints it on stdout under the decision line). `STOP`
  still needs `tree_reviewed`, so the realistic wrong answer is `TREE` or `ROUND_OWED`, not a merge. Measured over the 344
  remote branches: exactly 1 resolves through this rule (`harness-ships-elsewhere` → `harness-ships-elsewhere-b`), and
  that one looks like a genuine slice. This is a prospective inconsistency to FILE, not fold.

## Answers to the brief

1. **Header ownership.**
   - Missing or malformed headers: a file whose header declares THIS subject but has no `round:`, or a non-integer one,
     goes through `parse_header`, which raises, so the answer is CANNOT RUN, as at r1. A file that declares ANOTHER subject
     is skipped before `parse_header`, so it cannot make an unrelated subject refuse. A file with no subject header whose
     name parses as another subject is skipped. One with an unparseable name refuses (case d).
   - Can prose fool `declared_subject`? Only through the first-yaml-block rule (H1, third input). Prose outside a yaml
     block is never read, because the regex runs on `header_body` only.
   - Silent drop: yes, H1.
2. **"Both forms" reads the dashed form.** Safe in practice: `feat-x` is a name only `feat/x`, or a literal `feat-x`
   branch, produces. The note is visible, because `main()` prints it on stdout under the decision line. The residual risk
   is the dashed prefix → one-slice path (L1).
3. **Pre-existing refusals: confirmed pre-existing.** I ran `rounds_for` over all 239 recorded subjects with three copies
   of the script: HEAD, the r1 fold (a677d543), and origin/master (its `REPO` pointed at this worktree).
   - HEAD vs r1 fold: **0 differences** (counts and errors), which confirms the fold's "unchanged from r1" claim.
   - HEAD vs master: 7 differences. Six are master-only refusals on `Major`/`Minor`/`Blocker` severities that #661
     intentionally maps. The seventh is `plan-586`: master counted 11 rounds, HEAD counts 3, because master's glob absorbed
     `plan-586-redesign`.
   - Every one of HEAD's 107 refusals, including `hse-slice-c` and `sweep-cost`, refuses identically on master.
4. **Hand-applied mutations** (applied in place, then reverted; `git diff` is empty):
   - `declared = None` → 178/181. It killed its named case XH2 (a), plus XH2 (a) "...is NOT the longer subject's round 1"
     and XM1 (c), which is expected, since the header read is shared.
   - `if declared is not None and ROUND_FILE.match(f.name):` → 180/181. It killed only its named case, XM1 (c).
   - All four new r2 cases build their own `tempfile` directories and never read the real tree, so no case passes for an
     ambient reason.
5. **The `recorded_subjects` residue is a real defect, but only prospective.** Take a subject whose ONLY files carry
   ambiguous names, e.g. only `a-r4-findings-r1-coordinator.md` with header `subject: a`:
   - `recorded_subjects` lists `a-r4-findings`, not `a`;
   - branch `a` resolves to the one slice `a-r4-findings`, with the note "read 'a-r4-findings'";
   - `rounds_for("a-r4-findings")` then skips the file, because its header says `a`.

   The user sees `ROUND_OWED — no round recorded` and a note naming the wrong subject, over a round that exists. This
   fails closed (no false STOP) and has 0 real instances (0 name/header disagreements). FILE it.

## Gates

| Gate | rc | Result |
|---|---:|---|
| `check-review-decision.py --self-test` | 0 | 181/181 |
| `check-merge-ready.py --self-test` | 0 | 464/464 |
| `check-selftest-counts.py --only check-review-decision.py` | 0 | pin verified |
| `check-selftest-counts.py --only check-merge-ready.py` | 0 | pin verified |
| `check-plan-code.py --self-test` | 0 | 508/508 |
| `check-fixture-variation.py` | 0 | OK |
| `check-ratchet-contract.py` | 0 | OK |
| `check-docs.py` | 0 | integrity OK |
| `gen-backlog-page.py --self-test` | 0 | 253/253 |
| `check-sweep-growth.py` | 0 | within the allowance |
| all-manifest anchor resolve (`anchor_problems`) | 0 | 7187 mutations, 0 problems |

**NOT RUN:**
- the full mutation sweep: the fold's 52/52 was not re-run, and only 2 of the 4 new mutations were hand-applied;
- `test:integration` and `test:e2e`, which are out of scope for a scripts-only change.

VERDICT: NOT CONVERGED
