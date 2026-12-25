# Backlog #1030 and #1032 (one snapshot for NEEDS YOU and the agenda): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: fix-1030
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: agenda-mode
    disposition: fixed
    summary: "with no current agenda, or a malformed one, an unreadable list of earlier agendas is not mentioned in the text, in --agenda or on the page"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: agenda-mode
    disposition: fixed
    summary: "--agenda beside --out or --suite-stop is not refused, though the message says it is used alone"
```

REVIEW GAP: claude — alternation (rounds 2 and later run one half; this round is Codex's)

Codex: NOT CONVERGED (1 MAJOR, 1 MINOR); it ran the suite, 1097 of 1097. The coordinator reproduced CX-1 with both inputs
in all three renderers, and read the option list for CX-2.

Neither finding was caused by the round 1 fix: the earlier agendas were read only after a current one from the start, and
the exclusivity list never named the two options. So this is not thrashing.

The review could not find rows 1030 and 1032: they are on the goal-tree batch branch, not in this worktree's backlog. That
is expected, and the ruling of round 1 carries what they ask for.

Rulings:

- CX-1: whether the earlier agendas were read is said whatever the state of the current agenda is, in all three outputs, from
  one place. Readable earlier agendas beside a missing or malformed current one are told too, in the same way as today:
  listed by --print and the page, counted by --agenda. A snapshot with no list of earlier agendas, or an empty one, adds
  no line.
- CX-2: --agenda is refused beside ANY other option, decided from the arguments given and not from a list of names, so a new
  option is covered without an edit.
