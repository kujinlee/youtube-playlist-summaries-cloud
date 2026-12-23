# Round 1 — `explain-w2-t14` — coordinator — NOT CONVERGED (Claude), NOT CONVERGED (Codex); folded

Subject: explain-plugin wave 2, Task 14 (plan `docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`, cut I,
spec §8 Q6-B). The backlog regen hook's five cases ship with the hook, in `scripts/check-regen-backlog-hook.py`.
Both halves reviewed head `3de83676e`. Claude (`docs/reviews/claude/explain-w2-t14-r1-claude.md`) reported NOT
CONVERGED with 1 MEDIUM and 3 LOWs. Codex (`docs/reviews/codex/explain-w2-t14-r1-codex.md`) reported NOT CONVERGED
with 1 MEDIUM (the same defect as Claude's M1), 1 LOW, and 10 LOOSENING-CHECK answers.

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w2-t14
halves:
  codex: ran
  claude: ran
findings:
  - {id: CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: sweep-growth, disposition: fixed, summary: "the Task 14 sweep-growth row said 126 s; check-sweep-growth measured 126.4 s against the task's own base and REFUSED, passing against origin/master only on Task 13's rounding slack"}
  - {id: CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: sweep-growth, disposition: fixed, summary: "the same defect as CL-M1, Codex's half"}
  - {id: CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: check-regen-backlog-hook, disposition: fixed, summary: "a present hook that is not valid UTF-8 raised UnicodeDecodeError out of the suite, rc 1 with a traceback"}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: check-regen-backlog-hook, disposition: fixed, summary: "_run_awk ignored awk's exit status and stderr; over a program awk rejects the two negative cases printed ok over empty output"}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: check-regen-backlog-hook, disposition: fixed, summary: "an awk line with nothing after awk (or only a tab) raised IndexError out of the suite"}
  - {id: CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: check-regen-backlog-hook, disposition: fixed, summary: "an unreadable hook was refused rc 2, but the sentence said its awk line was missing"}
```

## Rulings

Every red was measured on the head's code first: the four new cases were added to the suite with its old
`awk_program`, `_run_awk` and refusal unchanged, and the run read `5/9 self-test cases passed`, rc 1, with the four
new cases red as quoted below. After the fix: `9/9 self-test cases passed`, rc 0.

| Ruling | Findings | What was done, and what was MEASURED |
|---|---|---|
| R1 | CL-M1 = CX-M1 (the row is short) | **FIXED.** The row is corrected in place (no second row) to the guard's own figure at the fold's head. The fold grows the manifest 9 → 14, so the figure moved: `check-sweep-growth.py --base fa54a7f0e` now measures **183.7 s**; the row says **184**. `--base fa54a7f0e`: `OK — covered by the allowance.` (184 s from 1 row). `--base origin/master`: growth 553.7 s, allowance 555 s from 3 rows, `OK — covered by the allowance.` The suite's price in `sweep-costs.json` stays 1 s a run (re-timed 0.34 / 0.35 / 0.36 s real, ×1.44 = 0.52 s); its `mutations` field says 14. |
| R2 | CX-L1 (not UTF-8) | **FIXED.** `awk_program` reads bytes and decodes UTF-8 itself, and returns `(None, why)` for an undecodable hook; `_self_test_body` refuses it with that reason. **Red first:** `got "raised UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 34: invalid start byte" want (2, True, True)`. **Green:** `ok`. In an archive copy whose real hook carries a 0xff byte: `CANNOT RUN: .claude/hooks/regen-backlog-page.sh is present but is not valid UTF-8 (byte 22: invalid start byte) — … No case judged.`, rc 2. The case's world also holds a well-formed awk line, so a decode that replaced the byte would judge the cases (rc 1): that is the new mutation it kills. |
| R3 | CL-L3 (unreadable, misreported) | **FIXED.** The `OSError` is carried into the sentence: `cannot be read (PermissionError: Permission denied)`. **Red first:** `got (2, False, True) want (2, True, True)`: rc 2 was right, but the words were wrong. **Green:** `ok`; the archive copy with a mode-000 hook gives the sentence above, rc 2. **Bound:** a process that can read a mode-000 file (root) cannot build this world. There the case FAILS with `WORLD NOT BUILT: …`, and never passes. CI's `ubuntu-latest` job runs as a non-root user. |
| R4 | CL-L2 (no program, IndexError) | **FIXED.** The program is whatever follows `echo "$OUT" \| awk` (spaces or tabs), stripped of quotes. An empty program is `(None, "holds the line … with no program after it")`. **Red first:** `got ('raised IndexError: list index out of range', 'raised IndexError: list index out of range', [])`. That covers the bare line, the line ending in a tab, and a tab BEFORE a real program, where the old split at `awk ` also raised. **Green:** `ok`. Both bare forms are rc 2 CANNOT RUN, and all four awk cases pass over the tab-before-program world. |
| R5 | CL-L1 (awk errors ignored) | **FIXED.** `_run_awk` returns `AWK FAILED: awk exited <rc> on <hook>'s program: <stderr>` when awk exits non-zero or writes to stderr. `_judge` returns it, as it does a CANNOT RUN sentence (`UNJUDGED`), so no predicate sees empty output. It stays a red CASE, not a suite refusal, because the program was read and RAN. **Red first:** `got (['the hook drops the ordinary output lines', 'an indented line after ordinary prose belongs to nothing and is dropped'], [])`: the two negative cases passed, and no got named awk. **Green:** `ok`. In an archive copy whose real hook carries the broken program, all four awk cases are `[FAIL]`, each got opening `AWK FAILED: awk exited 2 …: awk: syntax error at source line 1`. 5/9, rc 1. |

**Behaviour 2 is unchanged.** In an archive copy without `.claude/`, all five original cases are `[FAIL]`, each naming
`.claude/hooks/regen-backlog-page.sh`, and the run exits rc 1 (`4/9`). The four new cases pass there because they
build their own worlds. **Behaviour 4 is unchanged:** the copy without its awk line gives rc 2 with
"holds no line starting" naming the awk line.

**Deviation from the plan's interface, stated.** The plan's Task 14 interface says "five cases" and behaviour 1 says
"5/5". The suite now has nine cases and reads `9/9`. The brief asked for a case per state, and the five original
names and predicates are untouched. Its declared count (`# 9 cases`) is read by `check-selftest-counts.py`, which was
verified on it.

**Recursion bound.** The new cases drive `main` over worlds they build. If a mutation removed a refusal, the suite
would judge that world and run these cases again inside it. `refused` drives one level only (`_DRIVING`). A drive
from inside a drive is not made, its got never equals the want, and the inner run is red. This guard has no mutation
of its own: removing it changes nothing on the unmutated suite.

## Codex's LOOSENING-CHECK lines

Codex answered all 10 **not a loosening**, and this round agrees: `bad43a3cc688`, `c14f3056a72e`, `6b04a8389e53`,
`991a64064885`, `6785b9231b39`, `c4006cb89d61`, `4b2ead3055df`, `5c3ee8a4ff8a`, `e54e7e6a1ba3`, `571c3a47af31`.
They are the moved cases. Each keeps its name, sample and predicate, and the presence case is stronger than the
`_HOOK.is_file()` it replaced (Claude r1, item 5).

This fold loosens no gate. It adds four cases and five mutations, and refuses three more hook states.

## Mutations

| Manifest | Count | Run (a git-archive copy with the fold's files overlaid, node_modules symlinked) |
|---|---|---|
| check-regen-backlog-hook | 9 → 14 | 5 new: an undecodable hook decoded with `"replace"`; an unreadable hook reported as missing its line; the empty-program refusal removed; the program split at `awk ` again; awk's exit status and stderr ignored. The behaviour-4 entry is re-bound to the refusal's new text. `check-plan-code.py --mutate . --only scripts/check-regen-backlog-hook.py`: `OK — delivered scripts mutated: 1 file(s), 14 mutation(s), 14 killed, 14 attributed to the case each names, 0 survivor(s)` |

`expected_mutations.py` now matches (14). The full sweep was not run.

## Route and bet

**ACCRETE.** Three refusal reasons inside one function, one awk status check, four cases, and the growth row
corrected. None came from an earlier fold.
