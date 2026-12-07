# Round 2 — `build-811-s1b-t11` — coordinator

REVIEW GAP: codex — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 2
fixes_nontrivial: true
subject: build-811-s1b-t11
halves:
  claude: ran
  codex: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
findings:
  - {id: R2-H1, severity: HIGH, aim: instrument, fix_induced: true, component: post-hook, disposition: fixed}
  - {id: R2-M1, severity: MEDIUM, aim: deliverable, fix_induced: false, component: post-hook, disposition: fixed}
  - {id: R2-M2, severity: MEDIUM, aim: deliverable, fix_induced: true, component: post-hook, disposition: fixed}
  - {id: R2-L1, severity: LOW, aim: deliverable, fix_induced: true, component: post-hook, disposition: fixed}
  - {id: R2-L2, severity: LOW, aim: deliverable, fix_induced: true, component: post-hook, disposition: fixed}
  - {id: R2-L3, severity: LOW, aim: deliverable, fix_induced: false, component: post-hook, disposition: fixed}
  - {id: R2-L4, severity: LOW, aim: instrument, fix_induced: true, component: post-hook, disposition: fixed}
  - {id: R2-L5, severity: LOW, aim: deliverable, fix_induced: true, component: post-hook, disposition: fixed}
```

Subject `cc1735c0..625a3c0c` (the round-1 fold). Half: `docs/reviews/claude/build-811-s1b-t11-r2-claude.md`.
Self-test 762/762. B1 holds: across 12 hook-pair probes against a bare origin, no current-head run, other-branch run
or unlanded push was cancelled.

- **R2-H1** (fold): five mutation anchors in `scripts/mutations/ci-capacity.json` no longer resolve exactly once (four
  match nothing, `gh_runs`'s `if rc != 0:` matches twice). CI's mutation check would go red.
- **R2-M1**: a head whose message carries the `skip-checks: true` trailer starts no run, yet its push cancels the
  in-flight one (P10). `_SKIP_MARKERS` knows only `[skip ci]` spellings.
- **R2-M2** (fold): the post hook on every Bash call costs ~0.4 s; a shell pre-check exiting before Python when no
  pending record exists measured 0.014 s. Needs `_drop_pending` to delete the file when the list empties.
- **R2-L1** (fold): the 47 s worst case omits `Home.of`'s three git calls; the real bound is ~77 s > 60 s. Row 19's sum omits them.
- **R2-L2** (fold): a failed final lock wait after a successful cancel prints two false lines; a long pre-hook lock
  hold makes a due cancel NOT RUN.
- **R2-L3**: runs matched by branch name only; a same-name run with another head (a fork) is cancelled (P9).
- **R2-L4** (fold): four surviving hand mutations — unreadable message records a cancel; `_needs_post` and another
  call's expired record; case-insensitive skip markers; a `PostToolUseFailure` event through `post_hook`.
- **R2-L5** (fold): `ci-capacity-post.sh`'s header still says `Bash(*push*)`.

Thrashing is not armed: round 1's findings came from the build, not a fold. Round 3 (the last fix round) reviews this fold.
