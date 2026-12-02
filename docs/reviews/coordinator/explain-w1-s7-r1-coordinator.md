# Explain wave 1 S7 — review round 1, coordinator fold

**Subject:** PR #676 (explain wave 1 slice S7: plan Tasks 7, 11, 12; backlog #762).
**Halves folded:** `docs/reviews/codex/explain-w1-s7-r1-codex.md` (H1, H2, M3, M4; NOT CONVERGED) and
`docs/reviews/claude/explain-w1-s7-r1-claude.md` (M1, M2, L1–L7).
**Written by:** the fold agent, 2026-12-01, on the coordinator's decisions A–F (not re-litigated here).

## Decision summary

- **Timing (Codex H1, M4; Claude M2, L1, L2):** the spec is the human gate, so neither the spec nor Task 7's FAILS IF
  is edited or loosened. The branch now says plainly that the `date` clause is **NOT MET** for wave 1 — every time was
  reconstructed from transcript timestamps — and backlog #788 times wave 2 live. The owner may instead rule that
  transcript timestamps satisfy spec §7; #788 records that alternative.
- **Acceptance preconditions (Codex H2; Claude L5):** a precondition failure is CANNOT RUN, rc 2. The catch names
  `CannotRun` (both modules) and `OSError`. It does **not** catch `Exception`, so a bug still crashes.
- **Survivors (Claude M1, L3, L4):** one case each, a control each, and a manifest entry each.

## Findings

| # | Finding | Decision | What changed | Evidence |
|---|---|---|---|---|
| Codex H1 | Calibration times are reconstructed from transcripts, not taken from `date` as Task 7 requires | Fixed by stating it: NOT MET, with the follow-up filed (decision A) | `docs/marketplace/spend-log.md:26` (preamble: NOT MET, #788); `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md:772` (⟳ 2026-12-01 note under the FAILS IF; the FAILS IF text is unchanged); `docs/backlog.md:730` (row 788 🟢) | `gen-backlog-page.py --self-test` rc 0; `check-features.py` rc 0 (the row's area is claimed) |
| Codex H2 | `--acceptance` over a source tree that is not a git checkout ends in a traceback, not CANNOT RUN | Fixed (decision B) | `scripts/check-explain-wave1.py:957` — `except (NotRun, iso.CannotRun, _css().CannotRun, OSError)` prints `CANNOT RUN: …` and returns rc 2; new case "acceptance over a source tree that is not a git checkout is rc 2, CANNOT RUN naming git ls-files — no traceback (S7 r1, Codex H2)" (`nongit_src`, :1808) | self-test rc 0, 131/131. **Control:** dropping `_css().CannotRun, ` from the tuple → rc 1, 130/131, that case red with `RAISED CannotRun`. Manifest entry added |
| Codex M3 | The steering page does not recompose byte-identically | No code change (decision D): the only difference is the chrome stamp (generation time, sha, dirty flag), which `brief-compose.py` writes by design | The page is recomposed from its fragment on a clean, committed tree in a separate commit after this fold, so its stamp names a committed revision | The recompose is the second commit of this fold |
| Codex M4 | The roadmap ticks completion while the calibration requirement is unmet | Fixed (decision A) | `docs/roadmap-to-launch.md:2476-2478` — the component row is RECONSTRUCTED, and the tick says Task 7's `date` clause is NOT MET and names backlog #788 | `check-docs.py` rc 0 |
| Claude M1 | Step 4's port half of the outside survivor check is unwitnessed: a mutant dropping `or socket_answers(port)` passes | Fixed (decision C) | New case "step 4: a dead server pid with its port still answering is NOT MET, naming the port (S7 r1, Claude M1)" (`held_port_step4`, `scripts/check-explain-wave1.py:1787`) | **Control:** `if _pid_alive(pid):` at :917 → rc 1, 130/131, that case red (got MET). Manifest entry added |
| Claude M2 | Task 7's FAILS IF `date` clause fires, and the branch reinterprets it in prose | Same as Codex H1: stated as NOT MET rather than reinterpreted | As Codex H1; also the steering fragment `docs/explainers/2026-11-23-brief-publishable-components.fragment.html:188` and `:303` — the grade tag is now `reconstructed`, not `measured` | — |
| Claude L1 | Three run lines have End equal to Start | Fixed: re-read the transcripts at second resolution. Each run lasted under a minute. The lines show the seconds in brackets (End > Start) and are summed as 0 min, which the preamble states | `docs/marketplace/spend-log.md:33` (33 s), `:40` (38 s), `:89` (4 s) | `rederive.py` (scratchpad) asserts End > Start on every line, rc 0. **Control:** the same script over HEAD's spend-log → rc 1 on "Task 2 behaviours review, Codex" |
| Claude L2 | The S7 build line's End is not its transcript's last record | Fixed: the End is 22:18 (the transcript's last record). The 12-01 sweep-fix work is added as two coordinator lines, sourced from the coordinating session's transcript and the commit times | `docs/marketplace/spend-log.md:96` (21:19 → 22:18, 59 min); `:97` (`348091c8`, 22:56 → 22:57, 1 min); `:98` (`47703a20`, 22:57 → 23:07, 10 min); `:115-116` (the 22:18–22:56 gap was a full disk and is in no line) | Re-derived by script: Cuts A+D 31 runs, 579 min (9.65 h); component 37 runs, 871 min (14.52 h); 871/285 = **3.06**, 871/525 = **1.66** (spend-log `:128-131`, fragment `:188`/`:303`, roadmap `:2476`). Plan Task 12 quotes no figure |
| Claude L3 | Step 5 reads MET when the contract names no command; `bool(named)` is unwitnessed | Fixed (decision C) | New case "step 5: a contract that names no command is NOT MET, 'the contract names no command' (S7 r1, Claude L3)" (`scripts/check-explain-wave1.py:1798`) | **Control:** `not missing,` at :932 → rc 1, 130/131, that case red (got MET). Manifest entry added |
| Claude L4 | The base-prefix probe's rc check is unwitnessed | Fixed (decision C) | New case "the base-prefix probe printing a path but exiting 1 is rc 2, CANNOT RUN — never a base_prefix (S7 r1, Claude L4)" | **Control:** `if not base_prefix:` at :875 → rc 1, 130/131, that case red (got rc 0). Manifest entry added |
| Claude L5 | An unexpected exception ends as a traceback with rc 1, which reads as NOT MET | Fixed for the precondition class only (decision B). `OSError` from the world or port setup is CANNOT RUN, rc 2. Any other exception still crashes, because it is a bug | `scripts/check-explain-wave1.py:957`; new case "an OSError from the world's setup is rc 2, CANNOT RUN naming it — no traceback (S7 r1, Codex H2, Claude L5)" (`Stub(world_raises=PermissionError(…))`) | **Control:** dropping `, OSError` from the tuple → rc 1, 130/131, that case red with `RAISED PermissionError`. Manifest entry added |
| Claude L6 | The composed page differs from a recompose in its chrome stamp | As Codex M3 (decision D) | As Codex M3 | — |
| Claude L7 | Backlog #763 is closed MOOT without its FAILS IF being checked | **Checked; it holds.** The FAILS IF ("a wave-1 task lands a commit whose cases are red with no implementation") had nothing to observe, so it neither fired nor was satisfied. MOOT stands, and the check is recorded in the row | `docs/backlog.md:708` (⟳ 2026-12-01 note) | Ran `git log --no-merges <fork-point>..<branch>` over the 8 `explain-w1-*` branches: 107 non-merge commits, and none is a red-step commit. In every one, the cases landed with their code |
| Note F | Backlog #765 should have landed before `server-suite-wave1-only` joined CI's `--require`; it did not | One sentence recorded, nothing else changed | `docs/backlog.md:710` — the target is now in CI's `--require` (`.github/workflows/ci.yml`, slice S6, PR #674) while #765 is still open | — |

## Mechanical consequences

- **Manifest:** `scripts/mutations/check-explain-wave1.json` grows from 38 to 43 entries, one for each control above.
  An all-manifest resolve over every `scripts/mutations/*.json` found every anchor exactly once (0 bad). The
  manifest loader refuses an entry that repeats an earlier entry's edit anchors. So the M1 entry anchors on the
  `or socket_answers(port):` span rather than the whole `if` line, which the "outside survivor check dropped" entry
  already uses. The two H2 entries each anchor on a different span of the `except` tuple. The code each one produces
  is the same as in the hand controls. The pin in `scripts/mutations/expected_mutations.py` moves from 38 to 43.
- **Case count:** the docstring now says 131 cases. `check-selftest-counts.py --only check-explain-wave1.py` rc 0.
- **Sweep growth:** 16 mutations of `check-explain-wave1.py` at the table price of 36 s = 576 s. The single
  `explain-w1-s7-acceptance` row in `scripts/sweep-growth.jsonl` is amended from 396 to 576. No second row is added.

## What this round did not establish

- The full mutation sweep of `check-explain-wave1.py` was not run locally, because the hook refuses it at about
  30 minutes. Each new mutation was run by hand in a `git archive HEAD` copy with the working file overlaid, which
  is the control column above.
- The live `--acceptance` run was not re-run after the fold. The catch changes only what a precondition failure
  reports. The MET path in `docs/marketplace/wave-1-acceptance.md` is unchanged, and the small-world case
  ("the small world: every step MET, rc 0") still passes in the self-test.
