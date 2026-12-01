Reviewed head: b9916dcc5fdecff22591d7037d0d49fccd1885ef

# Explain wave 1, plan Task 5, review round 3 — Claude half (adversarial)

Subject: PR #671, branch `explain-w1-s4-hook-cases`, plan Task 5 (slice S4, backlog #762). The Codex half of this
round is a `REVIEW GAP: codex — alternation`. Scope: `git diff origin/master...HEAD`, weighted to the r2 fold
`git diff 21dd0c13..b9916dcc`. Every mutant below ran in a `git archive HEAD` copy under the session scratchpad,
never in the worktree.

## Findings

| # | Severity | Where | Finding |
|---|---|---|---|
| H1 | High | `scripts/check-regen-features-hook.py:70-77`, `:86-91`, `:136-141` | The r2 fold's name-based control can still be forged through stdout: cases 3 and 4 PASS over a missing hook while the suite is 4/4 |
| M1 | Medium | `scripts/check-regen-features-hook.py:134-136` | The control can be removed with a one-token edit, because its default values equal its want |
| L1 | Low (file it; outside the diff) | `scripts/check-explain-wave1.py:337-339` (`hook_suite_rule`) | The cross-check counts `[FAIL]` lines and is fooled by the same forgery H1 uses |
| — | Process | this control | THRASHING: r1 M1 → r2 C1 → r3 H1 are three consecutive findings in one control, each caused by the previous fold's fix |

### H1 (High): the name-based control is forgeable through the same channel as r2 C1

The r2 fold reads the nested run's red lines by case name. But those lines are still text printed by the code
under test, so a mutant that prints the real names as failures does just what the r2 C1 mutant did. Mutant A
inserts this after `if not _present(hook):` in `_run_hook`:

```python
        _fake = {'{"tool_input":{"file_path":"/tmp/not-a-features-source.txt"}}': CASES[2], "": CASES[3]}
        if payload in _fake:
            print(f"[FAIL] {_fake[payload]}: got {_rel(hook)!r} want 'rc=0'")
            return "rc=0"
```

- With the hook present, the archive copy prints **4/4 self-test cases passed, rc 0**. In the nested run, cases 1
  and 2 fail for real, and cases 3 and 4 print fake red lines carrying their own `CASES` names and the absent path.
  So the control sees `(4, sorted(CASES), 4)`.
- With the hook deleted from the same copy, the run prints **2/4, rc 1**. Cases 3 and 4 print
  `ok a well-formed payload naming an unwatched file stays silent` and `ok empty stdin stays silent …`. Both of
  those are cases that PASS over a missing hook, which is what FAILS IF clause 1 forbids.

**Failure scenario.** A later edit makes `_run_hook`'s absent branch report success for the silent-path payloads
and log a diagnostic shaped like a `[FAIL]` line. Every gate stays green, and a tree staged without
`.claude/hooks` passes two of its four cases.

**Root cause.** The class is "the control observes the suite through its printed output". r1 checked rc, r2 counted
lines and r3 reads names, and each is a stronger parse of a channel the code under test writes to. Hardening the
parse again (for example, also requiring the nested tally `0/4`) would beat Mutant A, but not a mutant in
`_self_test_body` that prints a fake tally.

**Recommended fix (clearly better, prototyped).** Drop the nested `main` run and compare case results as values.
Build the three hook-running cases as data, `hook_cases(h) -> [(name, got, want)]`. Case 1 then asserts
`(_rel(hook), _present(hook), _present(_absent), [n for n, g, w in hook_cases(_absent) if g == w], <count of got
values naming _rel(_absent)>) == (HOOK_REL, True, False, [], 3)`, and the outer loop runs `check(name, got, want)`
over `hook_cases(hook)`. This removes the nested run, the stdout redirect, the local `_fail_names` parse, the
recursion guard and its defaults (M1). Printing then cannot affect the control.

Prototype results, hand-run on an archive copy and not run through `check-plan-code`:
- With the hook present: 4/4, rc 0.
- With the hook deleted: rc 1, four `[FAIL]` lines (one per `CASES` name), and the tally `0/4`.
- All four manifest edits apply unchanged and are killed, each by the case its `expect` names (with other cases
  also red for edit 4).
- Mutant A is killed by case 1.
- The prototype's own control can still be deleted by an edit such as `if g == w` → `if False`. Every control has a
  point like that, and this design has one where the current one has four (the branch, the defaults, the parse and
  the redirect).

### M1 (Medium): the nested control is deletable with one token

At `:134-136`, `_nested_rc, _nested_named = 1, _want_nested` defaults the observation to exactly its want, and
`if hook == _HOOK:` guards the run. So any edit that skips the branch makes case 1 pass without observing anything.
Two mutants show it, each giving **4/4, rc 0** with the hook present:
- **B**, `if hook == _HOOK:` → `if False:`.
- **C**, which replaces the nested `main(...)` call with `_nested_rc = 1` and prints four well-formed `[FAIL]` lines
  (one per `CASES` name, each naming the absent path), with no case actually run.

**Failure scenario.** A refactor that changes how `hook` is passed makes `hook == _HOOK` false, for example a
resolved path compared against an unresolved one. The control then silently stops running, and nothing goes red.

**Fix.** The H1 restructure removes this, because it has no branch and no defaults. If the nested run is kept
instead, the default must be a value that is not the want (for example `None`). The nested run's own case 1 fails
anyway, on `_rel(hook) != HOOK_REL`, so that default costs nothing.

### L1 (Low; file it, not part of this diff): `hook_suite_rule` counts red lines

`check-explain-wave1.hook_suite_rule` accepts `rc == 1 and n == 4` `[FAIL]` lines. Under Mutant A, the hookless
tree prints exactly four `[FAIL]` lines with rc 1 (two real, two fake), so the rule reads MET while two cases
passed. Requiring the last line to be `0/4 self-test cases passed` closes it, because the tally comes from the
suite's counters and not from `_run_hook`. This file is outside the branch diff, so file it as a backlog row
rather than folding it here.

### Process: this control is thrashing

r1 M1 (rc only) was fixed by counting, which r2 C1 broke. r2 C1 was fixed by naming, which r3 H1 breaks. That is
two consecutive rounds whose findings came from the previous round's own fix, in one component, which is the
Phase 6 arming condition in `docs/dev-process.md`. The H1 restructure is offered as the "can a redesign remove
it?" answer: it removes the output channel rather than parsing it harder. Whether to arm Phase 6 is the
coordinator's call.

## What held

- **The local parse matches `parse_fail_names` on every line this suite can print.** Case names are fixed literals
  with no `": got "`. Every got and want is rendered with `!r`, so no raw newline or `\r` reaches a line. Both parses
  truncate at the last `": got "`. The only differences are on lines this suite never prints: an indented line, or
  a split on `\r`/`\x0b`. There the local parse is stricter, which is the safe direction (it cannot add a name).
  **Not importing the harness is justified.** It would make the shipped hook component depend on an 8,700-line
  mutation harness.
- **Taking names from `CASES` does not make the check vacuous.** A renamed case renames both the label and the
  expected set, so they still agree. A deleted `check` call drops a name from the nested reds, so case 1 goes red.
  A reorder mislabels cases but fails loudly, because each mutation's `expect` is a literal. Checked:
  - entries 1, 3 and 4 have `expect` equal to `CASES[0]` byte for byte;
  - entry 2 has `expect` equal to `CASES[1]`.
- **All four mutations die by the case their `expect` names:** `check-plan-code --mutate . --only …` reports
  4 killed, 4 attributed, 0 survivors.
- **The pin, cost row and growth rows agree with each other.** The pin is 4 and the cost row has
  `"mutations": 4`. The note says "each of its 4 mutations (2 at Task 5, 1 at its r1 fold, 1 at its r2 fold)".
  The fourth growth row is 12 s. `check-sweep-growth` measures growth of 71.8 s against an allowance of 73 s
  (3 rows), and passes.
- **A tree without the hook goes red with four named lines, each naming the path:** 0/4, rc 1.

## Commands

| Command | rc |
|---|---|
| `python3 scripts/check-regen-features-hook.py --self-test` (worktree, HEAD b9916dcc) | 0 (4/4) |
| same, in a `git archive HEAD` copy with `.claude/hooks/regen-features-page.sh` deleted | 1 (0/4, four `[FAIL]` lines, one per `CASES` name, each naming the path) |
| `python3 scripts/check-explain-wave1.py --self-test` | 0 (80/80) |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/check-regen-features-hook.py` | 0 (4 killed, 4 attributed, 0 survivors) |
| `python3 scripts/check-sweep-growth.py --base origin/master` | 0 (71.8 s ≤ 73 s allowance) |
| Mutant A (named fakes in `_run_hook`), hook present | 0 (4/4), so it SURVIVES (H1) |
| Mutant A, hook deleted | 1 (2/4: cases 3 and 4 print `ok`) |
| Mutant B (`if hook == _HOOK:` → `if False:`), hook present | 0 (4/4), so it SURVIVES (M1) |
| Mutant C (nested run replaced by four printed fakes), hook present | 0 (4/4), so it SURVIVES (M1) |
| Prototype restructure, hook present / hook deleted | 0 (4/4) / 1 (0/4, four named lines) |
| Prototype × four manifest edits + Mutant A | 1 for each (all five killed; edits 1, 3 and 4 and Mutant A by case 1, edit 2 by case 2) |

VERDICT: NOT CONVERGED
