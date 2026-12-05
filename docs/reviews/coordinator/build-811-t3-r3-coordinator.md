# Round 3 — `build-811-t3` — coordinator

REVIEW GAP: codex — alternation

```yaml
round: 3
fixes_nontrivial: true
subject: build-811-t3
halves:
  claude: ran
  codex: gap
findings:
  - {id: R3-CL-B1, severity: BLOCKER, aim: deliverable, fix_induced: true, component: mutations, disposition: fix}
  - {id: R3-CL-B2, severity: BLOCKER, aim: deliverable, fix_induced: false, component: command-reader, disposition: fix}
  - {id: R3-CL-H1, severity: High, aim: deliverable, fix_induced: true, component: push-resolution, disposition: fix}
  - {id: R3-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: command-reader, disposition: fix}
  - {id: R3-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: push-resolution, disposition: deferred}
```

**Subject:** `git diff 29e8e09a a67db317`. The reviewer started on 42988fe1; the fold agent amended it to a67db317
(three docstring lines only: hooks cited as plan P20's not-seen class), the worktree was moved, and the review's head
line names a67db317.

- **R3-CL-B1 — fix.** The cd-rule cases pass whatever the rule says since the r2 fold: their `w2` has no `origin`, so
  `_sends_home` refuses first. Two manifest mutations survive all 486 cases. Give `w2` a matching origin so the cd
  rule is the only thing deciding, and see both mutations killed.
- **R3-CL-B2 — fix.** A `cd` after `|` or `||` is trusted: `echo | cd ../w2 && git push origin HEAD` claims `feat`
  replaces run 11, while bash pushes `other` from the start clone (the `cd` runs in a pipeline subshell). d1664fa2
  closed `;` only. Trust a cd only when every separator BEFORE the push, from the start of the line, is `&&`, and the cd
  is not a pipeline member.
- **R3-CL-H1 — fix** (the brief's own BLOCKER test is met: a run is replaced that should count). `_repo_key` takes
  `https://evil.com#@github.com/o/r` and the `?@` form as `github.com/o/r`; git contacts `evil.com`. Parse with a real
  URL parser and refuse any URL carrying a query, a fragment, userinfo with an `@` ambiguity, or a host that is not
  the authority git uses.
- **R3-CL-M1 — fix.** `cd sub` follows CDPATH, which the user's profile can set out of the hook's sight. Bash skips
  CDPATH for an absolute path and for one starting `./` or `../`; trust only those. A bare `cd sub` counts with
  nothing replaced (over-counting, allowed).
- **R3-CL-L1 — deferred to Task 5** (the hook): `gh` runs in the gate process's directory, and `_home` reads
  classify's `cwd`. Task 3 has no caller; the hook must pass its own cwd. Named in Task 5's brief.

**Thrashing check (dev-process Phase 6):** r2 carried no fix-induced finding, so r2→r3 is not two consecutive
fix-induced rounds. If r4 carries a fix-induced finding in push-resolution or the cd rule, Phase 6 arms.
