Reviewed head: d20580a024463aa09ca90b57981b1615a0b227b8

# Round 5 — `fix-863-redesign` — Claude half (run inline by the coordinator), past the cap

Subject `b270d8b1..d20580a0`: two mutation rows in `scripts/mutations/explainer-serve.json` re-anchored after
PR #720's CI refused the manifest in every sweep shard (run 47961085931: "anchor NOT FOUND in the delivered
file"). No code changed. Inline, because the usage stop refuses new agents, so it is not independent of the author.

## Findings
None.

## Attempts that did not break it
- **Row 228 (`suite_servers()` ends nothing).** The mutant replaces `end_server(server, ask)` with `pass` and keeps
  `ended = True`. The claims are removed and the server is never ended, which is the defect the row names. On a
  scratch copy the self-test fails its named case ("…still ends when its suite_servers() block exits…"), rc 1.
- **Row 243 (claim only after `after_fork`).** The claim moved into `fork_claimed`'s return in the r2 fold, so the
  mutant moves with it: `claim_child` runs only if `after_fork(pid, token)` returned falsy without raising. It has
  the same shape as the old mutant at the old site, and a launch that raises leaves the child unclaimed. On a scratch
  copy the named G2 case fails, rc 1.
- **Is anything else unbound?** Every edit of every manifest under `scripts/mutations/` was resolved against its
  target file: 8032 anchors, each matched exactly once.
- **Why rounds 2–4 missed it.** The fold's local mutation runs covered only the rows it added or re-anchored. The
  all-manifest anchor resolve was not run, and the r4 Codex brief asked only about rows 253 and 256. That is a
  process gap, not a code defect; see the coordinator note.

## Commands run
- `python3 <scratch>/run.py <copy> 228,243`: both RED on their named cases (51 s and 48 s)
- all-manifest anchor resolve: 8032 anchors, 0 bad
- `check-sweep-growth.py --base origin/master`: OK

VERDICT: CONVERGED
