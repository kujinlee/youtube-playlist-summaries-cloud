# Architecture review (Phase 6) — who owns a coordinator round file (`review-decision-661`, backlog #661 + backlog #656)

- **Subject:** branch `review-decision-661`. `scripts/check-review-decision.py` decides which subject a file
  `docs/reviews/coordinator/<subject>-rN[-suffix]-coordinator.md` belongs to, in order to read that subject's rounds.
- **Armed by:** THRASHING. Rounds 1, 2 and 3 each carried a High caused by the previous fold's own fix, all in one
  component: *which subject owns this round file*.
- **Read first:** `CONTEXT.md` (→ *Review identity*, *Canon*, *Recital*); `docs/adr/` (0001–0016, none governs review
  tooling; none re-litigated); rounds 1–3 under `docs/reviews/{claude,codex,coordinator}/review-decision-661-r*.md`;
  backlog rows 656, 661, 793, 804, 805; the sibling parsers named in *What it does not remove*.
- **Changed by this review:** `scripts/check-review-decision.py`, its mutation manifest,
  `docs/round-header-template.md`, this document.
- **Tagging:** **[M]** measured in this review, by running the thing; **[I]** inferred from reading.
- **Baseline:** c2317103 (the round-3 head). Its script is byte-identical to the round-2 fold's, 6dd83b27 [M].

## Conclusion

**A WRONG SHAPE, AND ONE FUNCTION REMOVES IT.** Three folds moved the same decision without ever giving it one home.
Each fold answered "name or header?" inside `rounds_for`'s loop, and each answer left a branch that ended in
`continue`. A `continue` there means *this file is somebody else's*, and nothing checked that somebody else took it.
So every fold produced a new way for a round to belong to nobody, which reads as fewer rounds and a false `STOP`.

The fix is not a fourth rule about which side wins. It is a total function: every round file gets an owner or a
refusal, and a refusal stops the read of every subject the file could have belonged to.

## Diagnosis — why three folds thrashed

| Round | Fix that went in | The skip it left | Next round's High |
|---|---|---|---|
| start | glob `<subject>-r*` | none: it over-collected | r1: `hse` read `hse-redesign-rN` |
| r1 fold (b0dbb422) | list the directory, greedy name parse | a name that parses for another subject is skipped | r2: `a-r4-findings-r1` filed under `a-r4-findings`, never `a` |
| r2 fold (becb24e9) | header's `subject:` decides, name is the fallback | header names another subject → `continue` | r3 H1: the round is nobody's |

Round-3 head, `git show c2317103:scripts/check-review-decision.py` [M]:

- line 832–835: `declared = declared_subject(text)` / `if declared is not None:` / (declared differs) / `continue`.
  A file named exactly `a-r3-coordinator.md` whose header says `subject: a-prev` is skipped when reading `a`; and
  it is skipped when reading `a-prev` too, because line 740 lists subjects from names only, so `a-prev` reads
  whatever files are named for it.
- line 735: `return m.group(1).strip("\"'") if m else None` keeps a trailing `# comment` in the value, so
  `subject: a   # slice a` declares the subject `a   # slice a`, which matches nobody.
- `header_body` takes the first yaml block, so in a header-less file a later quoted block is read as the header.

All three reproduced on that head with the same result, `rounds [1, 2]`, decision `STOP`, while round 3 carried an
open Blocking finding [M]. On the new code: refused naming `a-r3-coordinator.md`; `[1, 2, 3]` `ROUND_OWED`; refused.

The common cause is structural. Ownership was decided per reading subject (*is this file mine?*), so "not mine" was
a legitimate local answer with no global check. Three callers each held a piece: `rounds_for` (name and header),
`recorded_subjects` (name only, backlog #805) and the `<branch>-<slice>` read in `resolve_subject` (name only,
backlog #804).

## Design

`scripts/check-review-decision.py`, line numbers at this commit:

- `name_claims(name)` (741): every subject a name could mean, each non-empty prefix before a `-r<digit>`; `None` when
  the file is not a round file.
- `round_owner(name, text)` (766): the one place name and header are reconciled. Returns `(subject, round)`, `None`
  for a non-round file, or raises `RoundRefusal` for four cases: the header declares a subject the name cannot mean
  (785, `if declared not in claims:`); no header subject and a non-strict name (790); no header subject and a name
  with two readings (793); an unsuffixed name whose number differs from the header's `round:` (804).
- `round_index(files)` (810): partitions every round file into `owned` or `refused`. Nothing is dropped.
- `RoundRefusal.candidates` (732): the subjects the file could belong to. `rounds_for` raises only when the subject
  being read is a candidate (920, `mine = [r for r in refused if subject in r.candidates]`), which keeps the round-2
  rule that one bad file must not refuse every subject.
- `recorded_subjects(files)` (833): owners plus refusal candidates, so branch resolution cannot route around a
  refused file.

The header is trusted only inside the set the name allows. That is what makes the function total: a header can pick
between the name's readings, and can never move a file outside them.

## What it removes

- **Round-3 H1 and both variants.** A copied header is a refusal for the name's subject and for the header's. The
  comment variant is read correctly (`declared_subject`, 751). The quoted-block variant is a refusal.
- **Backlog #805.** `recorded_subjects` reads owners, so a file whose header names the shorter subject is recorded
  under it.
- **Backlog #804's failure.** The `<branch>-<slice>` read still selects by prefix (`resolve_subject`, line 856), but
  the list it selects from is owner-derived, and a file whose header names a subject outside its name is refused
  for every candidate. Such a file is neither counted for the branch nor dropped.
- **The skip itself.** `rounds_for` has no `continue`; it reads `owned.get(subject, [])`.

## What it does not remove

- **A prefix is not proof of a slice.** Branch `x` beside an unrelated subject `x-y` still auto-reads `x-y` with a
  printed note. That is the backlog #656 design, unchanged.
- **The first yaml block is the header.** A header-less file whose first quoted block names the SAME subject is
  taken as that subject's header. Headers sit up to 75 lines into real files [M], so no position rule separates them.
- **Sibling parsers read names only**, by design, from git tree paths: `scripts/check-merge-ready.py:1806`
  (`COORD_DOC`, no suffix), `scripts/check-stalled-work.py:168` (`COORD_RE`), `scripts/check-review-rounds.py:74`
  (`SHAPES`). They answer "does a file with this name exist", not "whose rounds are these". Backlog #793 is the
  precedent for giving such a family one owner; doing it here would need file contents at a tree, which those
  callers do not read. Not filed: no defect was measured in them.
- **A file with no `-rN`** is not a round file (one real case: `586-slice1-phase6-coordinator.md`).

## Measured over the real tree (2026-12-03, this worktree)

- `docs/reviews/coordinator`: 1073 files, 987 round files. 916 declare `subject:`, 71 do not.
- 985 names have one reading; 2 have two (`usage-hook-r4-findings-r1`, `-r2`), and both declare a subject.
- **Refusals: 0 of 987.** Declared subjects outside the name's readings: 0. Round-number disagreements on an
  unsuffixed name: 0 (the one disagreement, `dashboard-retire-spec-r4-phase6`, header 5, is suffixed and exempt).
- Subjects before and after: 239 and 239, the same set.
- `rounds_for` against the round-2 fold (6dd83b27) over all 239 subjects: 131 readable, 108 refused for their
  header's vocabulary, **0 differences** in round numbers or source files; 535 rounds read.

## Verification

- Self-test 196/196 (was 181). The H1 case and both variants were shown red on c2317103 by hand before the fix.
- Mutations: 61 in the manifest (was 52: 10 added, 1 retired with the directory loop it mutated, 5 rebound).
  61 of 61 killed, each by the case it names, run in a scratch copy with the pin set to 61 (the pin edit is the
  landing's).
- The independent case is a literal list of file shapes with the expected owner, refusal or not-a-round-file, not
  the code's regex.
