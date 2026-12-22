# Round 2 — `explain-w2-t11` — coordinator — CONVERGED (Codex half)

Subject: explain-plugin wave 2, Task 11, "The generator follows the one page-root rule" (plan
`docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`).

The Codex half (`docs/reviews/codex/explain-w2-t11-r2-codex.md`) reviewed head `a6d4c02ee`, the r1 fold. It reported
CONVERGED with no findings at any severity. The Claude half sat this round out.

REVIEW GAP: claude — alternation (round 1 ran both halves; rounds 2+ alternate)

```yaml
round: 2
fixes_nontrivial: false
subject: explain-w2-t11
halves:
  codex: ran
  claude: gap
findings: []
```

## What Codex left unverified, and how each gap was closed

Codex's "Checked" section names four things it started but did not finish. A CONVERGED with open checks is not taken
on trust.

| Codex's gap | Closed by |
|---|---|
| End to end: a real generator failure, then success, for each root form, including the marker clearing | **The coordinator ran it.** The probe is `probe_t11_e2e.py` + `drive_t11_e2e.sh` (session scratchpad), with a temp HOME and head `a6d4c02ee`. For each root form, the real `gen-backlog-page.py` built the page and `--print-out` named it; regen-pages' `mark_pages` was called with rc 1, then rc 0; the server's `rebuild_failed(generated_page("backlog-table"))` was read after each. Result, all four forms (absolute, relative from the caller's cwd, trailing slash, symlink to a directory): `gen rc=0 page_written=True printed==generated_page=True failed_after_rc1=True marker_beside_page=True cleared_after_rc0=True HOME/explainers=[]`. **Bound:** the probe calls `mark_pages` directly and does not go through regen-pages' private-clone launch. That step is CX-M1's fix, held by the r1 fold's case T1 (a relative root reaches the generator absolute). |
| The two new regen-pages mutations | The r1 fold ran each in a git-archive copy: 164/165, killed by its named case. CI's PR sweep re-runs every manifest this diff selects. |
| The two hand mutations of the hook (`2>&1` restored; ask before the `case`) | The r1 fold ran them: T4 and T5 went red, 163/165 each. A shell hook cannot host a manifest entry (a manifest's `file` must be `scripts/<stem>.py`); see "Not done" in the fold's commit message. |
| `check-selftest-counts --jobs 4` | The r1 fold ran it: `108 script(s) declare a count, every one verified by running it`. CI's `verify` job re-runs it. |

## Codex's LOOSENING-CHECK lines

Codex answered all 74 flagged ids `not a loosening`; none was answered `finding`. The coordinator agrees. The lines are
Task 9 and Task 10's reader and generator changes seen through a diff against origin/master (both are unmerged below
this branch), and this branch's own fold. The r1 coordinator doc gives the per-group evidence for the same set.

## Next

Round 1 carried findings, so the last two rounds are not yet both clean. Round 3 runs the Claude half by alternation,
on head `a6d4c02ee` plus this document.
