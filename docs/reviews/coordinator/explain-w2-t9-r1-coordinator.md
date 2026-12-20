# Round 1 — `explain-w2-t9` — coordinator — NOT CONVERGED (both halves); folded

Subject: explain-plugin wave 2, Task 9, cut F′ (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`).
The three data readers now read `docs/backlog-page.json`: check-anchors (G3), gen-goals-page and check-group-claims.
Both halves reviewed head `621055d12`. Codex (`docs/reviews/codex/explain-w2-t9-r1-codex.md`) reported NOT
CONVERGED with 2 MEDIUM. Claude (`docs/reviews/claude/explain-w2-t9-r1-claude.md`) reported NOT CONVERGED with
1 MEDIUM and 3 LOW. Claude's L1 is the general case of Codex's M1: members that are not a list of row numbers.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w2-t9
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: wave2-data-readers, disposition: fixed}
  - {id: CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: wave2-data-readers, disposition: fixed}
  - {id: CL-M1, severity: Medium, aim: instrument, fix_induced: false, component: sweep-growth-ledger, disposition: fixed}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: wave2-data-readers, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: wave2-data-readers, disposition: fixed}
  - {id: CL-L3, severity: Low, aim: instrument, fix_induced: false, component: wave2-data-readers, disposition: fixed}
```

## Rulings

Every code fix was written test-first. Each case was seen red on the head's code, and its failure is quoted below.

| Ruling | Findings | What was done, and what was MEASURED |
|---|---|---|
| R1 | CX-M1 and CL-L1 (members of the wrong type) | **FIXED.** `load_groups` now checks the type of every group field. `title`, `falsifier` and `framing` must each be a string. `members` must be a list of ints, and a bool does not count as an int (`_row_numbers`). Anything else raises `DataUnreadable`. That is rc 2 CANNOT RUN, printed on one line naming the data file, the group and `members` (shown cut to 60 characters by `_shown`), with no traceback. **Red first:** members `null` raised `TypeError: 'NoneType' object is not iterable`. Members `21` raised `TypeError: 'int' object is not iterable`. Members `[21, "22"]`, `[21, true]` and the string `"21 22"` each gave `(1, False, True)`: judged as claims, no refusal. A non-string falsifier or framing gave `(0, False, True)`. **After:** each is `(2, True, False)`. Mutation *members' type check skipped* (`if False:`) is killed by the null-members case it names. |
| R2 | CX-M2 (a depends key that is not ASCII decimal) | **FIXED in both readers.** Each holds a local `ROW_KEY` (gen-goals-page) or `ROW_NUMBER` (check-anchors) of `[1-9][0-9]{0,5}`, checked with fullmatch. This restates the rule of `gen-backlog-page.py`'s `ROW_KEY`; the readers may not load the generator for content. In `re`, `[0-9]` matches ASCII digits only, so `isdigit` is gone from both readers. gen-goals-page refuses the key with rc 2, on one line naming the data file and the key, following behaviour 5's line rule. check-anchors refuses it as rc 2 CANNOT RUN. check-anchors had the same defect a second time: a depends ROOT of `"²"` was taken as a row number, and so skipped the slug check. That root is now judged as a slug. **Red first, gen-goals-page:** for `"²"`, `"٣"`, `" 3"`, `"+3"`, `"03"` the results were `RAISED ValueError: invalid literal for int() with base 10: '²'`, `(0, False)`, `(2, False)`, `(2, False)`, `(0, False)`. **Red first, check-anchors:** keys `²`, `٣`, `+3`, `03` each gave `(1, False)`. The root case gave audit finding counts `[0, 0, 0]` for roots `19`, `²`, `٣`. **After:** every key gives `(2, True)`. The root counts are `[0, 1, 1]`, and `"3"` is still accepted. Mutations *a depends key judged by isdigit* (one in each reader) and *a depends root judged by isdigit* (check-anchors) are each killed by the case they name. |
| R3 | CL-M1 (sweep-growth under-recorded) | **FIXED.** A NEW row, `explain-w2-t9-r1`, 1 s, was appended to `scripts/sweep-growth.jsonl`; row 308 was not edited. The prices are from `scripts/sweep-costs.json`. The first row recorded 30 s, but its four mutations cost 30.273 s: 30.0 + 0.140 + 0.092 + 0.041. This fold's four new mutations add 0.365 s: 0.041 + 0.140 + 2 × 0.092. Task 9 therefore costs 30.638 s, which is within 30 + 1. **Measured:** `check-sweep-growth.py --base explain-w2-t8` and `--base origin/master` both say OK after the commit (see the fold report). |
| R4 | CL-L2 (an indirect read of the generator's names) | **FIXED.** In all three readers, behaviour 9's scan now also matches a `getattr(…, "NAME")` read, and a `vars(…)[…]` / `vars(…).get(…)` / `__dict__[…]` read, of the quoted names `"ROOTS"`, `"DEPENDS"` or `"GROUPS"`. **Red first:** `getattr(_gbp, "GROUPS")` and `vars(_gen_rows())['GROUPS']` planted in check-group-claims gave `[False, False]`. `getattr(mod, "ROOTS")` and `vars(mod).get('DEPENDS')` planted in gen-goals-page gave `[False, False]`. **After:** both `[True, True]`. |
| R5 | CL-L3 (the "old location" mutations killed only by a path pin) | **FIXED.** Each reader's "old location" mutation now makes the reader take its CONTENT from the generator's literal; it no longer only moves the path constant. Each reader's suite gains a case that points the reader at a temp data file that differs from the literal. In check-group-claims, a group of `[23]` that the literal lacks gives `(1, True)`, and the control `[21, 22]` gives `(0, False)`. In gen-goals-page, the temp root `w2-temp-root` with row 987654 is loaded. In check-anchors, the roots key `w2-temp-only-root` is named as a G3 finding. **Measured:** each retargeted mutation is killed by its new case, attributed (see Mutations). |

## Codex's LOOSENING-CHECK lines

Codex answered ten flagged ids with "finding". Each one is: **not a loosening — moved to docs/backlog-page.json.**

| id | Codex's reading | Ruling and evidence |
|---|---|---|
| `b1c16995751e` | stale ROOTS keys in the literal no longer rejected | not a loosening — moved to docs/backlog-page.json |
| `3f5c61496a9a` | stale DEPENDS roots in the literal no longer rejected | not a loosening — moved to docs/backlog-page.json |
| `5ec2341bac7e`, `7bb7e27c1958`, `f783f70a8ef6`, `7048a7da2d98` | a missing generator no longer stops G3 | not a loosening — moved to docs/backlog-page.json |
| `9104ee29472e` | stale roots in the literal no longer rejected | not a loosening — moved to docs/backlog-page.json |
| `60e25a2f09e3`, `6ec0c5d7e752` | invalid groups only in the literal no longer rejected | not a loosening — moved to docs/backlog-page.json |
| `e057b7b96fff` | stale roots only in the literal no longer used for goals bands | not a loosening — moved to docs/backlog-page.json |

These refusals moved to the data file; Task 9's purpose is that the literal is no longer the source. The evidence
follows.

- **The stale-key refusals.** The guard `w2-g3-still-reads` is MET in this fold's `--wave 2 --run` and in the ci.yml
  W-5 command. It is in that command's `--require`. Its planted run (`g3_sites` in `check-explain-waves.py`) puts the
  stale ROOTS key and the stale DEPENDS root into `docs/backlog-page.json`, and G3 refuses both. It also puts decoys
  into the generator's literals, and G3 names neither decoy; a decoy that was named would make the guard NOT MET.
  The groups (`w2-group-claims-still-reads`) and the goals bands (`w2-goals-still-reads`) work the same way. Both are
  MET and both are in `--require`.
- **The missing-generator refusal.** It became a missing-data-file refusal. In check-anchors, behaviour 3 says: no
  data file is rc 2 CANNOT RUN naming it as missing. Behaviour 2 says: a data file without `depends` or `roots` is
  rc 2 CANNOT RUN naming the key. gen-goals-page and check-group-claims refuse a missing data file the same way.
  The target `w2-goals-refuses-missing` is MET and in `--require`.

The other twenty ids Codex answered "not a loosening", and they need no ruling.

## Kept generator uses: three, not two

1. gen-goals-page `publish_rows` (in the plan's table).
2. check-group-claims `_index_words`, for INDEX_TITLE/INDEX_DEK (in the plan's table).
3. check-group-claims `_gen_rows` → `parse` (CL-L2's note). This one came from backlog #471 Task 4, after the
   plan's table was written. It parses backlog rows and reads no ROOTS, DEPENDS or GROUPS. R4's indirect-read case
   now covers a `getattr` or `vars` read through it.

## Beyond the brief: W-5 gains `w2-goals-refuses-missing`

No plan task lists this addition. Behaviour 5 of this task turns the target MET. `run` exits 1 on a MET target that
is outside `--require`, which is the ratchet the ci.yml comment names. Without the addition, the W-5 step in CI goes
red. Task 7 set the precedent: it added the targets its own cut turned MET. The addition costs 30 s of sweep, for
one mutation (the first sweep-growth row).

## Mutations

There are four new entries and three retargeted ones.

| Manifest | Count | Run |
|---|---|---|
| check-anchors | 14 → 16 | 16 killed, 16 attributed |
| gen-goals-page | 48 → 49 | 49 killed, 49 attributed |
| check-group-claims | 13 → 14 | 14 killed, 14 attributed |

Each manifest was run through `check-plan-code.py --mutate . --only <script>` in a scratch worktree copy. Those are
diagnostic slices; the full sweep was not run. The check-anchors entry "G3 stops judging DEPENDS roots" was re-bound
onto the split `if not is_row and …` line. `expected_mutations.py` now matches the counts.

## Route and bet

**ACCRETE.** These are loader, case and manifest fixes inside the three readers, plus one ledger row. None came
from an earlier fold. This subject's decision-log row, which carries the bet for round 2, was appended to
`docs/reviews/decision-scheme/decision-log.jsonl` before round 2.
