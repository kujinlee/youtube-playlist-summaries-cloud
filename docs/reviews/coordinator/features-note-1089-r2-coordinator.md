# Backlog #1089: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: features-note-1089
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: words of the note
    disposition: fixed
    summary: "Only the latest 400 commit subjects are read, and the note does not say so."
  - id: CX2-2
    severity: Blocker
    aim: deliverable
    fix_induced: true
    component: words of the note
    disposition: fixed
    summary: "An identifying word has three characters, digits included, not three letters."
  - id: CX2-3
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: words of the note
    disposition: fixed
    summary: "A number inside code marks does not become a link."
  - id: CX2-4
    severity: Major
    aim: deliverable
    fix_induced: true
    component: case on the number of commits
    disposition: fixed
    summary: "The case still depends on one place where the line may break."
```

REVIEW GAP: claude — alternation

Codex read the tree at `37a4851bb`: NOT CONVERGED.

**CX2-1 to CX2-3 have one cause, and more words would not remove it.** The note told the matching rule again in prose, so each detail could be wrong in one more way: the first round added two details and one of them was wrong. The fold takes the rule out of the note. It now says what a reader needs: which text is matched, that one word can be enough, that only recent commits with a pull request number are looked at, how many are shown, and that a number inside a commit can be a link. The finding asked for one qualifier each; this answers all three with fewer words.

**CX2-4, fixed.** The case accepts a line break between any two words of the phrase it reads.

**Loosening.** The exception that the owner agreed to, as ruled in round 1. This fold adds none.

FOLD: coordinator — CX2-1, CX2-2, CX2-3 and CX2-4, in `scripts/gen-features-page.py` and the same words in `WAVE3_HELD_WORDS`.

Round 3 goes to Codex, because a coordinator wrote this fold.
