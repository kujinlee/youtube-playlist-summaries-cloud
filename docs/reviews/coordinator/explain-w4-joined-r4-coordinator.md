# Explain wave 4, Tasks 3 to 11 joined: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: true
subject: explain-w4-joined
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX4-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the lookup of the default branch
    disposition: fixed
    summary: "The printed repair fails where the project's fetch refspec leaves the default branch out."
```

REVIEW GAP: claude — alternation

Codex on 08449f2d9: NOT CONVERGED, one Major, no Blocker. Folded after an architecture review.

**CX4-1, fixed, and by an architecture review first.** The round 3 ruling said that one more wrong repair sends this component to an architecture review. It ran: docs/reviews/architecture-review-2026-12-31-default-branch-lookup.md. Its answer: every version of the repair needed something to work first (a remote that answers, or a branch already fetched), and the sentence is printed exactly where that is missing. The repair now writes the one record that the lookup reads, `git symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/<default-branch>`. It needs nothing first, and the three steps before it are gone.

**F1 of that review, fixed.** The message about a branch that origin does not have sent a new project with an empty remote in a circle. It now names both ways out: send the branch up, or name another one. The branch is quoted for the shell in the printed command, because a remote can choose that name.

**The cases run the printed commands** with real git: six states for the first message, three for the second. Two mutations added, two re-bound to the new words, same intent.

**A stated change, no loosening.** `git remote set-head` refused a name that was not fetched; `git symbolic-ref` checks nothing. The next build names a wrong one ("origin has no branch mian"). The lookup refuses in the same states as before.

**F2 and F3 of that review, declined.** F2: a record typed by hand as `main` alone is called "no local record"; the printed command does not make one. F3: with the record set and nothing fetched, the thread line shows git's own error, which names the missing `origin/<branch>`.

**The cap.** This was the fourth bug hunt, from which findings are set down and not repaired unless a Blocker. This one is repaired all the same, because the review above removes the cause where a row would leave a new project without a page. Round 5 sees the final code.

**Not done by this round,** by its own words: the line-by-line reading of the five scripts, the comparison with origin/master in this repository's shape, and the sentences of the shipped documents. Round 5 is asked for these.
