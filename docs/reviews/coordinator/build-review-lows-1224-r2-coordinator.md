# Review tools (backlog #884, #885, #908, #930, #932, #934, #1052): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: build-review-lows-1224
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: true
    component: git-words
    disposition: fixed
    summary: "a release answer is redacted and then cut before it is judged, so a failed release can be read as gone where the base stopped"
  - id: CX-2
    severity: Medium
    aim: deliverable
    fix_induced: false
    component: git-words
    disposition: fixed
    summary: "job names from a run's listing are printed with the user part of an address in them"
  - id: CX-3
    severity: Low
    aim: deliverable
    fix_induced: true
    component: effort-record
    disposition: fixed
    summary: "the verdict names an effort when the codex program was never started"
  - id: CX-4
    severity: Low
    aim: deliverable
    fix_induced: true
    component: git-words
    disposition: fixed
    summary: "an address followed by a quote and an at sign loses the text between them, and the bound does not say so"
```

REVIEW GAP: claude — alternation

All six suites passed for the Codex half (170, 257, 284, 194, 366, 252).

**Levels.** Codex gave CX-1 and CX-2 BLOCKER. CX-1 is High here: it accepts what the base refused, but only for an answer
of the repository's own capacity gate that holds a long address before its phrase. CX-2 is Medium: the job names come
from this repository's own workflow files.

**What the fold must do.** One rule covers CX-1 and its class: **a decision reads the child's words as they came; only
what is shown is redacted, and it is redacted before it is cut.**

1. **CX-1.** `_give_up` judges on the words as they came, with the same joining and the same 300-character cut as the
   base, and shows the redacted ones. Then the other two places where redacted words are judged: `_merge_ready`, which
   hands redacted text to `merge_ready_admits`, and `_ask`, which looks for ids, the usage line and the
   override line in redacted lines. Each must decide exactly as the base does for every input, and show redacted words
   only. In `merge_ready_admits` the redaction moves to the texts it returns, before their cuts.
2. **CX-2.** Every other word from a child that is shown, not only a failed command's: job names in `status` and `land`,
   and whatever else a search finds (branch names, titles, commit subjects, exception texts that quote a child). List in
   the commit message each place found and what was done. Classification and attribution read the names as they came.
3. **CX-3.** The effort is recorded only when the codex program was started. A timeout or a failing codex did start.
4. **CX-4.** No change of behaviour: a secret typed with a raw quote is better removed than shown. The bound says that
   text up to an at sign, with no space, slash, question mark or hash between, goes too, even when it is prose.

Cases: for item 1, one input per place where the redacted and the raw words decide differently, red before the change;
where no such input exists, say so in the commit message instead.

**Not thrashing yet.** Round 1 had no fix-caused finding. This round has two in `git-words`. A fix-caused finding there in
round 3 meets the arming condition, and Phase 6 is convened for that part.

**Loosening.** `9ea3edf114c2` is CX-1 and is fixed by item 1. The other 13 were answered "not a loosening".
