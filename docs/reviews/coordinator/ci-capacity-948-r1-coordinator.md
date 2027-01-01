# CI capacity hook: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: ci-capacity-948
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: how long the hook reads a long command
    disposition: fixed
    summary: "A command of 123 kB of assignments outruns the 60 seconds of the hook, so no refusal is given."
  - id: CL1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the list of reads still refused
    disposition: fixed
    summary: "A repository named after the subcommand of a read is still refused, and the list of such refusals leaves it out."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: how long the hook reads a long command
    disposition: fixed
    summary: "The same slowness as CX1-1, measured on the rule alone."
```

Codex on b3f7272e8: NOT CONVERGED. Claude: CONVERGED, with two Minors. Neither found a start that is newly let through at an ordinary size.

**CX1-1 and CL1-2, fixed** in f9759d3b3. Three places read the whole text again for each part. The rule on known names now looks at the first 64 leading assignments and takes no value whose copies would add over a million characters; past either bound a name is unknown, which is the strict answer. The rule that compares the text with its parts walks it once. The input of Codex takes 6.09 s, the slowest of the shapes tried 16.59 s, on a loaded Mac, against 60 s.

**CL1-1, fixed** in a05acd5d2. A read may name its repository after the subcommand, as a plain literal that is not empty and starts with no hyphen. The commands that write (`pr merge`, `run cancel`, `api`) and `repo view` keep the old rule. What is still refused without need is now in the list.

The coordinator read the whole diff of the repair: each new bound ends in the strict answer, and the one new way through is the repository flag of a read.
