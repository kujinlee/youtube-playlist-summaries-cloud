Reviewed head: 49d6c842c8ccf5f4dc362555340406934f993569

# Review r1 (Claude half) — plan `2026-12-18-goal-tree-true-status.md` (backlog #996, backlog #1000)

Subject: `docs/superpowers/plans/2026-12-18-goal-tree-true-status.md` at 49d6c842c, worktree `plan-996-1000`.
Mandate: refute. Every code citation below was read at 49d6c842c. The plan's two fenced Python blocks were
extracted and run (they print the eight lines the plan shows), then re-run against the REAL shape of
`src["fates"]` (below). No ledger text is quoted.

## Findings

### R1-CL-1 — BLOCKER — the evaluator is a second copy of `_blocker`, and the reference copy reads every OPEN backlog row as `DONE?`

- **Where.** Plan:46-48 (Global Constraints, *One rule, one place*: names `REFS_RE`, `_pr_state`, `closed_rows`,
  `row_fates` and nothing else); Plan:140-169 (the reference `eval_done_when`); Plan:137-138 (`fates` shape marked
  NOT VERIFIED); Plan:200-201 (`all_rows` "does not exist").
- **The code.** `scripts/goal-tree.py:743` `_blocker(kind, n, src)` ALREADY maps one `PR #N` / `backlog #N` ref
  to `done` / `open` / `abandoned` / `unread` from the sources the tree holds — via `_pr_state`, `fates`,
  `closed_rows`, and `branch_rows` (backlog #970). It is the evaluator `after` (backlog #650) uses through
  `_declared_blockers` (`:660`). The plan's constraint list omits it, and Task 2 writes a parallel one.
- **The reference copy is wrong on the real data.** `row_fates` (`:2396`) returns a dict with EVERY Items row
  as a key, value `None` for a live row and a `(state, detail)` TUPLE for a fated one; `collect` stores it
  unchanged (`:2712`). The reference tests `n in src["fates"]` first, so run against that shape:

  ```text
  [['backlog', 12]] ('met', 'backlog #12 None')          # row 12 is OPEN
  [['backlog', 11]] ('met', "backlog #11 ('superseded', 'superseded → backlog #12')")
  [['backlog', 10]] ('met', 'backlog #10 None')
  ```

  An open row renders `DONE?` — the exact false all-clear the owner's rule forbids. The plan flagged the shape as
  NOT VERIFIED and told Step 1 to "adapt the two `fates` lines", but adapting two lines is not enough:
  - `src["all_rows"]` is redundant — `src["fates"].keys()` already IS every Items row; adding a second set from
    "the same parse" is a second copy of one fact.
  - A row filed on an open PR's branch (`branch_rows`, backlog #970 — the normal case for in-flight work that files
    its own row) is not in `fates`; the reference calls it `DW_DEAD` "is not a row of docs/backlog.md" and Task 3
    row 5 turns that into a `ledger_problems` line. `_blocker` already answers `open` for it.
- **Fix.** `eval_done_when` maps `_blocker`'s four states onto the five verdicts (`done`→met, `open`→open,
  `unread`→unread, `abandoned`→dead or met per P5), and drops `all_rows`. Add `_blocker` to the Global Constraint
  list. Add a Task 2 row: an OPEN backlog row (present in `fates` with `None`, not in `closed_rows`) → `DW_OPEN`,
  and a row only in `branch_rows` → `DW_OPEN`; and a manifest entry "fates-key membership read as met" → that row.
  (Task 2 row 5's "reverse" half would catch the first only if its fixture builder puts row 40 in `fates` as
  `None`; nothing in the plan says so.)

### R1-CL-2 — HIGH — an AGE inside snapshot text makes every build a "change"

- **Where.** Plan:129-131 (`done_q`: "the notes of met entries"); Plan:316-324 (every sentence carries
  `<age> ago`); Plan:311-314 (the seam is in `derive`); Plan:369 (the thread's in-flight clause is a site).
- **The code.** A thread's in-flight clause is TEXT in `detail`, built in `derive_thread` (`:1384-1388`:
  `detail += " · in flight: " + "; ".join(flying)`), and stored in the snapshot. `fingerprint` (`:1579`) compares
  everything but `at`/`head`; `append_if_changed` logs on any difference; `changes()` (`:1629-1630`) reports a line
  whenever `detail` differs.
- **Failure.** If the per-entry sentence (with `recorded 3 h ago` / `hand-written 3 h ago`) is put into
  `detail` or `done_q` at derive time, the fingerprint differs on every build where an age ticks over: a
  snapshot is logged on every Refresh and the timeline / "changed since T" answer fills with no-op change lines.
  The plan's interface gives thread-hung entries NO structured key for their verdict (only `done_q`, met only), so
  the in-flight clause can only be built as text at derive time — the churn path.
- **Fix.** Store `[verdict, evidence, at]` per entry structurally (on the thread too, not only `placed`/loose);
  compute the age only at RENDER time from the stored `at`. Add a Task 3 case: the same sources derived at two
  `now`s an hour apart give equal fingerprints.

### R1-CL-3 — HIGH — NEEDS YOU is built in `collect`, not `derive`; and owner-kind ≠ the NEEDS YOU predicate

- **Where.** P7 (Plan:87), Task 3 row 4 (Plan:334) and its manifest row (Plan:352); Plan:311 ("ONE seam in
  `derive`").
- **The code.** `needs_from_ledger` is called in `collect` (`:2668`), before any verdict exists, and its items are
  consolidated into `src["needs"]` (`:2682`); `derive` only copies them (`:1544`). And the ledger's NEEDS YOU
  predicate is `_SS.waits_on_owner` — the `WAITS-ON-OWNER:` prefix on `what` (`session-state.py:943`), NOT
  `kind` `owner-wait` / `owner-instruction`. A `kind="owner-wait"` entry without the marker is `is_parked`
  (`:1147`) and goes to the parked group, never NEEDS YOU.
- **Failure.** Task 3 row 4's trigger (`kind="owner-wait"`, met → "still in `needs`") builds a world in which the
  entry was never in `needs`; the case is red for a reason unrelated to the seam, or is "fixed" by making kind feed
  NEEDS YOU — a behaviour change nobody decided. The manifest row "`needs_from_ledger`'s input is filtered to
  un-met entries" names a call that runs in `collect`, outside the seam the plan says is the only one.
- **Fix.** State the predicate as `waits_on_owner`; say where the NEEDS YOU note is attached (a post-pass in
  `derive` over `src["needs"]` items of source `ledger`, keyed by id), and check that appending text does not
  change the item's `identity` used by `answered_waits` (`:2694`).

### R1-CL-4 — HIGH — the #996 acceptance replay is built to pass, and contradicts P1's own measurement

- **Where.** P1 (Plan:81): of the nine closed entries, "4 name refs in `thread` that all landed, 2 name refs only in
  prose, 3 name no checkable ref". Task 5 (Plan:402-411): ALL nine get checkable refs (one PR, PR+row, row,
  fated row, two PRs).
- **Failure.** Three of the nine, by the plan's own count, have no checkable finish line; written honestly they
  are `--done-when none` and must read NOT VERIFIED, not `DONE?`. The fixture assigns them refs anyway, so the
  replay case is green because the fixture author chose shapes that are met — an ambient pass. Backlog #996's
  *Fails if* ("replaying the nine entries … leaves any one shown as `⏳ in flight`") is then met only by
  re-interpreting "replay" (P1) AND re-shaping three entries the measurement says cannot be shaped.
- **Owner promise.** The owner asked whether Refresh gives "true current status from now on". Under P1, every
  entry now in the ledger (none has `done_when`) reads NOT VERIFIED on day one and nothing about it is checked
  until someone runs `--set-done-when`. The Bounds (Plan:562-564) say this, but no task does the re-declaration.
- **Fix.** Make the fixture mirror the measured split: 6 with refs (met), 3 declared `none` (NOT VERIFIED), and
  state in the acceptance and the PR body that #996's literal *Fails if* holds for 6 of 9 and the other 3 are
  honestly unverifiable. Add a COORDINATOR step after S1 merges: re-declare every live ledger entry with
  `--set-done-when` (refs or `none`), and record the count by sentence — so "from now on" is true on the day it
  ships, not only for entries written later. P1 stays ⚑ for the owner, with this said plainly.

### R1-CL-5 — MEDIUM — "a met entry stops counting as in flight" is only applied to one of five readers

- **Where.** Plan:22, 311-314, Task 3 row 9 (met loose entry stays in `inflight_loose`).
- **The code.** Ledger entries are read as "flying" at `derive_thread:1310` (`flying_here`, which beats a ✅
  Status cell), `:1372-1388` (the clause and `inflight`), `bucket` (`:1174`, via `inflight`), the landed-parked
  loop in `derive` (`:1538`), and `agenda_digest` (`:3584`, `:3622`: every `inflight_loose` item is a Now/Owed
  item), whence `owed_idle_lines` (`:4614`) prints OWED AND IDLE alarms.
- **Failure.** Only `:1384` is named. A met loose entry stays in `inflight_loose` (row 9), so the agenda still
  counts it as Owed and `--owed-idle` can alarm "no reason recorded" on a `DONE?` entry; a met entry on a leaf
  whose rows are ✅ still blocks the ✅ via `flying_here`.
- **Fix.** Enumerate every ledger-as-flying reader in Task 3 with a row each (at least `flying_here`, agenda Now,
  owed-idle).

### R1-CL-6 — MEDIUM — Task 4's six-site literal misses display sites, and its identity scan cannot see the thread clause

- **Where.** Plan:365-374, row 3 (Plan:383).
- **The code.** Ledger `what` text is also printed by `owed_idle_lines` (`:4633`, the `--owed-idle` session-start
  block) and by `changes()` (`:1655-1675`, "no longer in flight: …", the timeline and `/goal-tree/since`).
  The in-flight clause reaches renderers as `detail` text, not through any of the four keys row 3 scans.
- **Fix.** Add those sites (or state why each is exempt); make row 3 scan `detail` consumers too, or record that
  bound.

### R1-CL-7 — MEDIUM — a damaged `done_when` crashes the whole build

- **Where.** Plan:146 (`[(k, int(n)) for k, n in entry.get("done_when") or []]`).
- **The code.** The ledger is a hand-editable JSONL; `_parse` (`session-state.py:310`) accepts any dict with an
  id. `declared_prerequisites` (`:635-657`) treats a damaged `after` as an `unread` blocker, never a crash.
- **Failure.** `"done_when": "PR #7"` (iterates characters → unpack ValueError) or `[["PR","x"]]` raises inside
  `derive`; the build dies and the page shows nothing current — the worst "cannot get status" outcome, and not
  said per entry.
- **Fix.** Damaged value → `DW_UNREAD` with "done_when not read (<why>)". Add a Task 2 row and a manifest entry.

### R1-CL-8 — MEDIUM — Task 7's audit table names keys that are not `errors` keys and maps one wrongly; row 3 cannot be equal-as-sets

- **Where.** Plan:483-496, row 3 (Plan:505).
- **The code.** `collect` writes `errors["merged"]`, `["gh"]`, `["ledger"]`, `errors[key]` with `key="backlog"`
  (`:2601-2611`), `["documents"]` (`:2677`, from `needs_from_documents` — it feeds NEEDS YOU, `NEEDS_SOURCES`
  `:148`), `["asks"]`, `errors[ANSWERED_KEY]` (`"answered asks"`, `:151`), `["plans"]` (`:2727`, `:2745`).
  `fates_error`, `checkouts_error`, `branch_rows_error` are `src` keys, not `errors` keys.
- **Failure.** The table maps `documents` → "the plans block" (wrong: that is `plans`, absent from the table),
  omits `backlog`, `ANSWERED_KEY`, `plans`, `branch_rows_error`, and lists `fates_error`/`checkouts_error` as
  `errors` keys. A text scan of `collect` for `errors[...]` yields the symbols `key` and `ANSWERED_KEY`, not
  values; "equal as sets" against the literal is unsatisfiable as written.
- **Fix.** Rewrite the table from `collect` (two columns: `errors` keys, `src[*_error]` keys), and make row 3
  compare resolved key VALUES (e.g. drive `collect` with each read failing), not source text.

### R1-CL-9 — MEDIUM — the fingerprint constraint is false for every real tree

- **Where.** Plan:49-50; Task 3 row 8 (Plan:338); interface `"nv": true` (Plan:129-130).
- **Failure.** `nv: true` is set on EVERY ledger item with no `done_when` — i.e. every entry in today's ledger —
  so the first build after S1 changes the fingerprint of any tree holding a ledger entry. Row 8 ("no `dw`,
  `done_q` key at all; fingerprint equals") passes only if "today's fixture tree" holds no ledger entry, in which
  case it is vacuous; if it holds one, it contradicts row 6.
- **Fix.** Either drop the constraint's claim (one re-log on ship is fine, say so) or derive NV at render time
  from the absence of `dw` (no new key), and make row 8's fixture hold an undeclared entry.

### R1-CL-10 — LOW — P5 calls a withdrawn row "met" while a closed-unmerged PR is "dead"

- P5 (Plan:85) vs Task 2 row 7. `_blocker` (`:748-751`) treats both as `abandoned` ("needs a re-plan"). The plan
  splits one fact into two verdicts with no reason given. Decide one; if met-for-done-when is intended, say why a
  withdrawn row finishes work but a closed PR does not.

### R1-CL-11 — LOW — Task 2's FAILS IF fires on correct behaviour

- Plan:267: "a build with `gh` unread returns `met` for any entry". `_pr_state` (`:1199-1201`) answers `merged`
  from master's subjects BEFORE consulting `errors["gh"]`, and backlog refs never need `gh`; so `met` with `gh`
  unread is correct. Restate as "with the merged log AND `gh` unread, any PR ref reads met" (row 8's world).

### R1-CL-12 — LOW — Task 3's sever mutation goes red by crash, not by the named verdict

- Plan:354: "the call site passes an empty `src` (… answers `DW_UNREAD` for all)". `_pr_state({})` raises
  `KeyError` on `src["merged_by_pr"]` (`:1199`). The mutation dies by exception, not by the claimed path.
  Substitute what the evaluator returns today for an unread source (a `src` with `errors["merged"]` set).

### R1-CL-13 — LOW — the `--add` caller sweep misses living instruction docs

- Plan:255-256's grep (`docs/*.md`, no recursion) misses `CONTEXT.md` and `docs/memory/i-propose-goal-names-the-owner-picks.md`,
  both of which show a `session-state.py --add` invocation. After S1 they show a command that is refused.

### R1-CL-14 — LOW — old logged snapshots render without the marks

- The page and `/goal-tree/since` render LOGGED snapshots (`render_page(log, …)`, `changes`). A snapshot logged
  before S1/S2 carries `(declared)` and no `dw`/`nv`. Task 6's FAILS IF ("any rendered line of class `hand` lacks
  NOT VERIFIED") is then false for history views. State the bound, or have renderers treat an absent key as NV.

## Checked and not a finding

- `_pr_state` returns `cannot` for every unmerged PR when the fetch or the merged log failed (`:1201-1203`), and
  `notfound` past the list limit (`:1220`): the plan's mapping (unread, never dead) is right.
- A failed fetch sets `errors["merged"]` and leaves `merged_by_pr` `None` (`:2519-2523`), so an outage reads
  unread, never met — Review Focus 2 holds once R1-CL-1 is fixed.
- `parse_after` exists with the signature the plan calls (`session-state.py:437`); `ledger_set_after` (`:544`) is the
  shape `ledger_set_done_when` copies; `ledger_add`'s refusals run before the lock (`:524-528`), so Task 1 row 8 is
  satisfiable.
- `expected_mutations.py` pins both scripts (`goal-tree.py` 832, `session-state.py` 180) and the plan assigns the
  pins and `sweep-growth.jsonl` to the coordinator; `fixture_git` is already imported by `goal-tree.py` (`:8117`).

VERDICT: NOT CONVERGED
