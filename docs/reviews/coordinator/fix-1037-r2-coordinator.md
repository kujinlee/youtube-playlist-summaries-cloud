# Backlog #1037 (the sweep alert run with no values): round 2 ruling and fold (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: fix-1037
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - {id: CX-1, severity: Low, aim: deliverable, fix_induced: true, component: sweep-red-alert, disposition: fixed, summary: "a comment in needs: naming the sweep keeps the ci.yml case green"}
  - {id: CX-2, severity: Low, aim: deliverable, fix_induced: true, component: sweep-red-alert, disposition: fixed, summary: "a second step running the script with no env: keeps the ci.yml case green"}
```

REVIEW GAP: claude — alternation

Reviewed head: eece61a7ed7e7de3e2c6b17fa8f1a9b62bc371c0. Folded at 78a78852a (code, cases, mutations, the sweep-growth
row); the review, its verdict, the decision-log row and this file are in the commit after it.

Codex: NOT CONVERGED, 2 minor. None filed. The block above uses the log's words: minor is Low.

| Finding | Ruling | What changed | Evidence |
|---|---|---|---|
| CX-1 minor: a comment in `needs:` is read as a job | FIX the class, TDD | `alert_wiring` accepts a bare name or a `[a, b]` list of them, each optionally quoted. Any other form reads as none. | Reproduced: `needs: verify # , mutation-sweep` read as `['verify #', 'mutation-sweep']`. The new case was red before the fix. |
| CX-1, tried on `env:` | FIX, same rule | A comment there was already red. A value continued on the next line was not: YAML joins the two lines, and the reader saw only the first. One line of `env:` that is not a plain `NAME: value` now leaves the whole `env:` unread. | Ruby's YAML reads the continued value as `${{ x }} extra`. The new case was red before the fix. |
| CX-2 minor: a second step goes unseen | FIX, TDD | The step is found by the script it runs, not its name. A second line of the workflow naming the script, comments aside, reads as nothing. | Reproduced with a copy of the step, and with another name and a `run: \|` block. The new case was red before the fix. |

## `ci.yml` edits, before the fold against after

Each edit was made on the text of the real `ci.yml` and read by `alert_wiring`, with the comparison the case makes.

| Edit | Should be | Before | After |
|---|---|---|---|
| none | green | green | green |
| `needs: verify # , mutation-sweep` | red | green | red |
| `needs: [verify] # , mutation-sweep]` | red | green | red |
| SWEEP continued on the next line | red | green | red |
| SWEEP commented out after its key | red | red | red |
| SWEEP nested under an anchored key | red | red | red |
| the alert step twice, the second with no `env:` | red | green | red |
| a second step, another name, a `run: \|` block | red | green | red |
| `needs: [mutation-sweep]`, or quoted, or a list of two | green | green | green |
| spaces inside `${{ }}`, extra or missing | green | green | green |
| a quoted value | green | green | green |

## Bounds that remain

- Harmless forms the reader does not know turn the case red: a comment after `needs:` or an `env:` value, a list over
  several lines, or a second line that only mentions the script.
- When no step's `run:` is exactly `python3 scripts/sweep-red-alert.py`, the suite stops with an error. That is red too.
- A second step that runs the script without its file name on the line (through a wrapper, say) is not seen.
- `needs:` continued on the next line is read by its first line only. YAML joins the lines into one job name with a space
  in it, which no job here has.
- As in round 1: the step's and the job's `if:` are not covered.

## The round 1 bet: LOST

It said at most Low findings, none caused by the round 1 fold. The severity held; the cause did not. Both findings are in
`alert_wiring`, which that fold added, and its failure observation happened: a `ci.yml` edit that leaves the job without
the sweep in its `needs:` kept the case green.

## Gates

- `sweep-red-alert.py --self-test`: 65/65 (62 before).
- Mutations 56 -> 60: 4 new, 6 round 1 entries re-bound. All 23 `#1037` entries were applied one by one on a copy: 23 of
  23 killed, each `expect` matching one red case, beside a control passing 65/65 before and after. The full `--mutate`
  was NOT RUN, and the 37 older entries were checked for their anchors only.
- `check-sweep-growth.py`: 41.6 s predicted against 43 s allowed.

## Thrashing

Not yet: this is the first round whose findings came from an earlier fold. A finding in round 3 caused by this fold, in
this component, would be the second in a row and arms Phase 6. Round 3 (Claude only) should attack the accepted forms: a
`ci.yml` GitHub accepts, in a form the reader reads, with a different meaning.
