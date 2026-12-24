# Backlog #1037 redesign (the alert step compared with a literal): round 1 ruling, and the retreat (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1037-literal
halves:
  codex: ran
  claude: ran
findings:
  - {id: CL-1, severity: High, aim: deliverable, fix_induced: false, component: sweep-red-alert, disposition: declined, summary: "a line after run: whose # follows a no-break space joins the command, and the comparison skips it as a comment"}
  - {id: CL-2, severity: Low, aim: deliverable, fix_induced: false, component: sweep-red-alert, disposition: fixed, summary: "splitlines also breaks on U+2028, U+0085 and a form feed, so one of those in a compared line is not reported"}
  - {id: CL-3, severity: Low, aim: deliverable, fix_induced: false, component: sweep-red-alert, disposition: fixed, summary: "no case covers skipping a comment after run:"}
  - {id: CL-4, severity: Low, aim: deliverable, fix_induced: false, component: sweep-red-alert, disposition: fixed, summary: "the instruction names only ALERT_STEP"}
  - {id: CL-5, severity: Low, aim: deliverable, fix_induced: false, component: sweep-red-alert, disposition: declined, summary: "a block scalar directly above the step turns the step into text and the case stays green"}
```

Reviewed head: 74f7fadb7394d063660af0e573a3d800c5c47ea1.

Codex: CONVERGED, no findings. Claude: NOT CONVERGED, 1 major, 2 minor, 2 nits.

| Finding | Ruling |
|---|---|
| CL-1 major: a no-break space before `#` | The retreat of the architecture review's section 4. The input stays green after it, and the comment beside ALERT_STEP says so. |
| CL-2 minor: other line-break characters | FIXED: the check splits nothing. |
| CL-3 minor: a rule no case covers | FIXED: the rule is deleted. |
| CL-4 nit: the instruction names one constant of three | FIXED: each case names the constant to update, and both run before the call that raises on a renamed step. |
| CL-5 nit: the step inside a string | DECLINED, a stated bound: the check does not ask where the text is. |

## Why the retreat and not the two-line patch

The reviewer proposed splitting on newlines only and stripping spaces only, and showed it passing with the inputs of
CL-1 and CL-2 red. The architecture review had decided this case before the review ran: a text shape the comparison
misreads is the same finding a third time, so do not patch it. That rule was written to hold when a patch looks easy.

The cost is real and accepted: the retreat catches CL-1's input no better, and it no longer catches a command
continued on the line after `run:`, which the comparison did. What is left is two questions with no reading behind them:
is the step's text in ci.yml, and is the `needs:` line?

## The bet: LOST

It said round 1 finds no edit outside the four stated bounds that loses the issue. CL-1 is one. That GitHub accepts it is
NOT VERIFIED: Ruby's YAML parser does.

## Next

Round 2 is one half (Codex) over the retreat, commit 30e46e66c. Option (e) of the architecture review, reading the run's
values from GitHub's own `GITHUB_*` variables, goes to the owner as an ask.
