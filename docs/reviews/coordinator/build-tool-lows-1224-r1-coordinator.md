# Four small tool fixes (backlog #938, #893, #927, #928): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: build-tool-lows-1224
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: Medium
    aim: deliverable
    fix_induced: false
    component: kill-after-timeout
    disposition: fixed
    summary: "a refused group kill is read as a dead group and the wait after it has no limit"
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: listing-record
    disposition: fixed
    summary: "a listing by descriptor of a directory outside the world can leave no foreign path"
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: silent-listener-case
    disposition: fixed
    summary: "the stop deadline case stays green when the stop request waits three times its deadline"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: listing-record
    disposition: fixed
    summary: "the same as CX-2, with a link followed by dot dot and a link deleted afterwards"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: kill-after-timeout
    disposition: fixed
    summary: "the same as CX-1"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: pin-history
    disposition: fixed
    summary: "the comment beside the mkt_isolate pin stops at 93"
```

Both halves ran the suites (354/354, 44/44, 449/449, 106/106, 573/573). None of the findings is fix-caused (first round).

**CX-1 and CL-3 are one defect: Medium.** Codex gave it BLOCKER, Claude MINOR. The run is still reported as timed out, and
neither half found a real way for these three commands to make a group that refuses the signal. But before the change the
call ended at its limit and now it need not, so it is fixed.

**CX-2 and CL-2 are one defect: High.** Codex gave it BLOCKER, Claude MINOR. The rows' purpose is that a listing outside
the world is seen. The inputs are contrived and no real run is known to do this.

**CL-1: High, accepted.** The case lost the property in its name.

**What the fold must do.**

1. After the kill, in `run`, `floor` and `held_open`: every wait and every read has a limit. A group that is still alive
   after it is reported as such, in words, and never as a normal end. The comments say that a refused signal can mean
   dead or not ours. A descendant that left the group and holds the pipes falls under the same limit. If the three need
   the same lines, say in the report why they are or are not shared; do not build a new module for it.
2. A listing is recorded by the directory it REACHED, resolved when it happens: a path by its real path (links resolved
   before dot dot), a descriptor by the path the system gives for it (`F_GETPATH` on macOS, `/proc/self/fd` on Linux). A
   descriptor whose path cannot be read is recorded so that the leak check counts it as foreign, never dropped. An
   argument that listdir itself accepts must not raise from the hook. The four inputs of CL-2 and the one of CX-2 become
   cases. The comment and the docstring then say only what is true.
   **Declined in it:** the same two weaknesses in the recording of `open`, which are older than this change. The
   docstring names them.
3. The silent listener case requires exactly ONE connection. **Declined:** catching a bare sleep. Backlog #928 asks for
   cases that a frozen machine cannot turn red, and an upper clock limit is what it removes. The case's comment says so.
4. The pin's comment gets its step.

**On the loosening answers.** The model-clock answers (six of them) and the five second bound are the intended change of
backlog #928. The one real loss among them is CL-1. The audit reader accepting `list` events is the intended change of
backlog #893: master wrote no such event.
