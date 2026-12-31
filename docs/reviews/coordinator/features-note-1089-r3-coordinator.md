# Backlog #1089: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: features-note-1089
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX3-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: words of the note
    disposition: fixed
    summary: "The note says that only commits with a pull request number are looked at; the others are read and then left out."
```

REVIEW GAP: claude — alternation

Codex read the tree at `7f374c2d1`: NOT CONVERGED, one finding, which it calls a Blocker.

**CX3-1, a Minor, fixed.** The commits without a number are read from git and dropped before any is matched. No reader is misled about what the page shows, so it is no Blocker. The words are still easy to make exact.

**Thrashing or prose floor?** The words at fault came from the fold of round 2, and round 2 had one such finding too, so the rule asks for a Phase 6 review of the note. By its cause this is the prose floor: each round tested one more word of a paragraph that describes code. The review is to say what the note should tell a reader at all, and to give its last form. No words change before it.

**The review's answer:** `docs/reviews/architecture-review-2026-12-30-keyword-note.md`, PROSE FLOOR. Its paragraph is taken word for word. It leaves out the sentence on links, from which four findings came. A later finding on the words is declined, unless it names an input at which a sentence is false about what the page shows.

FOLD: coordinator — CX3-1, with the review's words, in `scripts/gen-features-page.py` and `WAVE3_HELD_WORDS`.

**Loosening.** The exception that the owner agreed to, as ruled in round 1.

Round 4 reads the words that the review gives, together with the merged tree. From round 4 on a finding is filed unless it is a Blocker.
