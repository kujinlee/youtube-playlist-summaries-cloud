# Page titles and head declarations (backlog #958 and #959): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: build-958-compose-head
halves:
  codex: "GAP: alternation"
  claude: ran
findings:
  - id: CL-1
    severity: Low
    aim: deliverable
    fix_induced: false
    component: declaration-gates
    disposition: fixed
    summary: "on Python 3.12.9 a raw style tag in a title hides a stray declaration later in the body, and the docstring says the check only ever refuses"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: true
    component: declaration-gates-suite
    disposition: fixed
    summary: "no case asks a fragment whose page is not a topic page"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: true
    component: declaration-gates
    disposition: fixed
    summary: "the subject_problems docstring names one of the reasons a fragment is not asked"
```

REVIEW GAP: codex — alternation

The Claude half ran all five suites, 32 mutation entries, 11 mutants of its own and 10,335 generated documents against the
old code, and found nothing above Low.

FOLD: coordinator — each finding names its fix, and the fold is two docstrings, one sentence of BOUNDS and two more inputs
in an existing case. No product code changes.

- **CL-1: the bound is stated, the code stays.** CI runs a later patch of 3.12, where the input is refused, and the
  review showed that the obvious stricter comparison refuses a harmless title.
- **CL-2:** the existing fragment case also asks a walkthrough page's fragment and an untyped page's fragment.
- **CL-3:** the docstring names every reason a fragment is not asked.
