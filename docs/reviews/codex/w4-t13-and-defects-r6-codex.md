<!-- codex-review: model=gpt-6.1-terra effort=high -->

### CX6-1 — BLOCKER — `scripts/ci-capacity.py`, `_skip` and `_seg_override`

**Claim B:** The last value given to the override before a start decides whether it is admitted.

**Instead:** `env --` can set the value back to `0`, but the hook retains the earlier `1`. In a scratch Git repository, I replaced the capacity query with a simulated `REFUSE` result and called the hook:

```text
ALLOW_CI_OVER_CAPACITY=1 env -- ALLOW_CI_OVER_CAPACITY=0 gh pr create
{"hookSpecificOutput": {"additionalContext": "capacity full"}}

ALLOW_CI_OVER_CAPACITY=1 env ALLOW_CI_OVER_CAPACITY=0 gh pr create
{"hookSpecificOutput": {"permissionDecision": "deny",
                        "permissionDecisionReason": "capacity full"}}
```

A shell probe of the first form, substituting a Python process for `gh`, printed:

```text
0
```

The first command is therefore admitted at capacity without an effective override. The second is refused.

**Smallest fix:** Recognize `env --` and its following assignments when determining the effective override. Add a full-capacity hook case for both assignment orders.

### CX6-2 — MAJOR — `scripts/ci-capacity.py`, `_OVERRIDE_AT` and `_text_override`

**Claim B:** The last value decides on the fallback paths, and a different variable whose name begins or ends like the override is not the override.

**Instead:** The fallback refuses a valid override when an unrelated variable contains its name. It also refuses when `env` supplies the final value `1`.

Command: call the scratch copy’s `hook()` with unread JSON, then call it with `_parse` replaced by a function raising `ValueError`. The relevant output was:

```text
ALLOW_CI_OVER_CAPACITY=1 XALLOW_CI_OVER_CAPACITY=0 gh pr create
  unread JSON: deny
  parser fails: deny

ALLOW_CI_OVER_CAPACITY=1 ALLOW_CI_OVER_CAPACITY_X=0 gh pr create
  unread JSON: deny
  parser fails: deny

ALLOW_CI_OVER_CAPACITY=1 X=0 gh pr create
  unread JSON: admit
  parser fails: admit

ALLOW_CI_OVER_CAPACITY=0 env ALLOW_CI_OVER_CAPACITY=1 gh pr create
  unread JSON: deny
```

The first two unrelated names interrupt the regex’s scan; the final example has an effective value of `1`.

**Smallest fix:** Make fallback assignment recognition respect complete variable names and account for assignments following `env`. Cover both unread JSON and parser failure.

### CX6-3 — MAJOR — `scripts/mutations/session-state.json`, “the year never rolls forward”

**Claim I:** No other mutation or case in the suite has an outcome dependent on today’s date.

**Instead:** This mutation still requires the real-date `--add --until STORES` case to go red. I applied its manifest edit to the scratch copy, then ran the suite twice with `datetime.date.today()` fixed by a scratch `sitecustomize.py`:

```text
CX6_DATE=2028-01-01 python3 scripts/session-state.py --self-test
[ok]   ⭐ backlog #652: --add --until STORES a valid `mm-dd` ...
[FAIL] ⭐ backlog #652 r1 F1/F2/F3: the YEAR is settled at WRITE time ...
218/221 self-test cases passed

CX6_DATE=2028-11-20 python3 scripts/session-state.py --self-test
[FAIL] ⭐ backlog #652: --add --until STORES a valid `mm-dd` ...
[FAIL] ⭐ backlog #652 r1 F1/F2/F3: the YEAR is settled at WRITE time ...
217/221 self-test cases passed
```

`check-plan-code.py` requires **each** named `expect` case to match one red case, so the January run is rejected even though the fixed-date case catches the mutation.

**Smallest fix:** Remove the real-date case from this mutation’s `expect`, retaining the fixed-date case, or make that case’s clock fixed.

## Held

- **A:** The sampled unread-JSON comparison found no new admissions against `1d64b83fa`; this is not exhaustive.
- **E:** The unmodified joined-tree stalled-work suite passed `393/393` in the scratch copy.
- **F:** `python3 scripts/check-plan-code.py --anchors .` reported that every anchor resolves exactly once and every manifest count equals its pin. The capacity `t5a` part passed `74/74`.
- **I:** The merge’s named “a passed date is stored as this year’s” mutation made its fixed-date expected case red in the scratch run.
- **J:** In a scratch copy without `.git`, `FORCE_COLOR=1 python3 scripts/goal-tree.py --self-test` passed `1236/1236`.

The scratch directory was deleted. `git status --short` was empty.

## Not checked

- **A:** Exhaustive quoting, escaping, here-document, and failure-path equivalence.
- **B:** All other assignment and parsing forms beyond the probes above.
- **C:** Equivalence for every normally parsed command with one assignment.
- **D:** The refusal wording and docstring bound in all paths.
- **E:** The three planted deadline faults, a 2028 clock, and load 30.
- **F:** Every changed case and mutation, the full capacity count, and growth timing.
- **G:** The flagged IDs omitted from the section below were not individually resolved. Those omissions leave the merge check on hold.
- **H:** Complete parent-by-parent accounting of merge contents, counts, rows, logs, and prices.
- **I:** All remaining mutations and cases under every date.
- **J:** Every parent-folder arrangement and whether each composer case goes red for its named fault.

## Loosening answers
LOOSENING-CHECK 62abfec5391e: not a loosening
LOOSENING-CHECK 0189b5001933: not a loosening
LOOSENING-CHECK 56307464ce03: not a loosening
LOOSENING-CHECK 6f0087c46370: not a loosening
LOOSENING-CHECK 25db9dcba3da: not a loosening
LOOSENING-CHECK fa985d7ded5f: not a loosening
LOOSENING-CHECK 60f457d88103: not a loosening
LOOSENING-CHECK dedac9108258: not a loosening
LOOSENING-CHECK e6fc7bae28d2: not a loosening
LOOSENING-CHECK b5160df08ed9: not a loosening
LOOSENING-CHECK a7809b5647fd: not a loosening
LOOSENING-CHECK 0ff40191ae0c: not a loosening
LOOSENING-CHECK e08d974c27d1: not a loosening
LOOSENING-CHECK e01a1154f948: not a loosening
LOOSENING-CHECK df9ca71512cc: not a loosening
LOOSENING-CHECK 59983d7296a9: not a loosening

VERDICT: NOT CONVERGED
