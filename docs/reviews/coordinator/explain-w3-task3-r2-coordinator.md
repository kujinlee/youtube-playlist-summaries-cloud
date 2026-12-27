# Explain wave 3 Task 3: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w3-task3
halves:
  codex: ran
  claude: REVIEW GAP: claude — alternation, round 2 is Codex's
findings:
  - id: CX-1
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: declined
    summary: "a page asked for under a name ending in .fragment.html can be replaced by another page's fragment"
  - id: CX-2
    severity: MINOR
    aim: deliverable
    fix_induced: true
    component: gen-features-page.py
    disposition: declined
    summary: "a user name after the tilde is expanded too"
  - id: CX-3
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "the checker takes the cp part out of the printed line and judges only that"
```

REVIEW GAP: claude — alternation

FOLD: coordinator — CX-3 names its own fix, a pattern over the whole line and two variants of its case; the change is one pattern, one case and its mutation's `expect`

**CX-1 is declined, and lowered from BLOCKER.** `<page>.fragment.html` is reserved for the source of a page: `explainer-serve.py` keeps the ending in
`FRAGMENT_SUFFIX` and does not count such a file as a page, and `brief-compose.py` itself writes the fragment beside its page without looking. To lose a page
this way the user has to ask for one under the reserved name and then build its sibling. Codex did it with a stand-in composer.

**CX-2 is declined, and lowered from BLOCKER.** A shell turns `~kujinlee/x` into that user's home, and leaves an unknown name as it is; `expanduser` gives
the same two answers (both run by the coordinator). So `--out=~name/x` now lands where `--out ~name/x` always did. The claim it was measured against, that
`~name` stays as before, was an error of the review prompt, not a rule of the spec.

**CX-3 is fixed.** The old pattern accepted `false && cp ...` and a stray backtick after the command; the new one takes the whole printed line, and the line
handed to the shell is still only one equal to the command worked out here. With the old pattern both new variants are accepted (run by the coordinator).

**The loosening answers** all name one thing: a composer failure can end in a page without the tray. That is the approved behaviour of a first build, where
no page there has a tray to lose.

**The next round goes to Codex again**, since the coordinator wrote this fold.

**Thrashing or prose floor?** Neither: the one fixed finding is in the checker and was there before round 1's fold.
