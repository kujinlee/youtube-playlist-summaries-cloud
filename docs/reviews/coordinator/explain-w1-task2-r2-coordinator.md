# Round 2 — `explain-w1-task2` — coordinator — CONVERGED (Claude); folded

Subject: plan Task 2 of `docs/superpowers/plans/2026-11-29-explain-plugin-wave-1.md` (backlog #762). The reviewed
head is `bda267c9` (draft PR #666, branch `explain-w1-s2-serve-copy`), mainly the round-1 fold. The fold sits on top of
`8fa8dae9` as `ef0b1034` (code, cases, mutations, pins) and `47dbe3e2` (the sweep-growth row).

The two halves:
- Claude: `docs/reviews/claude/explain-w1-task2-r2-claude.md`. 1 MINOR, 1 NIT. CONVERGED.
- Codex: REVIEW GAP: codex — alternation. Rounds alternate from round 2; the Codex half owes round 3.

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w1-task2
halves:
  claude: ran
  codex: "REVIEW GAP: codex — alternation"
findings:
  - {id: m1, severity: Medium, aim: deliverable, fix_induced: true, component: runner-server-load, disposition: fixed}
  - {id: n1, severity: Low, aim: deliverable, fix_induced: true, component: runner-server-load, disposition: fixed}
```

**m1 — Claude MINOR 1, a stop signal during the server load was swallowed as "did not load". Fixed.**

Round 1's lazy-load guard (CM1's fix) caught `(Exception, SystemExit)`, and `_on_signal` raises `SystemExit(128 +
signum)`. So a SIGTERM that landed while `_bind_server()` ran was printed as a failed load, with rc 2 under `--all` and
rc 0 under `--hook`. origin/master exits 143. Fix-induced: round 1's guard introduced it.

The fix:
- `_on_signal` raises `_Stopped`, a private `SystemExit` subclass, so every other consumer of its exit is unchanged.
- `main` re-raises `_Stopped` ahead of the load guard. The guard still names any other `Exception` or `SystemExit`,
  so every round-1 case stays green.

The case was written first: a copy of the runner beside a server that writes a marker and sleeps, signalled with
SIGTERM once the marker exists, under `--all` and `--hook`. On `8fa8dae9` it was red for the reason its name claims
(got rc 2 and rc 0, both with "did not load"). On the fold it is green (127/127).

A new mutation removes the re-raise. On a `git archive HEAD` copy of `47dbe3e2` it is killed by the new case alone
(125/126; the archive runs one case fewer, as round 2 noted). The existing review r1 X3 mutation's anchor named
`raise SystemExit(128 + signum)`, so it moved to `_Stopped`. It is still killed by its own X3 case alone.

**n1 — Claude NIT 1, eight `MOVED` names bound but never read. Fixed.**

An AST scan confirmed that none of `GIT_DRAIN`, `GIT_GRACE`, `LOCK_FILE`, `REPO_VARS`, `SERVE_COPY_LOCK_WAIT`, `SHA`,
`_inside_suite_tmp` and `_stop_git` has a `Load` in the runner. The suite reaches `GIT_GRACE` and `GIT_DRAIN` only as
`_server()` attributes. All eight are dropped from `MOVED`, with a note that server constants are read through
`_server()`. Fix-induced: round 1's binding list introduced them. No mutation anchored on the tuple.

**Pins and checks on the fold.** regen-pages.py 126 -> 127 cases; regen-pages.json 60 -> 61 mutations; one 12 s row
in `scripts/sweep-growth.jsonl`. explainer-serve.py 360/360. The all-manifest anchor resolve: 7036 edits, 0 bad.
