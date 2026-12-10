# Round 1 — `fix-917-918-lows` — coordinator — both halves CONVERGED; seven Lows, all to be fixed

```yaml
round: 1
fixes_nontrivial: true
subject: fix-917-918-lows
halves:
  claude: ran
  codex: ran
findings:
  - {id: X1-L1, severity: Low, aim: deliverable, fix_induced: false, component: kill-group, disposition: fixed}
  - {id: X1-L2, severity: Low, aim: instrument, fix_induced: false, component: self-test, disposition: fixed}
  - {id: CL1-L1, severity: Low, aim: deliverable, fix_induced: false, component: kill-group, disposition: fixed}
  - {id: CL1-L2, severity: Low, aim: deliverable, fix_induced: false, component: kill-group, disposition: fixed}
  - {id: CL1-L3, severity: Low, aim: deliverable, fix_induced: false, component: kill-group, disposition: fixed}
  - {id: CL1-L4, severity: Low, aim: deliverable, fix_induced: false, component: seed-source, disposition: fixed}
  - {id: CL1-L5, severity: Low, aim: instrument, fix_induced: false, component: self-test, disposition: fixed}
```

**Q0:** what a timed-out self-test leaves running and what the gate says about it, and which file a refused page build blames.
Instrument: real process groups on macOS and Linux, and real pages with a broken tray.

**Subject:** `587a7fe0`. Reviews: `docs/reviews/codex/fix-917-918-lows-r1-codex.md`, `docs/reviews/claude/fix-917-918-lows-r1-claude.md`.

**What the fold is asked to do** (a fresh agent; `fixed` above is the disposition chosen, and round 2 checks it):

- **X1-L1, CL1-L1, CL1-L2 — one claim, "nothing is left running", made on too little.** Re-send SIGKILL until the group is gone or
  refuses, and answer True only when the group is seen gone. Where a survivor cannot be told from a zombie, say it may be running.
- **CL1-L3:** output that ends inside a UTF-8 character is not a crash of the check.
- **CL1-L4:** a newest page with an incomplete tray is named, not the healthy seed.
- **X1-L2, CL1-L5:** the real-process case proves its helper started; the three edits that stayed green go red.

**Loosening answers.** All nine ids are "not a loosening" from both halves.

**Next:** the fold, then round 2, the Codex half.
