Reviewed head: 4d74d373d7c95eb60a27e5cc775a871391678e79

# Round 5 — `status-s2a-ask` (backlog #471 slice S2a) — Claude half

Subject: the plain-B retreat (`cbacec197`, `2c83c1d2f`, `876ba716a`, `609f92341`, `d7e49b00f`, `6e9942194`,
`108ac6246`, `4d74d373d`) at head `4d74d373d`. Mandate: refute that the retreat is complete and correct. This round
is past the round cap, so it is a REPORT. Each finding says whether I judge it a BLOCKER.

VERDICT: NOT CONVERGED. One finding meets the BLOCKER bar (data loss through the tool's own instruction).

## Findings

### C5-1 — BLOCKER — the written recovery deletes every other change in the PR, and the gate then reads green

- **Where:** `scripts/backlog_status.py:783` (`RECOVERY_TEXT`), which is quoted by the gate's red sentence
  (`scripts/backlog_status.py:1080`), the `--apply --base` refusal (`:1384`), the ask's "How to answer" paragraph
  (`docs/asks/2026-12-17-backlog-status-facet.md:141`), the walkthrough page, and `.agents/skills/needs-you/SKILL.md:64`.
- **What it says:** "restore `docs/backlog.md` and the record from the base, run `--apply` again". Followed as
  written, that is `git checkout <base> -- docs/backlog.md scripts/backlog-status-migration.json`, then
  `--apply --ask <the corrected ask>`. It restores the WHOLE file and the WHOLE record. That wipes:
  1. every other ask's apply in the same PR. Those rows go back to `pending` with their base pins, so the gate has
     nothing to object to;
  2. every unrelated edit to `docs/backlog.md` in the PR, such as a row filed or a status tick, which the process
     puts in the same PR as the work;
  3. a hand edit made after the first apply to another row of the SAME ask. That is the R4-CX-H1 data loss, the
     defect that triggered the retreat, now done by the human following the gate's own instruction.
- **Reproduction** (synthetic fixtures, pure functions only:
  `/Users/kujinlee/.claude-tmp/claude-501/s/810838017353/scratchpad/s2a/r5/scen.py`, run with the worktree as argv[1]).
  - Base: rows 14 and 15 pending, ask A lists 14, ask B lists 15, row 16 is not pending.
  - In the PR: apply A (14 → done), apply B (15 → parked), and a hand edit of row 16 (`BUILT f` → `done BUILT f`).
  - The owner then appends `- backlog #14: open` to A. The gate goes red and quotes RECOVERY_TEXT.
  - Recovery as written: base text and base record restored, `apply(A)`. The output:
    ```
    S1 after recovery rows: {14: '... open BUILT d |', 15: '... BUILT e |', 16: '... BUILT f |'}
    S1 pending: {'15': '85d2aaeb3450'} decided: {'14': 'docs/asks/a.md'}
    S1 gate after recovery: []
    ```
    B's decision on row 15 is gone, and so is the hand edit on row 16. The gate is GREEN, so nothing reports the
    loss, and the PR can merge without it.
- **Why the existing evidence missed it:** see C5-2. The self-test `_gate_correction` (`:1518`) has one ask and no
  other edits. The property harness does not run the recovery that is written.
- **BLOCKER?** Yes, by the stated bar. It is data loss that the tool's own red sentence tells the user to cause,
  and the gate is green afterwards. The commits before the recovery still hold the lost state, but nothing points
  the user to them.
- **Proposed fix (text only; no new mechanism, so it stays inside plain B):** narrow the recovery to the corrected
  rows. For example: "for each row the gate names, restore that row's line from the base and move it from
  `decided` back to `pending` with its base pin in the record, then run `--apply --ask <ask>` again". Then add a
  self-test case with a second ask applied and an unrelated row edited, asserting that both survive.
  If the recovery must stay a whole-file restore, it has to say "re-run `--apply` for EVERY ask applied in this PR
  and redo every other edit to `docs/backlog.md`", and the gate would need a clause that detects a reverted
  decision. That second route is a mechanism, so per AR item 4 it goes to the owner.

### C5-2 — HIGH (not a BLOCKER: an instrument defect) — P9 checks a recovery other than the one written

- **Where:** `scripts/gen-status-ask-page.py:371` (the P9 definition) and `:477–492`.
- **What the harness does:** it restores ONLY the departed rows' base lines, keeps every other line of the current
  text, and keeps the CURRENT `asks` map (`r2["asks"] = copy.deepcopy(rec["asks"])`). Then it re-applies EVERY ask.
- **What RECOVERY_TEXT says:** restore the whole file and the whole record, including `asks`, and run `--apply`
  again. It does not say to re-apply every ask.
- **Effect:** the comment at `:371` and the r4 coordinator's "P9 now checks the written recovery itself … 0 classes"
  claim a property that no case witnesses. The harness's procedure is close to the narrow fix proposed in C5-1, so it
  passes. The text the user actually follows fails, as shown in C5-1 and C5-3. A green P9 over the wrong subject is
  how C5-1 survived the fold.
- **Proposed fix:** make P9 perform RECOVERY_TEXT literally: base text, base record, then apply the ask(s) the text
  names. Or change RECOVERY_TEXT to the procedure P9 performs. Either way the two must be the same, and ideally one
  function that both the harness and the self-test call.

### C5-3 — MEDIUM (not a BLOCKER: loud, no data loss) — the recovery cannot run when the ask was registered in the same PR

- **Where:** `scripts/backlog_status.py:934–937` (`apply` refuses an unregistered ask) together with
  `RECOVERY_TEXT:783`.
- **Background:** the gate allows asks registered in the head that the base does not hold (`pending_errors`
  `:1056–1059`, appended-only). So `--ask --write` followed by `--apply` on one branch is a legal history.
- **Reproduction** (the same script, scenario S2): the base record has no asks. In the PR, `register_ask(A)` and
  `apply(A)`, then a correction is appended. The gate goes red with RECOVERY_TEXT. Restoring the base record drops
  A's registration, and `apply` raises
  ``ValueError: `docs/asks/a.md` is not a registered ask``. From the CLI that is `CANNOT RUN … rc 2`.
- The user now has a red gate, a failed recovery, and no instruction. Re-registering with `--ask --write` would
  regenerate the ask file over its appended answers, and the ask store is only-grows.
- **Proposed fix:** the narrow recovery in C5-1 keeps `asks` untouched, so it fixes this too. Add a case for the
  ask registered and applied in one PR.

### C5-4 — LOW — RECOVERY_TEXT names neither the record's path nor which ref "the base" is

- **Where:** `scripts/backlog_status.py:783`.
- "the record" is `scripts/backlog-status-migration.json`, but the ask and the skill never name that path.
- "the base" used to be "<the PR's base>". Now it is unqualified. The coordinator's own five-visit simulation
  restored from `HEAD`, not from the PR's base, because its apply was uncommitted. A user who restores from
  `origin/master` after master has moved also pulls in master's newer backlog lines.
- **Proposed fix:** name the file, and say "the PR's merge base (`git merge-base HEAD origin/master`)". Since the
  string is one constant, this is a single edit.

## What I tried that did NOT refute the retreat

- **Deleted paths still referenced:** none found. I grepped `rederive`, `apply --base`, `--apply.*--base` and
  `base <the PR` over `scripts/`, `.agents/`, `.claude/skills`, `.claude/commands`, `docs/asks/`, `docs/explainers/`
  (the fragments included) and the plan.
  - The only `rederive` hits are `check-decision-scheme.py`'s unrelated `--rederive` flag and its manifest, and the
    2026-10-20 explainer that describes that flag.
  - The plan's `--base` mentions are `--migrate`, `--check` and `--verify`, not `--apply`.
  - The remaining hits in `scripts/backlog_status.py` are the refusal, its comment and its case.
- **Can `apply` write a non-pending row?** No. Only `state == "ready"` writes, and `ready` requires
  `key in record["pending"]`, the pin to match, and no later ask (`row_states:828–841`). I tried these inputs:
  - an answer line naming a row the ask does not list (→ `unlisted`);
  - a decided row with a later answer line;
  - a decided row hand-edited in every cell (the self-test `_later_wins` covers this; it passes);
  - a row number duplicated in the file. `row_lines:271` raises, so `at` and `lines` cannot disagree, and the CLI
    turns the raise into CANNOT RUN.
  - A deleted pending row only leaves `pending`; it is never added to `decided`.
- **Self-tests:** `backlog_status.py` 74/74 rc 0; `gen-status-ask-page.py` 28/28 rc 0; `check-explain-wave1.py`
  176/176 rc 0.
- **Mutations:**
  - The `876ba716a` and `609f92341` diffs bind no entry to deleted code. Every `expect` names a case that exists.
  - "plain B: --apply accepts --base" dies by output: the mutant reaches `apply_main`, which reads the REAL
    repository's record and raises "not a registered ask" for `docs/asks/a.md`, giving `CANNOT RUN`, not the
    REFUSED line. So the kill depends on the real repository NOT registering `docs/asks/a.md`. That is an ambient
    precondition, but the case would still go red if it changed (the output would differ). No finding.
  - `check-plan-code.py --mutate . --only scripts/gen-status-ask-page.py`: NOT RUN by the reviewer (a placeholder was left; the coordinator re-ran the slice on the fold — see the r5 coordinator doc)
- **`--apply --base` refusal:** it is checked before `--ask` is read, so `--apply --base X` with no `--ask` is also
  refused (rc 2). That is correct.

VERDICT: NOT CONVERGED
