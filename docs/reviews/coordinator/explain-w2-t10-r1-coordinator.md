# Round 1 — `explain-w2-t10` — coordinator — NOT CONVERGED (Claude), CONVERGED (Codex); folded

Subject: explain-plugin wave 2, Task 10, cut F (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`).
The five data literals left `scripts/gen-backlog-page.py`; `build` reads a `PageData` loaded from
`docs/backlog-page.json`. Both halves reviewed head `342862f13`. Claude (`docs/reviews/claude/explain-w2-t10-r1-claude.md`)
reported NOT CONVERGED with 1 BLOCKER, 2 MEDIUM and 2 LOW. Codex (`docs/reviews/codex/explain-w2-t10-r1-codex.md`)
reported CONVERGED with 1 LOW.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w2-t10
halves:
  codex: ran
  claude: ran
findings:
  - {id: CL-B1, severity: Blocker, aim: instrument, fix_induced: false, component: mutation-manifests, disposition: fixed}
  - {id: CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: gen-backlog-page, disposition: fixed}
  - {id: CL-M2, severity: Medium, aim: deliverable, fix_induced: false, component: gen-backlog-page, disposition: fixed}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: gen-backlog-page, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: instrument, fix_induced: false, component: wave2-data-readers, disposition: fixed}
  - {id: CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: gen-backlog-page, disposition: declined}
```

## Rulings

Every code fix was written test-first. Each case was seen red on the head's code, and its failure is quoted below.

| Ruling | Findings | What was done, and what was MEASURED |
|---|---|---|
| R1 | CL-B1 (the check-explain-waves manifest's expects split into characters) | **FIXED.** `scripts/mutations/check-explain-waves.json` was rebuilt from explain-w2-t9's text plus exactly three edits: the two W-5 expects re-pointed to their renamed case, the Task 7 entry's anchor updated for `W2_CUT_F`, and one new Task 10 entry (`W2_CUT_F = ("w2-no-foreign-content",)` → `()`). `git diff --stat explain-w2-t9 -- scripts/mutations/check-explain-waves.json`: 1 file, 17 insertions, 4 deletions; 167 entries. **How it happened:** the builder's one-off script (`w5fix.py`, in the session scratchpad) did `for x in e["expect"]: … ex.append(x)`, and `expect` is a STRING in most entries of that manifest, so the loop iterated it character by character and wrote every expect back as a list of single characters. **Class scan** over every `scripts/mutations/*.json`, every field that is a list: **0** fields that are lists of single characters now (121 files); the same scan at 342862f13 found 146. **Proof in a git-archive copy:** a slice of the 3 W-5 entries plus 5 random entries (seed 20261220) — `8 mutation(s), 8 killed, 8 attributed to the case each names, 0 survivor(s)`, rc 0. |
| R2 | CL-M1 (with no data file the self-test died before its tally) | **FIXED.** **Red first:** in a copy of the head with `docs/backlog-page.json` removed, the self-test died with a `StopIteration` traceback at `_dep = next(iter(_real.depends))`, rc 1, no tally. The new case went red as `raised: NameError("name '_NoRealData' is not defined")`, 312/313. Now an absent or refused data file gives the suite a stand-in (`_NoRealData`) whose every use raises `FileNotFoundError` naming the file; every body-level derivation from it is deferred into its case (`_from_real`). **Measured** in a copy of this fold's tree with the data file removed: tally `237/315 passed`, rc 1, 0 tracebacks, and all 78 failing cases name `docs/backlog-page.json` (none fails for another reason). Here: `315/315 passed`. Plan Task 13's "11 real-content cases" carries a ⟳ 2026-12-20 note: MEASURED 78, at parent 8381dcbdb. No other plan text changed. |
| R3 | CL-M2 (absent file silent; dangling symlink read as absent) | **FIXED.** An absent file still exits 0 and now prints ONE stdout line: `no docs/backlog-page.json — the page was built without its groups and dependencies (absent means empty)`. A dangling symlink at the data path is a `PageDataError` (`a symlink to nothing (<target>) — not an absent file`): one refusal line, rc 2, no page written. **Red first:** both new CL-M2 cases failed, `313/315 passed`. Two new mutations (the note dropped; the symlink check skipped), each killed by its named case in a copy: `2 mutation(s), 2 killed, 2 attributed to the case each names, 0 survivor(s)`, rc 0. |
| R4 | CL-L1 (docstring and comment still describe the GROUPS literal) | **FIXED.** The module docstring's "what is derived" section now describes `docs/backlog-page.json`'s groups; the comment and the `bundle_options` docstring name the data file and say the `GROUPS` literal is the former home. |
| R5 | CL-L2 (reader case names say "which the generator's literal lacks") | **FIXED.** The three reader cases (check-anchors, gen-goals-page, check-group-claims) now say the reader takes its plant from the data file it is HANDED, which this repository's file lacks. Each manifest `expect` naming them changed in the same edit. **Red first:** with the names changed and the gen-goals-page manifest not yet, its slice failed: `` `expect` "r1 CL-L3: the roots and depends come from the file the reader is pointed at, which the generator's literal lacks" matched 0 red case(s) ``. `check-plan-code.py --anchors .`: every anchor resolves exactly once, 121 manifests. In a copy, only the mutations whose expect names a renamed case, one per reader: check-anchors, gen-goals-page and check-group-claims each `1 mutation(s), 1 killed, 1 attributed`, rc 0. |

## Declined: CX-L1 (a malformed data file leaves the previous page in place)

**DECLINED.** rc 2 and no page written is the plan's rule for a malformed data file (Task 8), and the refusal line
says the existing page was left as it was. Overwriting or deleting the stale page would publish a page built from
content the generator has just refused.

## Codex's LOOSENING-CHECK lines

Codex answered eighteen flagged ids with "finding". Each one is: **not a loosening — the dependency moved to
`docs/backlog-page.json`, and a missing data file is refused.**

| id | Codex's reading | Ruling and evidence |
|---|---|---|
| `b1c16995751e`, `3f5c61496a9a`, `312fb7bc294c`, `5ec2341bac7e`, `7bb7e27c1958`, `f783f70a8ef6`, `7048a7da2d98`, `9104ee29472e` | G3 can run when the generator is missing | not a loosening — G3 reads its roots and depends from the data file (Task 9, cut F′); without that file it refuses |
| `2858d2aa1d5d`, `7f1806d39239`, `067631180d39`, `34b3f326750b`, `3ffa5d8b55cd`, `58f293218d49`, `60e25a2f09e3`, `6ec0c5d7e752`, `7a86e578bae1`, `2d719cac2686` | group claims can run when the generator is missing | not a loosening — check-group-claims reads its groups from the data file; without that file it refuses |

These lines are explain-w2-t9's reader changes seen through a diff against origin/master (t9 is unmerged). Task 9's
purpose is that the readers no longer take content from the generator. **Measured** in a copy with
`docs/backlog-page.json` removed: `check-anchors.py` rc 2, `CANNOT RUN — …/docs/backlog-page.json is missing, so G3
cannot be checked. Treat this as NOT RUN.`; `check-group-claims.py` rc 2, `CANNOT RUN: …/docs/backlog-page.json not
found, so there are no groups to judge — treat this as NOT RUN, not as a pass`. The guards `w2-g3-still-reads`,
`w2-group-claims-still-reads` and `w2-goals-refuses-missing` are MET in this fold's `--wave 2 --run` and in the ci.yml
W-5 command's `--require`.

## Mutations

| Manifest | Count | Run (diagnostic slice in a copy) |
|---|---|---|
| check-explain-waves | 167 (rebuilt) | 3 W-5 + 5 random: 8 killed, 8 attributed |
| gen-backlog-page | 130 → 132 | the 2 new CL-M2 entries: 2 killed, 2 attributed |
| check-anchors, gen-goals-page, check-group-claims | unchanged counts | the 3 renamed expects: 3 killed, 3 attributed |

`expected_mutations.py` now matches. The full sweep was not run.

## Route and bet

**ACCRETE.** These are a rebuilt manifest, a self-test stand-in, a loader check, a note line, docstrings and case
renames. None came from an earlier fold. This subject's decision-log row, carrying the bet for round 2, was
appended to `docs/reviews/decision-scheme/decision-log.jsonl` before round 2.
