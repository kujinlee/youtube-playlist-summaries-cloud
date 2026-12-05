# Round 2 — `build-811-t3` — coordinator

REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: build-811-t3
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: push-resolution, disposition: fix}
  - {id: R2-CX-B2, severity: BLOCKER, aim: deliverable, fix_induced: false, component: command-reader, disposition: rejected}
```

**Subject:** `git diff 162bf00b 34cddfe7`, the round-1 fold (allow-listed update shape).

- **R2-CX-B1 — fix.** With `remote.origin.pushurl` set to another repository, the allow-listed
  `git push origin HEAD:feat` still carried `replaces={11}`; git sent it elsewhere (dry run confirmed). Not
  fix-induced: the round-1 code read the remote the same way. The allow-list checked the COMMAND's shape but not
  the CLONE's configuration of where `origin` pushes. Fix: the exception also requires the effective push
  destination of `origin` (push URL after url.*.insteadOf / pushInsteadOf rewriting) to be the repository whose
  runs were queried; anything else, or a read failure, counts with empty `replaces`.
- **R2-CX-B2 — rejected.** It is a defect of the DISCARDED independent build (70522919), which is not shipping;
  the reviewed implementation counts every listed input. Recorded as evidence that the reviewed reader covers
  feeders and piped heredocs.
- **Not a finding:** `source /tmp/x` returns `[]` in both builds. The plan's P20 bound (Task 3, "text fed to a
  shell, `eval` or `source` that the line does not spell") puts it in the spec's not-seen class; Task 8's
  over-limit line is the lagging check.

**Bet (decision log, written before r2):** "r2 finds no BLOCKER in push-resolution or command-reader" — FAILED on
R2-CX-B1. The class is wider than the command's text: the clone's configuration is an input. Not thrashing (not
fix-induced).
