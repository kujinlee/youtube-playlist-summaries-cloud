# Backlog #1099 and #1092, a self-test that left a process behind, and the tilde in --out: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-1099
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: _task2_cases grandchild
    disposition: declined
    summary: "The launcher is replaced for the whole process, so another thread that starts a child in that window would get the pipe ends."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: _task2_cases grandchild
    disposition: declined
    summary: "The two readiness bytes do not show that the grandchild was still alive when the deadline came."
  - id: CX-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: gen-goals-page _at_home
    disposition: fixed
    summary: "With the fix taken out, the goals case writes a literal ~ path relative to the folder the suite was started in."
  - id: CX-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: _task2_cases grandchild
    disposition: declined
    summary: "End-of-file shows that the process ended, not that its table entry is gone."
```

Both halves read `637c480e7`. Codex: NOT CONVERGED, two Majors. Claude: converged, no finding, after stopping the case 503
times at random moments with no process left. The two Majors were traced in the code before this ruling.

**CX-1, declined.** No thread is alive while the case runs. The suite starts each part as a process of its own, part `t12`
runs its cases one after the other, and nothing in it before this case starts a thread. The older case replaced
`subprocess.Popen` in the same way. The reproduction adds the other thread itself.

**CX-2, declined.** The probe changed the fixture so that the grandchild exits by itself. In the case as written the
grandchild ends in three ways only: it is killed, `life` closes, or 300 s pass. `life` closes after `dead` is read, and the
waits before that are bounded below 300 s. With the group kill taken out the Claude half saw exactly this case go red.

**CX-3, fixed.** Both runs of the goals case now start in a folder inside the fixture, as the goal-tree case does.

**CX-4, declined.** The architecture review chose end-of-file on purpose. A process that was killed and waits to be reaped
by init is not one the case left behind, and when init reaps it is not the gate's doing. That is the loosening id 060b3c7155ec.

**FOLD: coordinator —** CX-3 names the exact fix, and it is two lines in one case.

**NOT RUN:** anything on Linux; this pull request's CI is the first run there.
