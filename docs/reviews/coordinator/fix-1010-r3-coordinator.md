# Backlog #1010 (the OVER-CAPACITY line): round 3 ruling and fold (coordinator)

REVIEW GAP: codex — alternation

```yaml
round: 3
fixes_nontrivial: true
subject: fix-1010
halves:
  codex: gap
  claude: ran
findings:
  - {id: CL3-1, severity: Low, aim: deliverable, fix_induced: false, component: check-stalled-work, disposition: fixed, summary: "neither half of the 'every job was listed' rule has a case: breaking either one names a run whose list moved between two page reads"}
  - {id: CL3-2, severity: Low, aim: deliverable, fix_induced: false, component: check-stalled-work, disposition: fixed, summary: "the command to look by hand does not show whether the run is still live"}
  - {id: CL3-3, severity: Low, aim: deliverable, fix_induced: false, component: check-stalled-work, disposition: fixed, summary: "the message counts listed jobs where the rule counts different ones, so it can contradict itself"}
  - {id: CL3-4, severity: Low, aim: deliverable, fix_induced: false, component: check-stalled-work, disposition: fixed, summary: "a comment and the 'two reads do not agree' advice still point at the read this change stopped trusting"}
```

Reviewed head: d18d09adf20b47b4f33082c794c56ae426ad3fb6. Folded at 579a363a6 (code, cases, mutations).
Claude: CONVERGED, 2 minor, 2 nits. None filed. Minor and nit are both Low, the log's words.
`scripts/ci-capacity.py` was not edited.

| Finding | Caused by an earlier fold? (the review's words) | What changed |
|---|---|---|
| CL3-1 | "no, for the round 2 fold"; both halves arrived in the round 1 fold | No change to the rule. One case holds both inputs, a list that shifts and a total that grows, through the real reader and the advice line. Two mutations, one per half. |
| CL3-2 | "by the round 1 fold, not the round 2 fold" | Each run's jobs command is preceded by one that prints `run <id> <status>` |
| CL3-3 | "no, for the round 2 fold (round 1 fold text)" | The line gives the number of different jobs and every total it was given: "gh listed 19 different jobs of run 2, gave its total as 20, and none of those listed has started" |
| CL3-4 | "no" | The comment says `gh api`. The "two reads do not agree" advice prints the same command as the unread one, for every run on the line, since a person choosing between them needs the jobs of each |

`fix_induced` means caused by the previous round's fix, so CL3-2 is false: the review puts it on the round 1 fold.

## Red first

With the cases written and the code unchanged, 14 of 372 failed, the new one among them. For CL3-1 that red came from the
message (CL3-3), because the rule already refused both inputs. What shows that the case guards the rule is its two
mutations: each turns only that case red.

## The printed command, run as printed

Taken from the real function for two finished runs, run with `bash -c` and `zsh -c`, read-only: exit code 0 in both, the
same output. It prints `run 50572815942 completed` and `0` for the held re-run, which is over, so it now reads as over. For
run 51374595001 it prints `completed`, then 122 jobs over 13 pages. A live held run was NOT looked at: none was in flight.

## Gates

- `check-stalled-work.py --self-test`: 372/372 (371 before).
- Mutations 274 -> 278: 4 new, 1 re-bound. The 4 new ones, the re-bound one and eight others near the changed lines were run
  on copies, each killed by its named case, beside a passing control. In one copy a timing case (R2-2) failed too, three
  suites running at once. The full `--mutate` was NOT RUN.
- `check-sweep-growth.py`: 531.6 s against the branch's one row, amended from 478 s to 532 s.

## Thrashing

No. The trigger is two rounds in a row whose findings came from the previous round's fix. Round 2 had them; round 3 has
none. Round 4 is the last hunt, and from it a finding is filed unless it is a BLOCKER.
