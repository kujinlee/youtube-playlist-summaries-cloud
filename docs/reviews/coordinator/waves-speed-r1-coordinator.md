# Backlog #1107, the check-explain-waves self-test in four parts at once: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: waves-speed
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: run clean-up
    disposition: fixed
    summary: "Codex says BLOCKER: the clean-up kills any process whose arguments or environment contain the run folder's path, so one that only mentions it is killed. The Claude half saw the same and held it."
  - id: CX-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: whole-run total
    disposition: fixed
    summary: "Codex says MAJOR: a repeated case name beside a missing one gives a green total, a part may give no total, and a run with a problem can still print a full N/N. CL-5 of the Claude half is the first part of it."
  - id: CX-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: free_port
    disposition: fixed
    summary: "A supplied binder that is false in a truth test is ignored."
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: harness cases
    disposition: fixed
    summary: "The case on two processes and their ports binds a port it never checked."
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: PortBlock docstring
    disposition: fixed
    summary: "Seven whole runs at once is wrong: a run can hold six of the 30 blocks, so five."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: harness cases
    disposition: fixed
    summary: "A case runs parts with different totals and throws that result away."
  - id: CL-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: _self_test_part
    disposition: fixed
    summary: "A part that reports cases NOT RUN exits 0; run_parts expects 4."
```

Both halves read `5b9f72d71`. Codex: NOT CONVERGED, three findings. Claude: CONVERGED, five Minor, one of them part of CX-2.

**CX-1, fixed, and ruled Major.** I read the code: `_naming` asks whether the folder's path is a substring of a process's
arguments and environment, and `_end_run` sends SIGKILL to each hit. The path is random, so a stranger is hit only if it names the
folder itself (an editor or a `tail` opened on it), which is why it is not a BLOCKER. A test suite must still not kill what it
did not start. Each run gives its parts a random marker in their environment, and only a process that holds exactly that
variable with that value is the run's. The path no longer decides. What is left, a pid given out again between the look and the
signal, is made as short as the system allows and stated as a bound.

**CX-2 with CL-5, fixed, and ruled Minor.** The undivided suite compared a count too, so nothing is lost by the change. A
repeated name is now a problem, the total the docstring declares is required, and a run with a problem does not print a line that
reads as a full pass. DECLINED in it: an independent list of all 428 names. A second copy of the names would have to be edited
with every case, and the declared total with unique names already shows a case that is gone.

**CX-3, CL-1 to CL-4, fixed** as the findings say.

The fold goes to a new agent, since it changes how the run finds its own processes.

**NOT RUN by either half:** anything on Linux, a 4-CPU runner, eight suites at once, the manifest of `explainer-serve.py`.
Claude ran all 21 changed mutations: each is red by its named case, once. Unexplained: two tray runs gave 96/97 beside the
reviewer's own port test; `check-shipping-sets.py --self-test` gives 201/241 in this worktree, which has no `node_modules`, while the
builder reported 241/241. The fold settles the second.
