# Review tools (backlog #884, #885, #908, #930, #932, #934): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: build-review-lows-1224
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: Medium
    aim: deliverable
    fix_induced: false
    component: git-words
    disposition: fixed
    summary: "a failed git command's longer words can show a user name and token held in a remote address"
  - id: CL-1
    severity: Low
    aim: deliverable
    fix_induced: false
    component: sweep-text
    disposition: fixed
    summary: "the Bounds text says no watchdog leaves a heartbeat with no lock, and a sweep whose unlink failed does"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: tool-list-text
    disposition: fixed
    summary: "the advice says no session lists the names, and the list supports that for one session only"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: other-suites
    disposition: declined
    summary: "three other suites fail when the interpreter's path holds a space; declined in this change and filed as backlog #1053"
```

The Claude half passed all six suites (284, 193, 252, 248, 170, 366). The Codex half passed four and did not see the end
of batch-ci and check-publishability; the Claude half ran both. Round 1, so no finding is fix-caused.

**CX-1: Medium, not High.** The Claude half made a real `git fetch` of an address with a token fail, and git 2.49.0
printed neither the name nor the token. So git's own words are clean here. But the words shown can also be a hook's or a
remote's, other git versions were not tried, and the change made the text six times longer. The repair is one
substitution in the one place that prints the words, so it is made.

**What the fold must do.**

1. `batch-ci.py`: whatever `_git` shows has the user part of every address removed (`scheme://user:secret@host` and
   `scheme://token@host`), before the cut, so that a cut cannot split an address and leave its secret. The same function
   serves `_gh_json` and every other place in the file that prints a child's words. An address with no user part, and an
   `@` in a path or a branch name, stay as they are.
2. `sweep_beats`: the Bounds text names the exception.
3. `age_lines`: the advice gives only the reason that holds.
4. Backlog #1052 joins this branch, because this branch holds the wrapper: `codex-review.py` passes the reasoning effort
   to `codex exec` itself, and the filed review's first line and the verdict record which effort was asked for.

**CL-3** is the same defect in files this change does not touch: filed as backlog #1053.

**Loosening.** All six flagged lines were answered "not a loosening", and the Claude half compared the old and new
review recorder over 60,000 inputs with no difference in verdict or exit code.
