# Plan of explain wave 4, the goal tree in a new project: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w4-plan
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Blocker
    aim: deliverable
    fix_induced: true
    component: instrument tasks
    disposition: fixed
    summary: "The acceptance record must hold the CI runs of the pull request that writes it, which cannot exist yet."
  - id: CX2-2
    severity: Blocker
    aim: deliverable
    fix_induced: true
    component: instrument tasks
    disposition: fixed
    summary: "P8 (d) asks for an entry in the list of every script a cut edits; the plan leaves out backlog_status.py for cut 3."
  - id: CX2-3
    severity: Major
    aim: deliverable
    fix_induced: true
    component: instrument tasks
    disposition: fixed
    summary: "The counting rule takes a changed entry for a new one and does not ask that the named case passed."
  - id: CX2-4
    severity: Major
    aim: deliverable
    fix_induced: true
    component: default branch
    disposition: fixed
    summary: "session-state.py --done reads the local ref and works offline today; the plan says nothing is lost."
  - id: CX2-5
    severity: Major
    aim: deliverable
    fix_induced: true
    component: default branch
    disposition: fixed
    summary: "goal-tree.py --landed returns before collect, so a branch read only in collect never reaches it."
  - id: CX2-6
    severity: Major
    aim: deliverable
    fix_induced: false
    component: instrument tasks
    disposition: fixed
    summary: "A page left by an earlier run in the same clone can meet the target of the command file."
  - id: CX2-7
    severity: Major
    aim: deliverable
    fix_induced: true
    component: record file
    disposition: fixed
    summary: "Task 6 runs the mutation list before it turns round the entry that the cut makes the new behaviour."
  - id: CX2-8
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: slice map and prices
    disposition: fixed
    summary: "The mutation table says every cut merges after Task 13; the slice map says before."
  - id: CX2-9
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: default branch
    disposition: fixed
    summary: "The jobs of our CI that run these suites check out the full history, not depth 1."
```

REVIEW GAP: claude — alternation

Codex read `5d7e734f6` and says NOT CONVERGED. The coordinator checked every finding by hand against the plan, the approved spec and the code. All nine are accepted; none is refuted.

What was read: P8 (d) of the spec; `w3_mutations_rule` and `fetch_w3_mutations` of `scripts/check-explain-waves.py`; `thread_handoff` of `scripts/session-state.py`; `read_merged_log`,
`landed_report` and the dispatch of `--landed` in `scripts/goal-tree.py`; the checkouts of `ci.yml`; the wave 3 record. Not run: any command in a checkout that has no record of the remote's branch.

**One error is the coordinator's.** The round 1 ruling on CL-2 and CX-4 said that with no record and no network "nothing that works now is lost". That is true of the fetch in `collect` and false of the two
readers that never fetch. The fold wrote what the ruling said.

Rulings where a finding leaves a choice:

- **CX2-1.** Follow wave 3, whose record was written in a later pull request than the one it describes. Task 14 becomes two pull requests: 14a holds `accept_wave4`, its cases, its entries, its pins and its growth row; 14b
  comes after 14a has merged, holds the record, the spend log and the ticks, and adds no mutation entry. The record holds one line for each pull request that added an entry, 14a's among them; 14b owes none, and the
  plan says why. The run of W4-2 it names is 14a's, on a commit whose tree is the merged one, as wave 3 wrote.
- **CX2-2.** The spec is approved and is held to the letter; point 7 is withdrawn. Task 6 adds one entry to the list of `backlog_status.py`, whose edit is in that script and is caught by a case of its suite that begins
  `explain wave 4 cut 3:`; `WAVE4_CUTS` names both scripts for cut 3. The entry must break something the script does with the record or the pending set, not a line of its suite. If no such entry can be made, report
  it and do not write one that proves nothing. Correct the entry count, the seconds, the pins and the growth figures.
- **CX2-3.** Use the rule wave 3 has: the case is printed as passed by the script's own suite, was not in the base's script, each pair of a cut and a script has its own entry, and each list is longer than the base's by
  at least the number of cuts that edit the script. Reuse `w3_mutations_rule`, with the prefix and the base handed in, if that is smaller than a second rule. Negative cases: a turned-round entry, a replaced entry, a
  case that did not run.
- **CX2-4.** The rule of the branch stays: the record, then the remote, then a refusal; assuming `master` is the defect cut 5 removes. What changes is said plainly: in a clone with no record and no network, `--done` now
  prints `thread NOT CHECKED` with the repair, where today it checks. It exits as before. Our own main checkout and its worktrees have the record and are not affected. Give the lookup its own short time
  bound in this command and state it. One case for no record and no network, one for a record and no network in which the remote is not asked.
- **CX2-5.** One lookup for each entry point, not one in the program: `collect` and `landed_report` each ask once and hand the answer down. `--landed` still never fetches (the lookup writes nothing); a failed lookup
  is NOT READ with the repair, exit 2, as a failed log is today. Cases: a project on `main`, one on `master`, a record and no network, no record and no network. The builder lists every reader of
  each constant with the entry point it is reached from; `behind_line`'s own words name the branch too.
- **CX2-6.** `follow_command_file` returns each command it ran with its exit code, and the time it started. The target compares the page with that start and asks that the command the refusal named was run and
  exited 0. A negative case: a page from an earlier run and a follower that skips the rebuild.
- **CX2-7.** Turn the entry round and add the new one first, then run the short list and quote its last line.
- **CX2-8.** Every cut merges before Task 13.
- **CX2-9.** Name the depth-1 fetch as one shape a checkout can have, and say what our own CI job does: full history, made by a fetch, so probably without the record. Measure that shape too.

**Thrashing or the end of prose?** Neither yet. Eight of nine come from the round 1 fold, but round 1's own findings came from no fix, so this is the first such round. A second one in the same component would oblige an
architecture review.
