# Round 1 — `build-811-s1b-t11` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: build-811-s1b-t11
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: post-hook, disposition: fixed}
  - {id: R1-H1, severity: HIGH, aim: deliverable, fix_induced: false, component: post-hook, disposition: fixed}
  - {id: R1-M1, severity: MEDIUM, aim: deliverable, fix_induced: false, component: post-hook, disposition: fixed}
  - {id: R1-M2, severity: MEDIUM, aim: deliverable, fix_induced: false, component: post-hook, disposition: fixed}
  - {id: R1-M3, severity: MEDIUM, aim: deliverable, fix_induced: false, component: post-hook, disposition: fixed}
  - {id: R1-M4, severity: MEDIUM, aim: deliverable, fix_induced: false, component: post-hook, disposition: fixed}
  - {id: R1-L1, severity: LOW, aim: deliverable, fix_induced: false, component: post-hook, disposition: fixed}
  - {id: R1-L2, severity: LOW, aim: deliverable, fix_induced: false, component: post-hook, disposition: fixed}
  - {id: R1-L3, severity: LOW, aim: deliverable, fix_induced: false, component: post-hook, disposition: fixed}
  - {id: R1-L4, severity: LOW, aim: deliverable, fix_induced: false, component: post-hook, disposition: fixed}
  - {id: R1-L5, severity: LOW, aim: deliverable, fix_induced: false, component: capacity-selftest, disposition: fixed}
```

Subject: `1a16a92e..cc1735c0`, two commits: Task 11 (ade1324c) and the fix for sweep-red issue #713 (cc1735c0). Halves:
`docs/reviews/claude/build-811-s1b-t11-r1-claude.md` and `docs/reviews/codex/build-811-s1b-t11-r1-codex.md`.
Claude's L6 (the brief's diff base was not an ancestor) is a brief error, not a finding: the subject's real base is 1a16a92e.

- **R1-B1** (BLOCKER in both halves, each reproduced it). A push that changes nothing, or a rejected push, leaves the remote tip
  equal to the recorded sha. That equality is read as "landed", so the hook cancels the run for the current head and nothing
  replaces it. It is also a gap in the plan: the Rule never compares a replaced run's headSha with the pushed sha.
  Fix: a run whose headSha equals the pushed sha is never a replacement. Amend the plan's Rule, add row 13 and a mutation.
  Codex also: `--dry-run` is accepted as a push, so it must not create a record.
- **R1-H1** (Codex HIGH). The PostToolUse/PostToolUseFailure registrations use `if: Bash(*push*)`. A spelling the pre-hook
  admits, such as `git pu$'\x73'h`, writes a record that no post hook ever reads. Fix: the post registrations must reach every
  command for which the pre-hook can write a record; the post hook exits cheaply when no record matches.
- **R1-M1** (Codex MEDIUM). The post hook reads stdin to EOF with no bound. Use the bounded reader the other hooks use.
- **R1-M2** (Claude M1). The worst case is about 95 s against a 60 s hook timeout, and the record is deleted before the cancel,
  so a killed hook loses the cancel with no line. Fix: the post hook's total bound stays under its timeout, and the record is
  removed only after the cancel's outcome is known (or a line says what was lost).
- **R1-M3** (Claude M2, inferred). A backgrounded push (`run_in_background`) can fire PostToolUse before the push finishes. Fix
  or bound it: at minimum the line must not claim "did not land" when it cannot know.
- **R1-M4** (Claude M3). Nobody has checked that a PostToolUseFailure hook's additionalContext reaches the session. Add it to
  Step 7's live check (plan text).
- **R1-L1..L4** (Claude L1-L4). One malformed `at` wedges every later post hook; unreadable stdin or a missing cwd is silent; a
  stale record of this call is deleted silently; a `[skip ci]` push still cancels. Fix each, or file it with a reason.
- **R1-L5** (Claude L5 and Codex's alarm note). Row 26's fixed 8 s alarm can give a false red on a loaded shard, and a timer that
  was already set is cleared rather than restored. Fix both.
