# Backlog #1089: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: features-note-1089
halves:
  claude: ran
  codex: ran
findings:
  - id: CL-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: words of the note
    disposition: fixed
    summary: "The note says that a commit is plain text, and a backlog number or an address in it is a link."
  - id: CX-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: words of the note
    disposition: fixed
    summary: "The same as CL-1, with a link written in the subject itself."
  - id: CX-2
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: words of the note
    disposition: fixed
    summary: "The note leaves out the slug written with spaces."
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: words of the note
    disposition: fixed
    summary: "Only the remote named origin is read, and the note says any GitHub remote."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: words of the note
    disposition: fixed
    summary: "A docstring still calls the matches a lower bound; CX-4 is the same."
  - id: CL-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: words of the note
    disposition: fixed
    summary: "The note does not say what an identifying word is, nor that a match may be the start of a longer word."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: exception to the comparison
    disposition: declined
    summary: "The exception is said to hide a second paragraph with the same start."
```

Both halves read the tree at `ebfaf87db`: NOT CONVERGED.

**CL-1, CX-1, fixed.** The commit itself is not a link, and the note says so. Of a pull request number it now says when it becomes a link, not that this is the only link.

**CX-2, CL-2, CL-4, fixed.** The note names the slug with hyphens or spaces, the remote named `origin`, what an identifying word is, and that words that begin with it count.

**CL-3, CX-4, fixed.** The docstring says that the match can miss a commit or take a wrong one.

**CX-3, declined.** The probe changes a second marked paragraph on both pages at once. The page at the base commit has one such paragraph and does not change. A second one on the new page leaves its own start behind, so the pages differ. The case of the exception now builds that page, and the answer is NOT MET.

**Loosening.** The exception in `W3_SET_ASIDE` is one. The owner agreed to it on 2026-12-30, and the paragraph's exact words are held by `w3-held-words`, which CI requires.

FOLD: coordinator — CL-1, CL-2, CL-3, CL-4, CX-1, CX-2, CX-4, each with the fix that the finding names, and one probe more for CX-3. The case that reads the number of commits no longer depends on where the note's lines break.

Round 2 goes to Codex.
