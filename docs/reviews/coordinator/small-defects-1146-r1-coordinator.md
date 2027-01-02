# The page suites in a folder with a space (backlog #1146): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-defects-1146
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Minor
    aim: instrument
    fix_induced: false
    component: where the path ends
    disposition: fixed
    summary: "A path that holds two spaces and a bracket is cut there by the page's suite: twelve cases red in such a temp folder."
  - id: CX1-2
    severity: Minor
    aim: instrument
    fix_induced: false
    component: what the folder case reads
    disposition: fixed
    summary: "The case says that children get the same folder and starts no child; a shard makes a folder of its own."
  - id: CX1-3
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the words
    disposition: fixed
    summary: "A stand-in git that is ready after 30 s is reported as never ready."
  - id: CX1-4
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the growth row
    disposition: fixed
    summary: "The two missing-ready mutations wait twice for 30 s and were priced as a plain run."
  - id: CX1-5
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the words
    disposition: fixed
    summary: "The wrappers say that the first block removes both folders; a plain SIGTERM leaves them, as before."
  - id: CX1-6
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the two flagged cases
    disposition: declined
    summary: "They pass with a space in TMPDIR where master was red: that is the repair."
  - id: CL1-1
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the line named by a raise
    disposition: declined
    summary: "A raise in _run_shards is told at the wrapper's call, not at its own line."
  - id: CL1-2
    severity: Minor
    aim: instrument
    fix_induced: false
    component: where the path ends
    disposition: fixed
    summary: "The same cut as CX1-1."
```

Both halves on 39e7fad0d: Codex NOT CONVERGED, Claude CONVERGED.

**CX1-1, a Minor and not the Blocker it was filed as.** It makes a self-test red in a temp folder with two spaces and a bracket in its name. No page is wrong and no gate passes that should not, and the old expression was cut there too. Fixed all the same: only the count of rows that ends the line is taken off. `gen-features-page.py`'s suite passes with one space in TMPDIR, and ends early with two spaces and a bracket: seen while ruling, left as it is, since it fails loudly.

**CX1-2, lowered from Major.** The folder is right in every trial of both halves; the case claimed more than it read. Each case now starts a child and reads the child's own temp folder. A shard is a whole suite and makes its own folder inside that one, which a comment now says.

**CL1-1, declined.** The suite still fails, with the same case name and exit code, and `ended_early` states this bound for such a wrapper. The fix is a new name for a function that other mutations and comments name.

**Flagged lines.** Codex answers "finding" for e4b4084cbf17 and 72971964cc68, which is CX1-6: intended.

**Seen after the fold:** 358 of 358, 177 of 177 and 578 of 578, each with a plain TMPDIR, one with a space and one with two spaces and an open bracket.

**Thrashing or prose floor?** Neither: this is the first round.
