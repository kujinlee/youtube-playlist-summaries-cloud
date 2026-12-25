# Backlog #1026 (the CI readers follow the split verify job): round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: fix-1026
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: Low
    aim: deliverable
    fix_induced: true
    component: mutation-manifests
    disposition: declined
    summary: "four changed mutation entries turn one more case red besides the case each one names"
```

REVIEW GAP: claude — alternation (rounds 2 and later run one half; this round is Codex's)

Codex: NOT CONVERGED (1 MINOR, no BLOCKER). This is the fourth bug hunt, so the round cap applies.

- CX-1: declined. The harness needs the named case to go red, and in all four entries it does. A second case going red
  as well does not weaken the entry.

The four LOOSENING-CHECK answers say "the current split workflow is accepted although master refuses it". Checked, and
that is not so: master's own `ci_runs_real_time` accepts today's `ci.yml`, as do bce80b045 and this branch.

To look for a real loosening, 392 edits of the three verify jobs (delete, duplicate, comment out, indent, add a trailing
comment, add `|| true`, add `continue-on-error`, add `if: false`; every line of the job heads, of the aggregate and
around the compaction-state step, and a sample of the rest) were read by master's scripts and by this branch's:

| Reader | Newly accepted by this branch | Newly refused by this branch |
|---|---|---|
| compaction-state.py | 11, every one the "add a trailing comment" edit | 21 |
| gates-for-pr.py | 9, every one the "add a trailing comment" edit | 17 |

A trailing comment changes nothing in how the workflow runs, so accepting it is the intended fix. The sample is not a
proof about every possible edit.

Suites as Codex ran them: gates-for-pr.py 103 of 103; compaction-state.py 147 of 148. The failing case is a real-time
one ("slow git then a hung gh") that also fails on this Mac without this change; CI has to answer it.

Thrashing or prose floor? Prose floor for this round: its one finding is about what a manifest entry also turns red,
not about what the readers accept.
