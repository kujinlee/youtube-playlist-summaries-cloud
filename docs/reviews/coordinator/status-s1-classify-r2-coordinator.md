# Round 2 — `status-s1-classify` (backlog #471 slice S1) — coordinator

```yaml
round: 2
fixes_nontrivial: true
subject: status-s1-classify
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-CX-L1, severity: Low, aim: deliverable, fix_induced: true, component: owner-list-cli, disposition: fixed}
  - {id: R2-CX-L2, severity: Low, aim: deliverable, fix_induced: false, component: owner-list-cli, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 2 runs one half; Codex reviewed `6de16eace`'s parent fold `ede584e7a`).

Codex: NOT CONVERGED (2 Low). Self-test 32 → 33 cases; manifest 28 → 30 mutations. One line per finding:

- **R2-CX-L1** — fixed: the label compares the file's BYTES with `git show HEAD:./docs/backlog.md` (absent from HEAD
  or different ⇒ `+dirty`), replacing `git status --porcelain`, which omits an ignored file. Pinned by `a count over a
  backlog HEAD does not hold says its file is not the commit's` (untracked and git-ignored inputs; the ignored one was
  red before the fix); mutation `a backlog HEAD does not hold is labelled with the bare HEAD`. The R1-CL-L5 mutation
  was re-anchored to the new line and is still killed by its case.
- **R2-CX-L2** — fixed: the backlog is read as bytes and decoded explicitly; invalid UTF-8 refuses (rc 2, CANNOT RUN …
  NOT CHECKED). Pinned by `the owner list refuses a backlog it cannot read whole` (new `not utf-8` input; it was red
  before the fix with `RAISED UnicodeDecodeError`); mutation `bytes that are not UTF-8 are read with replacement, not
  refused`.

**Red before the fix, shown:** cases written and code unchanged, the suite ran 31/33 — both cases above red.

**Scoped sweep:** 30 mutations, 30 killed, 30 attributed, 0 survivors (`--only scripts/backlog_status.py`).

**`--owner-list` after the fold:** unchanged — `920 rows read. Settled: open 521, parked 3, needs-you 0, done 304.
Left to you: unmapped 56, contradicted-by-tick 25, done-word-reads-open 2, needs-you-candidate 0,
item-tick-without-severity 9`, labelled with the bare HEAD (the working file equals HEAD's bytes).
