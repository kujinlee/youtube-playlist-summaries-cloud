# Backlog #823 slice 1 and #824 (one runner for a suite split into parts): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: suite-parts-823
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: suite-parts-protocol
    disposition: folded
    summary: "bytes with no newline after the summary are never looked at, so the run can be green (also CL-4 input 1)"
  - id: CX-2
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: suite-parts-protocol
    disposition: folded
    summary: "a negative NOT RUN count in a summary is accepted"
  - id: CX-3
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-protocol
    disposition: folded
    summary: "a red record after the summary is not relayed, so the run exits 2 without naming the case"
  - id: CX-4
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-cleanup
    disposition: folded
    summary: "with SIGCHLD ignored a grandchild outlives the call (also CL-5 input 1): refused before anything starts"
  - id: CX-5
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-cleanup
    disposition: folded
    summary: "an error between the start of a process and its record leaves it alive (also CL-5 input 2)"
  - id: CX-6
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-cleanup
    disposition: declined
    summary: "signal 0 is sent to a group number after its leader was reaped: it delivers nothing, so it is a stated bound"
  - id: CX-7
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-deadline
    disposition: folded
    summary: "the deadline is not looked at between records (also CL-6); one call of record is a stated bound"
  - id: CX-8
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-platform
    disposition: folded
    summary: "without os.waitid the caller shows a red case and not CANNOT RUN (also CL-7)"
  - id: CX-9
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-protocol
    disposition: declined
    summary: "a detail with a line break prints two FAIL lines, exactly as the same record does in a suite that is not split"
  - id: CL-1
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-cases
    disposition: folded
    summary: "two mutants cannot end inside the sweep's own limit, and the costs of the slow ones are priced too low"
  - id: CL-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-protocol
    disposition: folded
    summary: "an exception in a part's suite body is CANNOT RUN and not the red case it is"
  - id: CL-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-callers
    disposition: folded
    summary: "cases a part reports as NOT RUN are dropped by ci-capacity"
  - id: CL-4
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-protocol
    disposition: folded
    summary: "input 1 is CX-1; input 2, a grandchild that writes after its leader exited, becomes a stated bound"
  - id: CL-5
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-cleanup
    disposition: folded
    summary: "the two inputs of CX-4 and CX-5"
  - id: CL-6
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-deadline
    disposition: folded
    summary: "the cause of CX-7, with 20 rounds of 64 KiB between two looks at the clock"
  - id: CL-7
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-platform
    disposition: folded
    summary: "the same as CX-8"
  - id: CL-8
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-cases
    disposition: folded
    summary: "four edits keep the suite green and six cases have no mutation aimed at them"
```

Neither half converged. Both blockers are false greens, so they are fixed whoever could send such a part today.

**What to do, one point each. Keep each small; if one needs a new mechanism, stop and report it.**

1. **CX-1, CL-4.1.** Bytes left in the buffer when a part is judged make its result unusable, with the words the class
   already uses for something unreadable. Drive a cut line after a summary and a complete red record without its newline.
2. **CX-2.** `_message` accepts no negative number in a summary (`total` included). Drive each of the four positions.
3. **CX-3.** A well-formed case after the summary is relayed AND makes the part a problem. A red one therefore gives
   exit 1 with its name. A second summary stays a problem.
4. **CX-4, CL-5.1.** `run_parts` starts nothing when SIGCHLD is ignored in this process: one problem says so. This removes
   the state both halves reached, and no signal is ever sent to a number the kernel may have given away. Keep the
   `ChildProcessError` branch (something else in the process can reap a child) and state that bound.
5. **CX-5, CL-5.2.** Nothing that can raise runs between the start of a process and its entry in the list `_end` reads:
   build the `_Part` first, without its process, then set the process on it. An interrupt between `Popen` returning and
   that assignment is a stated bound: the part ends itself when its starter does.
6. **CX-7, CL-6.** The deadline is looked at between records, so what is not yet relayed when it passes is not relayed and
   the part is a problem. A red case already relayed keeps its exit 1. One call of `record` that never returns is a
   stated bound: it is the caller's own function on the caller's own thread. Do not add a thread or an alarm.
7. **CX-8, CL-7.** Without `os.waitid`, `run_parts` starts nothing and returns a problem that names the call and the Python
   version, so ci-capacity exits 2. `suite_parts.py --self-test` prints CANNOT RUN with the same words and exits 2.
   4 and 7 are the same shape, a condition asked once before anything is started: one function, two reasons.
8. **CL-1.** Every mutant ends inside `suite_limit`. Shorten the default deadline `drive` uses and the last try of case 5
   so that the control is no less certain on a loaded machine (say how you judged that), or use the suite's early stop if it
   fits without new machinery. Time each mutant that took over 30 s ALONE afterwards, and correct the price in
   `sweep-costs.json` and the seconds in `sweep-growth.jsonl` (this branch's own row, not on master, so it may be rewritten).
9. **CL-2.** A part whose body raises relays that as a red case, so the run exits 1 and names the exception. The place is
   the child's side in ci-capacity, or `suite_stop` if it already has the hook; not a rule in the runner that guesses.
10. **CL-3.** ci-capacity prints how many cases were NOT RUN and exits as `fixture_git.suite_rc` says for them. Correct the
    comment in `_count_tail`.
11. **CL-8.** A case for the total with a `not_run`, one for `\\r` and `\\x85` in a part's output, one that sees the groups
    are gone when the call returns, and one mutation entry for each of cases 6, 8, 13, 14, 24 and 31. The 20 sends of
    SIGKILL: only if an honest case exists; else say in the docstring that no case binds it.
12. **CL-4.2** and **CX-6** are stated bounds in the module's own list: a record written by a descendant after its part has
    exited can be lost, and the wait for a group's end asks with signal 0, which delivers nothing, after the leader was
    reaped, so at worst it waits its 5 s for another group.

**Declined.** CX-6: as the reviewer says, no signal that does anything is sent; asking before the reaping cannot work, since a
leader that has exited still counts as a member until it is reaped. CX-9: `suite_stop` prints any detail as it is, so a suite
that is not split prints the same two lines. The runner must relay the detail unchanged; a rule for line breaks would belong to
`suite_stop`, for every suite, and no case today passes such a detail.

Not in the reviews, for the same fold: the design document named in the docstring speaks of 11 parts and there are 15. Say
"as of then" beside it in the coordinator's document only if it is read as current; do not rewrite the document.

**Thrashing or prose floor?** Neither: first round.
