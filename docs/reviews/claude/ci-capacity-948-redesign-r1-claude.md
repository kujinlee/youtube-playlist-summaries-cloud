Reviewed head: 4bc4233f72eac7ed7fef5311b53ed84467aac929

Round 1 of the redesign, Claude half. Runs were on scratch copies of `scripts/` at HEAD, `8348e3001` and `0049b1342`,
with a scratch HOME, a scratch git clone and a stub `gh`. macOS, 12 cores, Python 3.14.4. OV = `ALLOW_CI_OVER_CAPACITY=1`.

## Findings

No finding changes which commands the hook lets through. All five are Minor: three on text, one on a docstring, one on a
missing case. Read literally, "a stated behaviour that does not hold" could make CL1-2, CL1-3 and CL1-4 Major. They are ranked
Minor because no admit or deny answer is wrong in any of them.

**CL1-1 (MINOR; fix this one first). `hook`, the reason after a ring (`scripts/ci-capacity.py:3797-3800`): it tells
someone whose start has NO override how to skip the gate.**
The one text goes to every ring. For a plain `gh pr create` with a run in flight and a slow GitHub, the refusal ends
"… run the command again, split it, or run it from a script file". The gate does not read script files (BOUND §5.4):
- `gh pr create`, ring during the reservation: deny, with that advice.
- `bash /tmp/x.sh`, no ring: no output at all, so let through. Same in the real `--hook` process, 0.39 s.

An agent that follows the advice starts the second heavy run with no override, no count and no reservation. The architecture
review meant the advice for an overridden command (section 2, design (b)). Smallest fix: drop "or run it from a script file",
or say it only when the loose scan found an override (`override` true, `own` false).

**CL1-2 (MINOR). Same text: "run the command again" does not help after a ring that follows the save.**
Nothing in flight, room for one, `gh pr create`, ring just after `_save`: deny. The same command 60 s later, no ring:
`REFUSED — 1 of 1 heavy runs in flight: reservation 59a8d9e24f021e68 held by w (pr-create), 60s old: release it with …`.
The refused command's own reservation blocks it for up to 600 s. The docstring states the leftover; the refusal does not.
The second refusal does name `--release`, so there is a way out. Smallest fix: add "a reservation of this command may
remain; the next refusal names it".

**CL1-3 (MINOR). The same reason is also printed on an ADMIT and on a refusal of an overridden command, and is wrong there.**
- `OV gh pr create`, ring after the save: admitted with "the command could not be read (… run the command again, split it, or
  run it from a script file) … Admitted because ALLOW_CI_OVER_CAPACITY=1 was used; no reservation was written." The command
  had been read. A reservation HAD been written (the file held one `pr-create` row). The advice to run it again is
  new in this change and goes to a command that is about to run.
- `OV gh pr create`, ring during the parse: refused, ending "Refused; prefix ALLOW_CI_OVER_CAPACITY=1 to proceed", which the
  command already has.

The "could not be read" and "no reservation was written" parts were already there at `8348e3001`. Smallest fix: give the
advice only when `own` is False, and say "a reservation may remain" on a ring.

**CL1-4 (MINOR). `hook`'s docstring contradicts itself, and one sentence of the BOUND is too narrow.**
- Line 3728, "the override is read FIRST, so no failure after it can lose it": a ring after that read and before the starts are
  listed now loses it. The turned case asserts exactly that. The BOUND is right; this older sentence is not.
- "an override beside ANY trigger admits the whole command" (parser crash, unread JSON): it need not be beside a trigger. With
  `_parse` made to raise, `OV echo hi; gh pr create` is admitted; cut-short JSON with the same text is admitted too. Both
  happen at `0049b1342` as well, so only the sentence is wrong. `_override` falls back to `_OVERRIDE_AT`, which asks for no trigger.
- "A ring after the save leaves the reservation of a command that was refused" and the BOUND's "may have been refused" say the
  same thing twice, and the first is untrue for an overridden command.

Smallest fix: "no failure but a ring (BOUND)"; "an override before ANY command"; delete one of the two sentences.

**CL1-5 (MINOR). No case holds `own` for a mixed command once its starts are read.**
Mutant `own = any(s.override for s in counting)`: part `t5a` passes 60/60, rc 0. That mutant is backlog #1138 again, at a
later ring: `OV gh pr create; gh pr ready 7` would be admitted by a ring in the reservation. HEAD itself is right (see A).
The turned case rings before this line, and the added case has one start only. Smallest fix: make the added case a pair, the
second being `late("reserve_command", "OV gh pr create; gh pr ready 7", 2)`, wanting deny.

## Held

**A.** Not refuted. A tracer raised the ring exception before sampled line events of the module, from the first line of
`answered` to its last 61, on 43 commands at limits 1 and 5: about 16,800 rings. They include one start, two starts with one
override in either order, an override on a read or an `echo` beside a start, `bash -c`, heredocs, loops, subshells, `$( … )`,
`xargs`, `env`, an unclosed quote. Rings that admitted a command the full reading refuses: 0. In the real `--hook` process
(limit cut to 3 s, stub `gh` asleep 8 s): `gh pr create` deny; `OV gh pr create` admit; `OV gh pr create; gh pr ready 7` deny;
`OV gh pr view 7; gh pr create` deny.

**B.** Held, by reading and by the runs of A. After `own = override` with True, `override` is not assigned again and `starts`
stays "some". ADMIT gives `_admit`; REFUSE and CANNOT with the override True give `_admit`; the last net passes the same
`override`. A start that counts only under the lock can make `_outcome` say REFUSE, and `_answer_of` still admits. `bash -c`
with the override outside is one counting start with its own; with it inside, the start counts without one, `own` stays False,
and the full reading refuses too. A script file has no trigger and never reaches the line.

**C.** Held. 43 commands at limits 1, 2 and 5 (129 answers), reservation ids normalised: no difference between `8348e3001` and HEAD.

**D.** The time limit is named and true, and "an override counts then only if …" is true. The rest: CL1-1 to CL1-4.

**E.** Held. The turned case: a ring too early also denies, so a slow machine cannot turn it red; it could only miss
its mutant if reading the override took over 0.4 s. The added case could go red on a slow machine if `hook` needed over 2 s
to reach `reserve_command`: measured 0.085 to 0.105 s with 32 busy processes on 12 cores, about 19 times under. Slowing
`reserve_command` instead of the parse is right: the ring still comes after the assignment, and at the step where a ring
is likely in real use (GitHub, the lock).

**F.** Held. Each mutant run through part `t5a`:

| Mutant | Result |
|---|---|
| the swapped entry (`own` back to `override`) | 59/60, red only in the case it names |
| the removed entry (`own` to `False`) | 59/60, red only in the added case, so the behaviour is still held by a case, though by no manifest entry |
| `own = True` | 59/60, red in the case that rings while the reservation is written |
| `own = any(…)` | 60/60, survives: CL1-5 |

HEAD: 60/60. `check-plan-code.py --anchors .`: every anchor resolves once and the counts equal their pins. Against
`0049b1342` one other entry is gone, `-X GET is accepted by proof (a)`: that is now intended behaviour. `gh api -X GET …` passes
and `gh api -X POST …` is still refused.

**G.** None of the 22 flagged lines is a loosening.

| Place (line at `0049b1342`) | What it lets through now |
|---|---|
| module docstring 69; `hook` docstring 3469; `post_hook` docstring 3781 | nothing: text only |
| `deadline_run` 389-395 | nothing: a failed start and a passed deadline are still CannotRun; any other exception now kills the child too and is raised again |
| `hook` signature 3465-3466 | nothing: a call's deadline is now the smaller of 40 s and what is left of the limit |
| `hook` body 3470, 3471, 3473 | nothing: the same three lines, moved into `answered`. The non-Bash and no-trigger exits are unchanged |
| `_alarm_bounded` 4064-4074 | nothing: a ring held back while a child starts or ends rings again 0.5 s later, and a ring admits only when `own` is True |
| self-test helper `hk` 7248, 7250; `import threading` 7501 | nothing: test code and an import |

No line lets through a command that can start a run and that `0049b1342` refuses.

## Not checked

- The full self-test: only part `t5a` was run, for HEAD and each mutant. CL1-5's mutant was not run against `t5b`.
- Linux and CI's runners; the figures in E are from this Mac.
- A ring inside a C call, and a ring while worker threads run: the tracer runs `run_all` in one thread. The real process
  covers only the sleeping `gh`.
- Every single line event: long runs were sampled (120 to 250 rings for each command and limit).
- The rest of the branch, beyond the flagged lines and the missing mutation entries.

## Loosening answers
LOOSENING-CHECK 535887668e55: not a loosening
LOOSENING-CHECK 42d78c42a698: not a loosening
LOOSENING-CHECK 46dbe2cc123c: not a loosening
LOOSENING-CHECK dc775836412c: not a loosening
LOOSENING-CHECK e3ee778b206b: not a loosening
LOOSENING-CHECK 0173ad5eb8cf: not a loosening
LOOSENING-CHECK ce3a3674db63: not a loosening
LOOSENING-CHECK 28c10c99c678: not a loosening
LOOSENING-CHECK 54e18fa63539: not a loosening
LOOSENING-CHECK e4b39f603c51: not a loosening
LOOSENING-CHECK 892d03cc82d0: not a loosening
LOOSENING-CHECK 8bfa26a95b45: not a loosening
LOOSENING-CHECK 857a81ca3c3c: not a loosening
LOOSENING-CHECK 25f6a3b99e17: not a loosening
LOOSENING-CHECK 096ab173916c: not a loosening
LOOSENING-CHECK 20bca5527f13: not a loosening
LOOSENING-CHECK b1cfd10161e2: not a loosening
LOOSENING-CHECK 1502670b3b3b: not a loosening
LOOSENING-CHECK 398509008a10: not a loosening
LOOSENING-CHECK e0549f985c41: not a loosening
LOOSENING-CHECK 83725e2081e9: not a loosening
LOOSENING-CHECK a62bbd84ed3e: not a loosening

VERDICT: CONVERGED
