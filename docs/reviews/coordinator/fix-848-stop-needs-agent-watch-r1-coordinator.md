# Round 1 — `fix-848-stop-needs-agent-watch` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: fix-848-stop-needs-agent-watch
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-H1, severity: HIGH, aim: deliverable, fix_induced: false, component: idle-stop-watch, disposition: fixed}
  - {id: R1-H2, severity: HIGH, aim: deliverable, fix_induced: false, component: idle-stop-watch, disposition: fixed}
  - {id: R1-H3, severity: HIGH, aim: deliverable, fix_induced: false, component: idle-stop-watch, disposition: fixed}
  - {id: R1-H4, severity: HIGH, aim: deliverable, fix_induced: false, component: idle-stop-watch, disposition: fixed}
  - {id: R1-M1, severity: MEDIUM, aim: deliverable, fix_induced: false, component: idle-stop-watch, disposition: fixed}
  - {id: R1-M2, severity: MEDIUM, aim: deliverable, fix_induced: false, component: idle-stop-watch, disposition: fixed}
  - {id: R1-L1, severity: LOW, aim: deliverable, fix_induced: false, component: idle-stop-watch, disposition: fixed}
  - {id: R1-L2, severity: LOW, aim: deliverable, fix_induced: false, component: idle-stop-watch, disposition: fixed}
```

Subject `fdcffab1..a0a2e140`. Halves: `docs/reviews/claude/fix-848-stop-needs-agent-watch-r1-claude.md`,
`docs/reviews/codex/fix-848-stop-needs-agent-watch-r1-codex.md`. No BLOCKER. Both halves confirm no trapped session
(`stop_hook_active` precedes every block; a usage stop still allows) and that the ledger can only cause a block.

**The shared root cause of H1-H3, M1 and L1: coverage is read from the TEXT of a shell command.** Text can be forged,
can match by prefix, can be cut at 1000 characters, and says nothing about what a `--from-ledger` watchdog read later.
One redesign replaces the per-finding patches: the watchdog writes a heartbeat naming what it watches, and the hook
reads that, not command text.

- **R1-H1** (both halves): `watched` matches by substring/prefix (`build-x-r2` covers `build-x`; a `printf` covers all;
  the 1000-char cut). Real names collide here (`build-811-t3`/`-t3b`).
- **R1-H2** (both, Claude M1): a `--from-ledger` watchdog reads the ledger once; a later builder is treated as covered.
  It breaks row 848's own FAILS IF.
- **R1-H3** (both, Claude M2): an unreadable ledger is excused by any watchdog, and the block message recommends
  `--from-ledger`, which exits CANNOT RUN on that same ledger, so the advice cannot work.
- **R1-H4** (both, Claude M4): the 4 s budget is not end-to-end (main-checkout discovery up to 21 s; an unbounded file
  walk; deadline checked only between entries), and no case would catch its removal.
- **R1-M1** (Claude M3): the quiet window is never checked; `agent-watchdog.py 1440 --from-ledger` satisfies the hook.
- **R1-M2** (Codex 5): a long-dead dirty worktree blocks every first stop attempt for ever.
- **R1-L1** (Claude L2): another project's watchdog, or a grep/tail line, counts as cover. Removed by the redesign.
- **R1-L2** (Claude L3): path spellings (trailing slash, /var vs /private/var) give a false block. Compare realpaths.

Codex's LOW 6 (the `main.builders` exemption in `check-fixture-variation.py`) is answered by the Claude half: the new
exemption follows the existing `main.*` pattern for a one-call-site parameter, and the three removed exemptions had gone
dead. Not a loosening; no action.
