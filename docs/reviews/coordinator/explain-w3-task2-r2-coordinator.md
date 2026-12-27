# Explain wave 3 Task 2: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: explain-w3-task2
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX-4
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: gen-features-page.py
    disposition: declined
    summary: "the composer now judges a symlinked docs/explainers against the caller's project, where it judged it against the generator's"
```

REVIEW GAP: claude — alternation

**CX-4 is declined, and lowered from MAJOR.** The change is real, and it is what the rule says. `served_root` (`scripts/brief-compose.py`) refuses a
symlinked `docs/explainers` when it is the project's own AND the composer runs from the project's top; its docstring states that from
elsewhere the link is followed. Before the fold the composer asked that about the generator's checkout, whoever ran it, while the generator
had asked it about the caller's folder one step earlier.

Run by the coordinator, both generators, the caller's `docs/explainers` a symlink to a folder that holds a tray:

| Output | features page | backlog page |
|---|---|---|
| default | exit 2, the symlink refusal, nothing made | the same |
| `--out` elsewhere | exit 1, the symlink refusal, nothing made | exit 0, the page written without its Ask tray, with the warning |

The second row's difference is not this fold's: until Task 3 the features page fails whenever the composer refuses, and Task 3 (cases K13-K16,
backlog #1077 rules 1-4) gives it the backlog page's trayless answer. No page is lost or misplaced and no success is claimed. The other
arrangement, the generator's own folder a symlink and the caller elsewhere, is the documented following of a link; read, not run.

Nothing changed in the code after this round, so the loop is closed at 2f1735646. The fold's prediction (no blocking fault in the two
changed lines) held.
