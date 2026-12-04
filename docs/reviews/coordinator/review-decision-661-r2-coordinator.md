# Round 2 — `review-decision-661` — coordinator — a file's NAME cannot decide whose round it is; its header must

REVIEW GAP: claude — alternation (round 1 ran both halves; round 2 runs Codex only).

```yaml
round: 2
fixes_nontrivial: true
subject: review-decision-661
halves:
  codex: ran
  claude: gap
findings:
  - {id: XH1, severity: High, aim: deliverable, fix_induced: true, component: resolve_subject, disposition: fixed}
  - {id: XH2, severity: High, aim: deliverable, fix_induced: true, component: rounds_for, disposition: fixed}
  - {id: XM1, severity: Medium, aim: deliverable, fix_induced: true, component: rounds_for, disposition: fixed}
  - {id: XL1, severity: Low, aim: deliverable, fix_induced: true, component: rounds_for, disposition: fixed}
```

Codex reviewed `5c52c9e0`. **Held:** the `main()` case goes red if it calls `rounds_for(branch)`. Each of the 8 new mutations
is killed by the case it names. On the real tree, zero parseable files disagree with their own header's `subject:`. The
one file whose name and header disagree on the number is `dashboard-retire-spec-r4-phase6` (name says 4, header says 5),
and the header number is what gets used.

- **XH1** (High): for a slash branch, the round-1 fold accepted its last segment as a match on the name alone, so
  `feat/plan-586` reads the unrelated `plan-586` history.
- **XH2** (High): the greedy name parse files `a-r4-findings-r1` under subject `a-r4-findings`, even when the file's header
  says `subject: a, round: 4`. That round is dropped without its header ever being read.
- **XM1** (Medium): an unparseable name that starts `<s>-r<digit>` is counted as a claim by `<s>`. So another subject's file
  can make `<s>` refuse. Nothing in the tree triggers this today.
- **XL1** (Low): `check-merge-ready`'s cross-check maps "suffixed" and "no match" to the same `None`, so it cannot see suffix
  coverage being lost.

**Diagnosis (one cause behind XH2 and XM1):** both decide ownership from the file NAME, and a name is ambiguous once
suffixes exist. Measured: 909 of 986 coordinator files declare `subject:` in their header. **Fix direction:** list the
candidates `<s>-r<digit>*`. A candidate whose header declares a subject is counted for `<s>` only if that subject is `<s>`.
Name parsing is the fallback for the 77 files with no subject header, and only those files can be refused for a name that
does not parse. **XH1:** auto-resolve only the `/`→`-` form. If only the last segment has rounds, answer CANNOT RUN and
suggest `--subject <segment>`, because a name alone cannot show which branch a review belonged to.

Thrashing check (review-method): this is the first round whose findings come from the previous fold, in the components
`rounds_for` and `resolve_subject`. If round 3 also finds a fix-induced High in those two components, Phase 6 arms.
