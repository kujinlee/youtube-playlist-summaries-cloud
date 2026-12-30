# The compaction hook reads the model's real window: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: elastic-window-1118
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Blocker
    aim: deliverable
    fix_induced: true
    component: compaction boundary hook
    disposition: fixed
    summary: "A usage row that names no model clears the note of a model switch and keeps the old 1M model."
  - id: CX2-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: compaction boundary hook
    disposition: fixed
    summary: "No case covers a system row that starts with the command prefix."
```

REVIEW GAP: claude — alternation

Codex read `7be1a8400`, ran the suite (120 of 120) and saw the seven new mutations it was given go red through their named cases.

**CX2-1 holds by reading** (`scan`: the model falls back to the old one, then the note is cleared whatever the row said). It has not happened: of 163,551 assistant rows with a usage in this project's
transcripts, none lacks a model name (counted 12-29 15:56). The severity stays, because the hook would then hold past the new model's limit, and the repair is one condition.
Ruling: the note is cleared only by a usage row whose model is a non-empty string, and only such a value replaces the model. While the note stands the limit is 200,000. This differs from the reviewer's
proposal, which replaces the model by an absent one: at a setting above 200,000 the guess from the setting would then hold again. With it, row 1118's sentence is true as written.

**CX2-2 holds.** One case more, or one input more in the existing case, so that each prefix is tried in each of the two row types.

The three "finding" answers to the loosening questions name one fact: at a setting of 300,000 a known 200k model is compacted where master held it. That is round 1's CL-2, decided there and
intended: master held such a session past its real limit.

Both findings come from round 1's fold (the switch note). The fold goes to a fresh subagent; the next round is the Claude half alone. It is the third bug hunt; from the fourth, findings are filed
unless a Blocker.
