# Backlog #1107, the check-explain-waves self-test in four parts at once: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: waves-speed
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: run clean-up
    disposition: fixed
    summary: "Codex says BLOCKER: on macOS the environment is read out of the text ps prints, so a process that changes its arguments between two reads can be taken for the run's and killed. Fixed by deleting the search and the kill."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: run clean-up
    disposition: fixed
    summary: "On Linux any younger process of this user whose environment cannot be read makes each whole run wait 10 s and then say CANNOT RUN. Goes with the same deletion."
  - id: CX-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: whole-run total
    disposition: fixed
    summary: "Codex says MAJOR: one case passed and three NOT RUN prints 1/1 passed beside exit 4."
  - id: CX-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: _self_test_part
    disposition: fixed
    summary: "Codex says MAJOR: a group that raises outside a case is recorded as a made-up red case, so the run exits 1 where it should be 2."
  - id: CX-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: manifest
    disposition: declined
    summary: "Codex says MAJOR: two mutations turn further cases red beside the one they name. The harness allows that."
  - id: CX-6
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: free_port
    disposition: fixed
    summary: "A supplied checker that is false in a truth test is now used, where master fell back to its own."
```

REVIEW GAP: claude — alternation

Codex read `6e1ca37ed`: NOT CONVERGED, six findings. I read the code behind each one.

**CX-1 and CX-2, fixed by a REDESIGN: the search for left processes is deleted.** Both are in the clean-up that round 1's fold wrote,
and round 1's own Major was in the clean-up before it. A third way of recognising a process would be the third attempt at one
question that macOS gives no exact answer to. The question need not be asked. Master's undivided suite never looked for a process
that was left. `suite_parts` ends each part and its process group. A stand-in server in a session of its own holds the
`Lifeline`, which closes when its part ends. What stays unended is what the `Lifeline` docstring already names on master: a
SHIPPED server whose suite is killed while its case runs, and a `listener`, which ends itself after 60 s. So the marker, its
environment variable, `_marked`, `_marked_linux`, `_ps`, `_ps_environ` and the signal in `_end_run` go, with their cases and
mutations; the run's temp folder is still removed. CX-1 is ruled Major, not BLOCKER: a process must rewrite its own title to
hold this run's random marker between two reads. No real one does; the probe wrote one.

**CX-3, fixed.** The last line counts the cases NOT RUN in its total and names their number.

**CX-4, fixed.** A group that raises outside a case is a problem of its part, exit 2, unless a case was red.

**CX-5, DECLINED.** `check-plan-code.py` asks that the NAMED case is red exactly once and allows other red cases beside it
(`run_mutations`: "matched N red case(s) ... must name EXACTLY ONE"). Codex saw the named case red for both. Both entries
are about code this ruling changes, so one goes and the other is proved again.

**CX-6, fixed by going back to master's expression for `answers`.** No caller needs the change, and it was not asked for by a fault
seen. `bind` keeps `is None`, as round 1 ruled.

The first Linux run lacked `node`, `ps` and `lsof`; a second with all three was running when this was written. The fold gives its
own Linux result.

**Thrashing?** One round with findings its predecessor's fix caused, so the gate is not armed. The deletion is the answer to it all the same.
