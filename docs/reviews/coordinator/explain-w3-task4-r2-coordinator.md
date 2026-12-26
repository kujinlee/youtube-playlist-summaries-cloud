# Explain wave 3 Task 4: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w3-task4
halves:
  codex: ran
  claude: REVIEW GAP: claude — alternation, round 2 is Codex's
findings:
  - id: CX-1
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "a page's name that is a symlink to a file of another kind is linked, and the server refuses it"
  - id: CX-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "the legend leaves out that a slug with one identifying word attaches on that word, and that five changes are shown"
  - id: CX-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: declined
    summary: "the held words are compared with both pages together, not with each page"
```

REVIEW GAP: claude — alternation

FOLD: coordinator — both fixed findings name their fix; the change is one clause, one legend sentence, one more symlink in an existing test box, one mutation and the counts

**CX-1 is lowered from MAJOR, and its first half is fixed.** It needs a hand-made symlink with a page's name and a target of another kind. `pages_beside` now
asks for an HTML file too. It is not caused by round 1's fix: the plain `is_file()` before it followed the same symlink.
**Its second half is declined:** a file named `goals`, with no extension, that links to a page. No generator writes one, and the page then names `goals` as
not there, which costs a link and misleads nobody into a dead one.

**CX-2 is fixed**, in the page and in the held words together. The sentence was incomplete before round 1.

**CX-3 is declined.** Comparing the two pages together is the approved spec's rule for `w3-held-words`, and some held words belong to one of the two pages only.
The legend is written by one unconditional line, so it cannot be on one page and missing on the other.

**The four loosening findings** are those of round 1, ruled there and in Task 3.

**Run by the coordinator at the fold:** the generator's suite, 126 of 126; the three page targets on real builds; every anchor resolves.

**The next round goes to Codex**, since the coordinator wrote this fold.

**Thrashing or prose floor?** Neither: no finding of this round was caused by round 1's fix.
