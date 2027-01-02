# Explain wave 5 Task 1 (backlog #1147, backlog #1150): round 2 ruling (coordinator)

REVIEW GAP: claude — alternation: round 2 is the Codex half alone.

```yaml
round: 2
fixes_nontrivial: false
subject: explain-w5-t1
halves:
  claude: gap
  codex: ran
findings:
  - id: CX2-1
    severity: Minor
    aim: instrument
    fix_induced: true
    component: the docstring of written_by_run
    disposition: fixed
    summary: "The docstring says every file under the folder is noted; the walk leaves out .git and __pycache__."
  - id: CX2-2
    severity: Minor
    aim: instrument
    fix_induced: true
    component: the docstring of written_by_run
    disposition: fixed
    summary: "The docstring says a page outside the folder has no state before the run; one that a symlinked file in the folder points to has."
```

Codex on 97d47f0a0: CONVERGED, two Minors. **Ruled: agreed, both fixed by one wording.** The docstring described the walk a second time, in its own words. It now names `_files_now`, which owns what the walk reaches, and says only what follows when a page is not reached. No line that runs changes.

**Flagged lines.** 51 of 52 "not a loosening". `9c206ee2e205` is the path with a space that master cut short, backlog #1142: intended, and ruled on its own branch.

**The bet is held:** no Blocker and no Major.

**What is left.** WAVE5_BASE has to name the commit that PR #837 becomes on master, so one more round, the Claude half, reads that change and this wording before the request is opened.

**Not run by any round:** a break of each new case by itself (the nine mutations were run), whole runs of waves 2 to 4 after the change by a reviewer (the builder ran them, all met), and Linux.

**Thrashing or prose floor?** Prose floor. Both come from round 1's fold, which wrote the docstring; round 1 itself was the first round, so nothing in it came from a fix. The cause, a second description of the walk, is taken out.
