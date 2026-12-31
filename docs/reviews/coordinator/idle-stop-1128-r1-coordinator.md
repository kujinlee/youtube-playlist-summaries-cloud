# Backlog #1128, the Stop hook keeps time for the heartbeats: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: idle-stop-1128
halves:
  claude: ran
  codex: ran
findings:
  - id: CL-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the refusal's text
    disposition: fixed
    summary: "Over an unread ledger the refusal says that no watchdog excuses it, and then that a running watchdog is enough to end the turn."
  - id: CL-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the refusal's text
    disposition: fixed
    summary: "The advice to end the turn is given for a builder without a worktree, which no watchdog can watch."
  - id: CX-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the refusal's text
    disposition: fixed
    summary: "The same two contradictions as CL-1 and CL-2, and over an unread ledger with no readable builder the unread heartbeats are not named."
  - id: CL-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the refusal's text
    disposition: fixed
    summary: "A builder the ledger pass did not reach is said to have changes and no watchdog. Neither was seen."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the ledger pass's shorter time
    disposition: declined
    summary: "A clean quiet entry reached between 3.5 and 4 s is now refused where it was let through. This is the cost of the reserve; the message about it becomes true with CL-3."
  - id: CL-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the heartbeat reader
    disposition: fixed
    summary: "A heartbeat folder that is there and cannot be listed still gives the message that nobody watches."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the heartbeat reader
    disposition: fixed
    summary: "The same as CL-4, also for one heartbeat file that cannot be read."
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the stop decision
    disposition: declined
    summary: "Unread heartbeats let a stop through when the ledger was read whole and holds no builder in flight. Then nothing needs a watchdog, and the stop is right."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the heartbeat reader
    disposition: declined
    summary: "One directory listing already begun can run past the ledger pass's end. The measured worst one is 0.36 s, inside the reserve; it is stated as a bound."
  - id: CL-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the two docstrings
    disposition: fixed
    summary: "Three texts still give the ledger pass the whole 4 s."
  - id: CX-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the two docstrings
    disposition: fixed
    summary: "The same stale texts as CL-5, and a comment that speaks of 2 s of slack."
  - id: CL-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the refusal's text
    disposition: fixed
    summary: "The advice to repair a line is given when no line was unreadable, for example when the main checkout was not found in time."
```

Both halves ran on `4201b8267`: NOT CONVERGED. The timing change holds in both readings, and no stop that must be refused is let through. What is wrong is what the refusal says: the row's own defect, something not read reported as something seen, is still there in four other places.

**Fixed together, in `watch_message` (CL-1, CL-2, CL-3, CL-6, CX-5).** One rule for the text: each thing the hook knows or does not know is one sentence of its own, with its own remedy. The parts are: builders seen in flight, builders NOT MEASURED (with the reason the ledger pass already returns), builders without a worktree, an unread ledger, unread heartbeats. The advice to end the turn because a watchdog runs is given only when unread heartbeats are the ONLY obstacle.

**Fixed in `fresh_watches` (CL-4, CX-2).** A folder that does not exist is no cover, as before. A folder that exists and cannot be listed is CANNOT RUN with the reason. A single heartbeat file that is there and cannot be opened for a permission or an input error is NOT READ too when no other heartbeat settles the matter; if that needs more than a small change, the docstring names it as a bound and the promise is narrowed to match.

**Fixed in the docstrings (CL-5, CX-6).** 3.5 s for the pass, 4 s for the pass and the heartbeats, said once in each file. CX-6's other remark, that the new cases use a real git folder and a real lock, is not a defect: they are fixtures of their own, under the injected clock.

**Declined, CX-1.** The heartbeats answer one question: is each builder in flight watched? With a ledger read whole and no builder in flight there is no such question. Refusing there would refuse stops that are right today, which this row must not do.

**Declined, CX-4.** True and accepted. Time kept for the heartbeats has to come from the ledger pass, since the hook's total must not grow. The measured pass takes 1.7 to 2.0 s at load 13, and a pass that reaches 3.5 s was near the old end too. The stop is refused once, and the message will name the entry as NOT MEASURED. The docstring says it.

**Declined, CX-3.** A listing cannot be interrupted from Python, and a process of its own for each walk costs more than it protects. The largest measured listing, 200,000 entries, takes 0.36 s, under the 0.5 s kept. The total bound of the hook also keeps the harness's own 10 s behind it. The docstring names the bound.

**Loosening.** Both halves: not a loosening. Agreed: more is refused than before, never less.
