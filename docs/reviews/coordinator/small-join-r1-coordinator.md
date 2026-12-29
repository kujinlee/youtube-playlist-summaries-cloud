# Join of six small harness fixes (backlog #1088, #1092, #1099, #1103, #1041, #1049): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-join
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: .claude/hooks/block-implementation-before-plan-gate.sh
    disposition: fixed
    summary: "The advised import command exits 0 when python3 only prints a line of its own, so the advice misleads for an unknown answer."
  - id: CX-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: .claude/hooks/block-implementation-before-plan-gate.sh
    disposition: fixed
    summary: "The same line, found by Codex; its second half, a python3 that answers UNREADABLE for valid JSON, is declined in the text."
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: docs/backlog.md
    disposition: fixed
    summary: "Row 1092 says the four pages read all their options with home_path; --record-agenda of goal-tree.py does not."
```

FOLD: coordinator — each finding names its exact text, and no logic changes.

Both halves read `6064cf087`. Claude: CONVERGED. Codex: NOT CONVERGED, with one Minor. Both found every merge complete, and the
ten self-tests, the anchors and the growth check green.

**CL-1 and CX-1 are one fault, and are fixed with one line.** The gate refuses rightly in every case. Its advice now says that
the command must exit 0 and print nothing, which is false for a python3 that prints a line of its own.

**CX-1, the part declined.** A python3 that prints `UNREADABLE` for valid JSON, or answers wrongly only to the hook's own program,
is a stand-in written for the probe. No interpreter does that, and a message that covers it would tell a reader less.

**CL-2, fixed.** The row now says which options are meant. The remaining option is filed as backlog #1109.

Codex notes that commit `fd08e51aa` changes review records only and that the hook's last edit is `66c56b261`. Right: the prompt
named the wrong commit; both halves read the hook as it is.

Round 2 is Codex alone, on this fold.

**NOT RUN:** Linux and CI; this pull request's CI is the first run there.
