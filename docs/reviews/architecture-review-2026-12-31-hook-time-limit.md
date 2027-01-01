# Architecture review (Phase 6, very narrow): what the CI-capacity hook answers when its time runs out (`ci-capacity-948`, backlog #948, backlog #1138)

**Verdict: REDESIGN, design (b).** The answer after a time-out reads a variable of its own, `own`, False until every
counting start was found to carry its own override, and never `override`, which means two things in turn. Four changed
lines in `hook`, one case turned round, one added, one mutation entry swapped: nothing more in the nightly sweep. It
closes backlog #1138. The one limit over the whole hook stays; so do both bounds of `_known`. A later finding here is
declined unless it shows a ring after which the hook admits a command that the full reading would refuse.

**Subject:** `hook`, `_alarm_bounded`, `deadline_run`, `_override`, `_OVERRIDE_AT`, `_known` in `scripts/ci-capacity.py`
at `8348e3001` and at `0049b1342`; the rulings of rounds 3 and 4, the Codex review of round 4; backlog rows #948, #1138.
**Armed by** rounds 3 and 4, each with a finding here that the repair before had caused. **Runs:** one scratch folder
outside the repository (copies of `scripts/` at both commits and of each design, a scratch git project and `HOME`, a
stub `gh`), now deleted; macOS, Python 3.14.4. Section 2's table was RUN twice, same result; section 4's figures RUN.

## 1. The one rule, and who knows what
**A time-out may give only the answer that every completion of the work would also have given; where two completions
could differ, it refuses.** It lives in the last statement of `hook`, the only place that answers after a ring.
`_answer_of` holds the other half: with the override True it admits in every cell. So once every counting start has
its own override, every completion admits and a ring may admit too; before that, a completion may still refuse.
Yes, `override` as one variable is the cause: first "the override is written beside some trigger" (the loose scan,
which a parser crash and unread JSON need), later "every counting start has its own". The time-out reads whichever
it holds at the ring, and no code knows which. The new variable has one meaning and moves once.

## 2. The designs, on every state the reviews name
Limit 0.4 s; one heavy run in flight and room for one, so a start read in full is refused. `0049b1342` has no limit:
its column is the full answer (in the live harness, a hook that slow lets everything through at 60 s). N = one start,
no override: D in every state and design. O = starts that each have their own (one start, two starts: same answers).
X = two starts of which one has it, and an override on a read beside a start without one (same answers). A admit, D deny.

| State | cmd | `0049b1342` | (a) head | (b) | (c) | (e') |
|---|---|---|---|---|---|---|
| ring before the input is read, during or after the loose scan | O | A | D | D | D | D |
| the same three | X | D | D | D | D | D |
| **ring during the parse** | O | A | A | D | D | D |
| **ring during the parse** | **X** | **D** | **A** | **D** | **D** | **D** |
| ring after the starts are known, during the reservation, after the save, during the answer | O | A | A | A | **D** | A |
| the same four | X | D | D | D | D | D |
| parser crash, no ring | O | A | A | A | A | A |
| **parser crash, no ring** | **X** | **A** | **A** | **A** | **A** | **D** |
| unread JSON (cut short) | O and X | A | A | A | A | A |
| no fault | O / X | A / D | A / D | A / D | A / D | A / D |

- **(a) as it is.** Row 4 is backlog #1138, reproduced: a start without an override is admitted while a run is in flight.
- **(b) the smallest repair.** Differs from head in rows 3 and 4 only. In row 3 it refuses a command that the full
  reading admits: the owner runs it again, splits it, or puts it in a script file.
- **(c) a time-out always refuses.** One literal. The owner loses the override whenever GitHub is slow enough to ring
  the limit after the command was read (row 5): the very case the override exists for. Not chosen. Its way out is
  real: a script file through the real hook (`bash /tmp/x.sh`) printed nothing in 0.56 s.
- **(d) a bound on size, before the parse.** It cannot replace the alarm: slowness follows shape, not size (85 kB held
  the hook 70 s in round 3; section 4's text holds one pattern search 14 s at 100 kB). Beside the alarm it adds nothing,
  since the ring ended every slow step tried, and it would refuse a command with a long heredoc (by reading only).
- **(e') = (b), and `_override` asks ALL trigger segments instead of ANY.** It puts the parser crash under the same rule
  (row 8, a hole `0049b1342` has too). Not in this verdict: it changes an answer four rounds held. One backlog row.

## 3. The design as exact edits (`scripts/ci-capacity.py`, lines of `8348e3001`)
1. Line 3738: `override, end = False, …` becomes `override, own, end = False, False, time.monotonic() + seconds`.
2. Line 3746: `nonlocal override` becomes `nonlocal override, own`.
3. Line 3767 stays as it is (the mutation "the hook's override is ANY start's" is anchored on it). A new line after
   it, same indent: `own = override  # every counting start has its own: from here every completion admits`.
4. Lines 3791-3792: `"CANNOT", override, []` becomes `"CANNOT", own, []`; the reason ends `seconds; an override counts
   then only if every start was read with its own before the limit: run the command again, split it, or run it from a script file`.
5. The docstring: "The override holds if it was read by then." is replaced by the bound of section 5.
**Cases** (block "T5 row 17b"). `late` gets `after=False`; with True the real step runs first, then the sleep.
TURNED ROUND: "the override read before the limit rang still holds" becomes "a limit that rings before each start was
read with its own override refuses the command", on `OV gh pr create` and on `OV gh pr view 7; gh pr create` (OV =
`ALLOW_CI_OVER_CAPACITY=1`), want `("deny", True, True)` twice. ADDED: "a limit that rings after every start was read
with its own override admits, with the NOT RUN line": `late("_parsed_starts", …, after=True)` on the first command,
want `("admit", True, True)`.
**Mutations.** "b948 limit -- a rung limit forgets the override" DIES: its mutant is design (c), which lets nothing
through. In its place ONE: "b948 limit -- a rung limit reads the override of the loose scan" (`"CANNOT", own, [], f"no
answer` back to `"CANNOT", override, [], f"no answer`), answered by the turned case. Net 0 entries, 0 seconds.
**Tried.** Design (b) in a scratch copy (there as `override = own = all(…)` on one line; the two-line form of edit 3
is the same assignment and was NOT RUN): part `t5a` of the self-test, 58 of 59 pass in 87 s, and the one that fails
is the case to turn round. Through the real `--hook` process (limit 3 s, stub `gh` asleep 8 s): a start without an
override, DENY at 3.56 s; with its own, admit at 3.55 s; an override on a read beside a start, DENY at 3.55 s.

## 4. What else the alarm cannot stop: tried with a limit of 1 s
| What | Result | Real under 200 kB? |
|---|---|---|
| one long pattern search (`(a+)+b`) | ended at 1.01 s: the pattern engine lets the ring in | no |
| `_OVERRIDE_AT.search` alone, on `x="command":"y=1 ` repeated | 4.3 s at 50 kB, 14.0 s at 100 kB, 67 s at 200 kB: a FOURTH slow step, reached on a command the parser cannot read. Ended at 1.00 s by the ring; through the real hook, 60 kB: DENY at 3.58 s (limit 3 s) | covered by the limit; no bound of its own needed |
| a sleep, a wait on a lock, the join of a thread | each ended at 1.0 s | no |
| the pool of `run_all` with two calls of 4 s | ended at 1.5 s: the first ring is held, the second ends it | no |
| the join of worker threads when Python exits | the real process with an 8 s child ended at 3.55 s: the children are ended first | no |
| a finaliser that sleeps | the ring inside it is dropped with a line on stderr; the next ring, 0.5 s later, counts | no |
| work before `hook` | start plus reading the input: 0.57 s for a short command, 0.80 s for 200 kB | no: the 10 s left cover it |
| a sort (3 million strings) | 0.16 s: too quick to show anything | no |
| `_known` without `_KNOWN_GROWTH` (60 kB value read 40,000 times) | 1.59 s against 0.68 s, peak 78 MB: no long call in C appeared | not shown |

**The bounds of `_known` stay.** Without `_KNOWN_NAMES`, 8,000 leading assignments (96 kB) take over 20 s where the
bound answers in 1.6 s. The limit would catch that, but as a refusal of a command let through today: the bound is now
a speed bound, and removing it is no tightening. Each bound holds one entry; none is retired.

## 5. What stays imperfect: the bound for `hook`'s docstring
> BOUND. When the limit rings, the override counts only if every counting start had been read with its own by then;
> a ring before that refuses even a command whose every start has one. Where the starts cannot be listed at all (a
> parser crash, unread JSON), the loose scan decides: an override beside ANY trigger admits the whole command. A ring
> after the save leaves the reservation of a command that may have been refused, until its own time runs out.

Strictness, on every state tried: against `8348e3001` a strict tightening ((b) admits nowhere head does not; it
differs only by refusing in rows 3 and 4). Against `0049b1342` it admits nowhere the full answer there does not and
refuses rows 1 and 3; in the live harness that old hook, when so slow, lets every command through.

## 6. What would show this verdict wrong
A path in `answered` after line 3767 that refuses a command whose every counting start has its own override: then
`own` is set too early. Or a step in C that holds the ring past 60 s on a command under 200 kB: then (d) is needed.
**NOT RUN:** the self-test but for part `t5a`; any mutation run, so the swapped entry is from reading; `t5a` on (e');
a hung file system call; a sort or a `str.replace` long enough to hold a ring; Linux; a live session's hook; the
reviews of rounds 1 and 2 and the Claude halves, read only through the rulings of rounds 3 and 4.
