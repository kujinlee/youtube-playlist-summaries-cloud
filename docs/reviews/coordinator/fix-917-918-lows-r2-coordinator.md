# Round 2 — `fix-917-918-lows` — coordinator — Claude CONVERGED on the round 1 fold; Codex did not finish

```yaml
round: 2
fixes_nontrivial: false
subject: fix-917-918-lows
halves:
  claude: ran
  codex: gap
findings:
  - {id: CL2-L1, severity: Low, aim: deliverable, fix_induced: false, component: kill-group, disposition: fixed}
```

REVIEW GAP: codex — Codex unavailable: twice stopped after about 80 s without answering the flagged lines; a Claude adversarial review ran in its place (house fallback)

**Subject:** `7ac868cb5`. Review: `docs/reviews/claude/fix-917-918-lows-r2-claude.md`. It ran the fold against inputs on macOS and in
Linux: a SIGTERM-ignoring leader and helper, a leader that exits while a helper holds the pipes and a fork storm all give "did not
finish" with nothing left alive; a real permission error gives "may still be running" where master crashed; a cut character, a wrong
count and a bad byte each get the right verdict; every incomplete or non-UTF-8 seed is refused naming the newest page. Two hand
mutations (the readiness handshake, a permission error counted as gone) each turned cases red. Self-tests: 103, 317, 190, 176, 103
and 534, all passed. On the inputs it tried, `mkt_isolate` is stricter than master.

**CL2-L1 — FILED as backlog #939.** The comment at `scripts/check-selftest-counts.py:512-513` names only `setsid` as the way a process
escapes the group kill; `setpgid` escapes the same way. Wording only, older than the branch.

**Also filed, from the round 1 fold:** backlog #938, the same unguarded `os.killpg` in three other scripts.

**Reviewer's own breach, recorded:** a bad-port loop over `check-explain-wave1.py --acceptance` included `--port 7391`, which made one
empty TCP connect to the owner's explainer server and closed it; no bytes, no signal, rc 2.

**All 65 flagged ids answered**, "not a loosening".

**Next:** round 3, the Codex half, retried with a shorter prompt.

⟳ 2026-12-10, after round 3: CL2-L1 was first filed as backlog #939. It was then fixed on this branch with a comment-only change, so its disposition now reads `fixed` (see the round 3 coordinator).
