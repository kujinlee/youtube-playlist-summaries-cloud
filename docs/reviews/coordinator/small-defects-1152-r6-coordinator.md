# Three small defects (backlog #1152, backlog #1151, backlog #1053): round 6 ruling (coordinator)

REVIEW GAP: codex — alternation: round 6 is the Claude half alone.

```yaml
round: 6
fixes_nontrivial: false
subject: small-defects-1152
halves:
  claude: ran
  codex: gap
findings:
  - id: CL6-1
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the self-test of transcript_browser.py
    disposition: filed
    summary: "The comment above case P20 says the child may start a call in its first second; with the shorter wait it is the first 4 s."
```

Claude on 19ce7240c: CONVERGED, one Minor. **Ruled: agreed, and filed** under the round cap as the third part of backlog #1153. No code changes after the review.

**What the round was for.** CI run 53195952265 was red in shard 141: two mutations of `scripts/transcript_browser.py` ran past the 600 s a mutated suite is given and were NOT CHECKED. Each makes every ended pass spend the whole of KILL_DRAIN on Linux, and the cases of backlog #1060 added passes. The self-test now uses 2 s for it; the program keeps 5 s.

**Measured, in Linux (Docker, Python 3.12), with the mutation "`end_pass` does not ask /proc":**

| Tree | Seconds | Limit |
|---|---|---|
| master, 715073fac | 549 | 600 |
| this branch before the fix | 637 | 600 |
| this branch with the fix | 300 | 600 |

The same cases are red before and after the fix. Ten cases that need node did not run in that image; CI runs them. All 15 mutations of `end_pass`, `read_pass` and what they call were run on macOS with the fix: each is red through the case it names. The other mutation of the two named ones was not timed in Linux.

**How the review was filed.** The reviewer's last command, which was to write its file, never ran: the agent was stopped. The coordinator took the text from that command and wrote it without a change.

**The bet is held:** no finding above Minor.

**Thrashing or prose floor?** Prose floor: the one finding is a comment.
