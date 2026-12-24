# Backlog #998, the owner stop names its ask: round 1 ruling and fold (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: build-998
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-1, severity: MAJOR, aim: deliverable, fix_induced: false, component: check-owner-stop, disposition: fixed, summary: "a stop script that hangs hangs the guard; it never reports CANNOT RUN"}
  - {id: CX-2, severity: MAJOR, aim: deliverable, fix_induced: false, component: check-owner-stop, disposition: fixed, summary: "a filename-matching ask about another subject satisfies the stop, while the claims promise an ask for the stop"}
  - {id: CL-1, severity: MAJOR, aim: deliverable, fix_induced: false, component: check-owner-stop, disposition: fixed, summary: "on a re-fired stop the guard states a false cause, and its first remedy bypasses the owner"}
  - {id: CL-2, severity: MINOR, aim: deliverable, fix_induced: false, component: check-owner-stop, disposition: fixed, summary: "an empty or lost STOPS is a silent green"}
  - {id: CL-3, severity: MINOR, aim: deliverable, fix_induced: false, component: check-owner-stop, disposition: fixed, summary: "for a second ask on the same day the printed name is a file that already exists"}
  - {id: CL-4, severity: MINOR, aim: deliverable, fix_induced: false, component: check-owner-stop, disposition: fixed, summary: "same as CX-1"}
  - {id: CL-5, severity: MINOR, aim: deliverable, fix_induced: false, component: check-owner-stop, disposition: fixed, summary: "two registered stops may declare one slug, and one open ask satisfies both"}
  - {id: CL-6, severity: Low, aim: deliverable, fix_induced: false, component: check-owner-stop, disposition: fixed, summary: "max is pinned against first but not against last"}
```

Reviewed head: 181f98db04652baf6f65a53d7759c1760fcafb6e (both halves). Folded at 07e6b3de5 (code and documents),
5038d81aa (sweep-growth row) and the commit that carries this file (edge pin).

Both halves: NOT CONVERGED. Codex 2 major; Claude 1 major, 4 minor, 1 nit. All eight folded; none filed.
The header reads CL-6's NIT as `Low`, the lowest word the round header takes.

| Finding | Ruling | What changed | Evidence |
|---|---|---|---|
| CX-1 MAJOR = CL-4 MINOR: a stop script that hangs hangs the guard | FIX, TDD | `STOP_TIMEOUT_S = 60`, with its reason beside it, passed through `main(..., timeout_s)` to the new `run_stop`; expiry is CANNOT RUN, rc 2, naming the script and the bound. | Case `a stop script that does not finish within the bound …`: a real script that sleeps 6 s, its ask open, bound 0.5 s. RED before the fix: rc 0 after waiting the 6 s out. Two mutations (no bound; the expiry not caught) killed. |
| CX-2 MAJOR: a file so named about another subject satisfies the stop | FIX by narrowing the claims (Codex's own alternative) | No identity field was added to the ask format. The docstring, both verdict lines, the CI comments, the checklist row and the dev-process row now say: an open ask whose FILE NAME carries the slug. | Not re-run: it follows from the matcher, which reads names only. **The calendar date is not validated, on purpose.** All 10 asks in the store have real dates, so the check would pass; but no reader uses the date as a date, `check-ask-store.py`'s name rule is shared by several readers and is what F1 compares, and a wrong subject under a real date would still pass. |
| CL-1 MAJOR: a re-fired stop is told "record the answer" | FIX, TDD | The answered line states both causes and claims neither, says to ask again in a NEW ask if the subject changed, and never to edit the gate's record to fit the old answer. A stop with no open ask also prints the gate's own output, quoted (`  \| ` lines), never parsed. | RED before the fix. Replay on a copy with the real scripts, one id removed from both `fired_over` lists and the ask answered: inventory rc 3, guard rc 1 with the new line and the inventory's "phase-1 rows now also: agent-watchdog" under it; with an open `-2.md` added, guard rc 0. **Why the guard does not decide which it is:** that needs the gate's text parsed or a second copy of the inventory's `_answer_moved`. |
| CL-2 MINOR: an empty `STOPS` is a silent green | FIX, TDD | An empty table is CANNOT RUN, rc 2. | Case RED before (rc 0, nothing printed). The case `the SHIPPED table registers …` holds the path, name and declaration as independent literals; it was green on arrival, and three mutations (empty table accepted, registration lost, default lost) are killed. |
| CL-3 MINOR: the printed name is already taken on the same day | FIX, TDD | The answered line, the inventory's `Its ask:` line and the needs-you skill name `-2.md`, then `-3`. | The case also feeds the printed form back through the guard, which accepts it. |
| CL-5 MINOR: two stops, one slug | FIX, TDD | A slug an earlier stop declared is CANNOT RUN, naming that stop. | RED before (rc 0). The same case shows two different slugs are each judged. |
| CL-6 NIT: `codes[-1]` survives | FIX | The two-stop case runs in both orders. The other two survivors named there are closed too: the fixture checks its working directory, and the first case asserts `FAIL — `. | Three mutations killed. |

## Found while folding

- The answered line named `was[-1]`. The store sorts file names with their `.md`, so `x-2.md` comes before `x.md` and
  the line named the older ask. It now takes `max` of the stems. Bound: `-10` sorts before `-2`.
- Plan Task 5 row 5 specified the narrower answered wording. The plan is not edited; this row records the change.
- Bound, stated in the docstring: a process the timed-out script itself started is not killed.

## Mutations

`check-owner-stop` 12 -> 26. All 26 applied by hand on a copy: each `expect` matches exactly one failing case, control
rc 0. Four `check-inventory` entries were re-anchored to the new `Its ask:` line and are still killed; count stays 178.
The full sweep was not run here.

## Pins that moved

- `check-shipping-sets.py`: 464 -> 465, one edge gained (`check-owner-stop.py` -> `check-inventory.py`, the
  shipped-registration case), none lost. The Claude half could not
  verify the reviewed head's pin: recomputed at 20d914525 with the script's own `edges_at`, it is
  `(464, 11ce20f739583f25)`, so that pin was right.
- `check-fixture-variation.py`: `main.timeout_s`, `read_declaration.name` and `.script` are now examined.
- `scripts/sweep-growth.jsonl`: the branch's one row is amended, 167 s -> 328 s. A new target is charged at the cost
  table's defaults, not at its hand-timed 6 s.

## Thrashing

No: this is the subject's first round, so no finding can come from an earlier fold.
