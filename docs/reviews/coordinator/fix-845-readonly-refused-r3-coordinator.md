# Round 3 — `fix-845-readonly-refused` — coordinator — Claude only (alternation); CONVERGED

```yaml
round: 3
fixes_nontrivial: false
subject: fix-845-readonly-refused
component: ci-capacity
fix_induced: true
halves:
  codex: gap
  claude: ran
findings:
  - id: R3-CL-L1
    severity: LOW
    disposition: file
  - id: R3-CL-L2
    severity: LOW
    disposition: file
  - id: R3-CL-L3
    severity: LOW
    disposition: file
  - id: R3-CL-L4
    severity: LOW
    disposition: file
```

REVIEW GAP: codex — alternation (round 2 was the Codex half; round 3 is the Claude half).

Subject `cca2db44`. Review: `docs/reviews/claude/fix-845-readonly-refused-r3-claude.md` (CONVERGED, 4 LOW).

Round 3 is the last round before the cap, so its four LOWs are FILED rather than folded. They go in as one backlog row in the next docs batch:
- **L1:** the r2 bound case's name claims more than the case asserts.
- **L2:** no mutation targets that case.
- **L3:** `awk ... -f FILE` is not refused. It is safe with macOS awk; gawk was not measured.
- **L4:** an older `_git_read` comment says "write nothing outside `.git`", which a configured hook can break.

None of the four changes what the classifier admits.

**The regrade stands.** The reviewer set out to refute the round 2 regrade of R2-CX-B1. It tried 15,960 adversarial commands at base and at head. 5,798 of them count at base and are `[]` at head, and every one of those is either an allow-listed git read or an inert reader beside a `gh` proof. None can name a program to run, change what the proof reads, or write outside `.git` by a route a bare `git status` does not already have at base. Every dangerous form still counts at head: `--upload-pack`, `git -c`, `--exec-path`, `ext::`, awk `system`, pipes, redirects, subshells, `exec`, `coproc`, and `gh workflow run`.

**The gates still pass.** Seven hand-applied mutations each turned their named case red. All 405 anchors occur exactly once, and every expect names one of the 896 cases. The gates: 896/896, sweep-growth OK, namespace OK, docs OK, ratchet OK (73 guards), and 253/253.
